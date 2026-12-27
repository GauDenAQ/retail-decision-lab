"""Run the whole suite with independent process peaks for the P01 resource budgets."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = "tests projects studies pilots repair training tools/offline impact dispatch desk commercial/operations scheduling_app schedule_web tools/portable_catalog publication tools/portable_course reserve_view atm_view appointment_view roster_view scale_view tools/portable_studies replay_view commercial/atm_review reports/portfolio/word tools/briefcase".split()
ISOLATE = {
    "research": ("stream_bound", "stream_scale", "scale_trial"),
    "quality": ("stream_bound_review", "stream_scale_review", "scale_delivery",
                "scale_trial_review", "scale_portability", "scale_equivalence"),
    "product": (),
}


def require(value, label):
    if not value:
        raise ValueError(label)


# Keep source discovery independent of PRODUCT. An unregistered test should
# stop the run, never expand the set of modules executed automatically.
EXCLUDED = frozenset("""
    __pycache__ node_modules site-packages vendor build dist _build target
    docs assets configs records datasets fixtures outputs logs raw
    tmp temp archives env virtualenv
""".split())
NON_SOURCE = re.compile(r"(?:qa|venv|data|runs)(?:$|[\W\d_])", re.IGNORECASE)


def excluded(path):
    """Check one entry without traversing generated trees or following links."""
    name = path.name
    if name.startswith("."):
        return True
    meta = path.lstat()
    attributes = getattr(meta, "st_file_attributes", 0)
    if stat.S_ISLNK(meta.st_mode) or (os.name == "nt" and attributes & (
            stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_HIDDEN)):
        return True
    if not stat.S_ISDIR(meta.st_mode):
        return False
    if (path / "pyvenv.cfg").exists():
        return True
    if (name.casefold() in EXCLUDED or NON_SOURCE.match(name)
            or (name.casefold() == "evidence" and path.parent.name != "publication")):
        require(not (path / "__init__.py").is_file(),
                f"source package in excluded directory: {name}")
        return True
    return False


def compare_manifest(files, found):
    """Compare every versioned pytest name, even inside otherwise ignored data roots."""
    names = {p for p in files if re.fullmatch(r"(?:[^/]+/)*(?:test_[^/]*|[^/]*_test)\.py", p)}
    seen = set().union(*found.values())
    require(names and names == seen,
            f"test inventory mismatch · missing={sorted(names-seen)[:5]}, extra={sorted(seen-names)[:5]}")
    return len(seen)


def check_checkout():
    """CI only. Local ZIP users do not need Git."""
    raw = subprocess.check_output(["git", "ls-files", "-z", "--cached"], cwd=ROOT)
    names = raw.decode("utf8").split("\0")
    print("Versioned Python test files:", compare_manifest(names, inventory()))


def inventory(root=ROOT, limit=50_000):
    """Check source filenames only, including new packages, before any pytest import."""
    assigned = {suite:set() for suite in ISOLATE}
    targets = [(suite, Path(p)) for suite in ISOLATE for p in split(suite)[0]]
    seen = 0
    pending = [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for item in entries:
                seen += 1
                require(seen <= limit, "source scan limit exceeded; use a clean checkout")
                path = Path(item.path)
                if item.is_dir(follow_symlinks=False):
                    if not excluded(path):
                        pending.append(path)
                elif (item.is_file(follow_symlinks=False) and
                      (path.match("test_*.py") or path.match("*_test.py")) and not excluded(path)):
                    relative = path.relative_to(root)
                    owners = [suite for suite, prefix in targets if relative.is_relative_to(prefix)]
                    require(len(owners) == 1, f"unregistered or overlapping test: {relative.as_posix()}")
                    assigned[owners[0]].add(relative.as_posix())
    return assigned


def split(suite):
    """Each dedicated directory is excluded *only* from the residual invocation."""
    targets = [suite] if suite != "product" else list(PRODUCT)
    separate = [f"{suite}/{part}" for part in ISOLATE[suite]]
    return targets, [[p] for p in separate] + [targets + ["--ignore=" + p for p in separate]]


def compare(discovered, executed):
    require(discovered and len(discovered) == len(set(discovered)), "empty or duplicate test ID")
    delta = Counter(discovered) - Counter(executed)
    extra = Counter(executed) - Counter(discovered)
    require(not delta and not extra,
            f"unmatched test IDs · missing={list(delta)[:5]}, extra={list(extra)[:5]}")


def environment(paths):
    """Limit a CI reference kernel to the resource-isolated P01 groups."""
    require(not os.environ.get("PYTEST_ADDOPTS","").strip()
            and not os.environ.get("PYTEST_PLUGINS","").strip(),
            "Clear PYTEST_ADDOPTS and PYTEST_PLUGINS before collecting tests")
    require(not sys.flags.optimize and not os.environ.get("PYTHONOPTIMIZE","").strip(),
            "Run without optimization to retain helper assertions")
    env = dict(os.environ, PYTHONUTF8="1", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    captured = env.pop("RDL_KERNEL_SCOPE", None)
    if captured is not None:
        names = ("OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES")
        prior = json.loads(captured)
        require(set(prior) == set(names), "unknown kernel selection")
        if not any(paths == [f"{s}/{d}"] for s, dirs in ISOLATE.items() for d in dirs):
            for name in names:
                if prior[name] is None:
                    env.pop(name, None)
                else:
                    env[name] = prior[name]
            print("Using native job settings outside P01", flush=True)
    return env


def platform_skips(data, *, windows):
    """Exactly eleven parametrized Windows batch checks cannot execute on POSIX."""
    if windows:
        allowed = {}
    else:
        allowed = {}
        for family, cases, reason in (
            ("setup", ("ready_only", "valid", "corrupt", "interrupted", "collision", "reject"),
             "Batch and PowerShell layout on Windows"),
            ("launch", ("local", "venv", "both", "bad", "missing"),
             "Batch preference on Windows"),
        ):
            for case in cases:
                key = f"tests/test_windows_layout.py::test_mock_{family}_batch[{case}]"
                allowed[key] = "Skipped: "+reason
    ids = []
    for node, phase, reason in data:
        require(phase == "setup" and node in allowed and allowed[node] == reason,
                "unexpected skip: "+node)
        ids.append(node)
    require(len(ids) == len(set(ids)), "duplicate skip")
    return ids


def receipt(paths, tmp, stem, collect=False):
    target = tmp/(stem + ".json")
    xml = tmp/(stem + ".xml")
    args = ["--collect-only", "-qq"] if collect else ["-q", "--junitxml", str(xml)]
    print("Collect" if collect else "Run", *paths, flush=True)
    command = [sys.executable, "-B", "-X", "utf8", "-m", "pytest", "-p", "no:cacheprovider",
               "-p", "quality.scale_portability.receipt", *args, *paths]
    done = subprocess.run(command, cwd=ROOT,
                          env=dict(environment(paths), RDL_DISCOVERY_RECEIPT=str(target)),
                          stdout=subprocess.PIPE if collect else None)
    if collect and done.returncode:
        sys.stdout.buffer.write(done.stdout)
    require(done.returncode in ((0,) if collect else (0, 1)), "pytest stopped abnormally")
    data = json.loads(target.read_bytes())
    require(not data["deselected"], "deselected tests")
    if collect:
        return data["collected"]
    skipped = platform_skips(data["skipped"], windows=os.name=="nt")
    compare(data["collected"], data["completed"] + skipped)
    result = ET.parse(xml).getroot()
    cases = result.findall(".//testcase")
    require(result.tag == "testsuites" and len(cases) == len(data["completed"]) + len(skipped),
            "JUnit count differs from executed tests")
    require(len(result.findall(".//skipped")) == len(skipped) and not result.findall(".//error"),
            "skip count differs or setup/teardown error")
    for node in skipped:
        print("Windows-only check not run:", node, flush=True)
    failures = len(result.findall(".//failure"))
    require(done.returncode == int(bool(failures)), "unexpected pytest status")
    print(f"Batch {stem} · {len(data['completed'])} executed, {len(skipped)} skipped, {failures} failures", flush=True)
    return data["completed"], skipped, result


def run(suite, xml):
    targets, parts = split(suite)
    expected_files = inventory()[suite]
    combined = ET.Element("testsuites")
    finished, exemptions = [], []
    with tempfile.TemporaryDirectory(prefix="rdl-tests-") as tmp:
        required = receipt(targets, Path(tmp), "all", collect=True)
        compare(sorted(expected_files), sorted({node.split("::",1)[0] for node in required}))
        for index, paths in enumerate(parts):
            executed, skipped, fragment = receipt(paths, Path(tmp), str(index))
            finished.extend(executed)
            exemptions.extend(skipped)
            combined.extend(fragment)
        compare(required, finished + exemptions)
    ET.ElementTree(combined).write(xml, encoding="utf-8", xml_declaration=True)
    failed = len(combined.findall(".//failure"))
    print(f"Coverage {suite}: {len(finished)}/{len(required)} executed, {len(exemptions)} Windows-only skips, "
          f"{failed} raw failures", flush=True)
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=["all", *ISOLATE], nargs="?", default="all")
    scope = parser.parse_args().scope
    scopes = ("product", "research", "quality") if scope == "all" else (scope,)
    with tempfile.TemporaryDirectory(prefix="rdl-xml-") as tmp:
        # Raw verdict on every platform. Linux reference comparison is an explicit separate CLI.
        codes = [run(suite, Path(tmp)/(suite + ".xml")) for suite in scopes]
    return max(codes)


if __name__ == "__main__":
    raise SystemExit(main())
