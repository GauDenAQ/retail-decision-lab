"""Run the whole suite with independent process peaks for the P01 resource budgets."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = "tests projects studies pilots repair training tools/offline impact dispatch desk commercial/operations scheduling_app schedule_web tools/portable_catalog publication tools/portable_course reserve_view atm_view appointment_view roster_view scale_view tools/portable_studies".split()
ISOLATE = {
    "research": ("stream_bound", "stream_scale", "scale_trial"),
    "quality": ("stream_bound_review", "stream_scale_review", "scale_delivery",
                "scale_trial_review", "scale_portability", "scale_equivalence"),
    "product": (),
}


def require(value, label):
    if not value:
        raise ValueError(label)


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
    env = os.environ.copy()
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


def receipt(paths, tmp, stem, collect=False):
    target = tmp/(stem + ".json")
    xml = tmp/(stem + ".xml")
    args = ["--collect-only", "-qq"] if collect else ["-q", "--junitxml", str(xml)]
    print("Collect" if collect else "Run", *paths, flush=True)
    command = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider",
               "-p", "quality.scale_portability.receipt", *args, *paths]
    done = subprocess.run(command, cwd=ROOT,
                          env=dict(environment(paths), RDL_DISCOVERY_RECEIPT=str(target)),
                          stdout=subprocess.PIPE if collect else None)
    if collect and done.returncode:
        sys.stdout.buffer.write(done.stdout)
    require(done.returncode in ((0,) if collect else (0, 1)), "pytest stopped abnormally")
    data = json.loads(target.read_bytes())
    if collect:
        return data["collected"]
    compare(data["collected"], data["completed"])
    require(not data["skipped"], "a test did not run")
    result = ET.parse(xml).getroot()
    cases = result.findall(".//testcase")
    require(result.tag == "testsuites" and len(cases) == len(data["completed"]),
            "JUnit count differs from executed tests")
    require(not result.findall(".//skipped") and not result.findall(".//error"),
            "skipped test or setup/teardown error")
    failures = len(result.findall(".//failure"))
    require(done.returncode == int(bool(failures)), "unexpected pytest status")
    print(f"Batch {stem} · {len(cases)} tests, {failures} failures", flush=True)
    return data["completed"], result


def run(suite, xml):
    targets, parts = split(suite)
    combined = ET.Element("testsuites")
    finished = []
    with tempfile.TemporaryDirectory(prefix="rdl-tests-") as tmp:
        required = receipt(targets, Path(tmp), "all", collect=True)
        for index, paths in enumerate(parts):
            executed, fragment = receipt(paths, Path(tmp), str(index))
            finished.extend(executed)
            combined.extend(fragment)
        compare(required, finished)
    ET.ElementTree(combined).write(xml, encoding="utf-8", xml_declaration=True)
    failed = len(combined.findall(".//failure"))
    print(f"Coverage {suite}: {len(finished)}/{len(required)} test IDs, "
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
