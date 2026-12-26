"""Independent, version-pinned checks for the optional P13–P16 projects."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "tests" / "extended"
PIDS = tuple(f"P{i}" for i in range(13, 17))
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def _native(obj):
    import numpy as np
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):
        return obj.item()
    raise TypeError(type(obj).__name__)


def plain(obj):
    return json.loads(json.dumps(obj, default=_native, allow_nan=False))


def persist(tmp_path, name, obj):
    folder = Path(os.getenv("RDL_EXTENSION_REVIEW_OUT", tmp_path))
    path = folder / name
    with path.open("x", encoding="utf-8") as output:
        json.dump(obj, output, ensure_ascii=False, allow_nan=False, default=_native)
    return json.loads(path.read_text(encoding="utf-8"))


def check_contract(project, tmp_path):
    """Test on a new synthetic cohort, serialize, perturb private labels and try again."""
    import numpy as np
    from retail_lab.engine import config
    from retail_lab.world import make_world

    model = import_module(f"projects.{project}.model")
    audit = import_module(f"projects.{project}.audit")
    cfg = config(model, "smoke")
    n = cfg["n"]
    assert 0 < n <= 1000
    seed = 730017 + int(project[1:])
    world, hidden = make_world(n, seed)
    features = plain({k: v for k, v in world.items() if k != "rng"})
    frozen_cfg = persist(tmp_path, "config.json", cfg)
    data = model.generate(world, cfg)
    assert features == plain({k: v for k, v in world.items() if k != "rng"})
    frozen = persist(tmp_path, "input.json", data)
    assert not {"seed", "future_outcome", "truth", "counterfactual"}.intersection(frozen)
    assert cfg == frozen_cfg
    assert len(model.CONTROLS) >= 2 and model.KPI and model.UNIT and model.TITLE

    methods = {"baseline": model.baseline, "solve": model.solve, **getattr(model, "EXTRA", {})}
    decisions = {}
    for label, method in methods.items():
        assert label.isidentifier()
        candidate = method(data, cfg)
        saved = persist(tmp_path, f"{label}.json", candidate)
        assert saved["status"] in {"FEASIBLE", "TIME_LIMIT_FEASIBLE", "OPTIMAL"}
        assert math.isfinite(saved["objective"])
        if saved.get("bound") is not None:
            assert saved["bound"] >= saved["objective"] - 1e-6 * max(1., abs(saved["objective"]))
            if saved["status"] == "OPTIMAL":
                assert math.isclose(saved["bound"], saved["objective"], rel_tol=1e-6, abs_tol=1e-6)
        assert audit.check(frozen, saved, frozen_cfg) == []
        assert plain(candidate) == saved and plain(data) == frozen and cfg == frozen_cfg
        decisions[label] = saved

    # Compare a fresh run with a permutation and an unobservable post-cutoff field.
    fresh, other = make_world(n, seed)
    _, shock = make_world(n, seed + 8461)
    assert not np.array_equal(shock["u"], other["u"])
    other.update(shock)
    order = np.random.default_rng(seed + 8).permutation(n)
    swapped = {k: (v[order] if isinstance(v, np.ndarray) else v) for k, v in fresh.items()}
    swapped["future_outcome"] = other["u"][order]
    replay = model.generate(swapped, cfg)
    assert "future_outcome" not in replay
    repeated = model.solve(replay, cfg)
    assert plain(repeated["rows"]) == decisions["solve"]["rows"]
    assert math.isclose(repeated["objective"], decisions["solve"]["objective"], abs_tol=1e-7)
    reasons = persist(tmp_path, "explanation.json", model.explain(data, decisions["solve"], cfg))
    assert all(isinstance(reasons[k], str) and reasons[k].strip() for k in ("selected", "rejected"))

    cards = {}
    for label, locked in decisions.items():
        choice = deepcopy(locked)
        score = model.evaluate(data, choice, deepcopy(hidden), cfg)
        assert math.isfinite(score["kpi"])
        assert choice == locked and plain(data) == frozen and cfg == frozen_cfg
        cards[label] = score
    persist(tmp_path, "metrics.json", dict(notice=NOTICE, seed=seed, scores=cards))
    invalid = deepcopy(decisions["solve"])
    invalid["objective"] += 100 + .3 * abs(invalid["objective"])
    if invalid.get("bound") is not None:
        invalid["bound"] = invalid["objective"]
    forged = persist(tmp_path, "wrong_value.json", invalid)
    found = audit.check(frozen, forged, frozen_cfg)
    assert isinstance(found, list) and found
    persist(tmp_path, "detected.json", found)


def check_runner(project, tmp_path):
    """Read actual application output. Corrupt only private, temporary copies."""
    import pytest
    from extensions import runner

    base = tmp_path / "Đối chiếu"
    report = runner.execute(project, "smoke", 41831, {}, base)
    folder = base / project
    assert report["meta"]["code_hash"] == code_hash(project)
    assert runner.audit(folder)["violations"] == 0
    baseline = report["methods"]["baseline"]["kpi"]
    solve = report["methods"]["solve"]["kpi"]
    assert math.isclose(solve - baseline, report["delta"], abs_tol=1e-8)
    for filename, field, value in (
        ("run_manifest", "exit_code", 1), ("run_manifest", "state", "RUNNING"),
        ("config", "n", -1), ("solve", "objective", 1e30), ("input", "future_outcome", [1]),
        ("metrics", "delta", 1e30), ("validator", "violations", 1),
    ):
        path = folder / f"{filename}.json"
        raw = path.read_bytes()
        changed = json.loads(raw)
        changed[field] = value
        path.write_text(json.dumps(changed, ensure_ascii=False), encoding="utf-8")
        try:
            with pytest.raises(ValueError):
                runner.audit(folder)
        finally:
            path.write_bytes(raw)
    assert runner.audit(folder)["violations"] == 0


def _digest(paths):
    joined = sha256()
    for name, raw in paths.items():
        joined.update(name.encode("utf-8") + b"\0" + raw)
    return joined.hexdigest()


def signatures(project):
    files = [ROOT / "lab.py", ROOT / "extended.py", ROOT / "requirements.lock"]
    for group in ("configs/*.json", "src/retail_lab/*.py", "extensions/*.py",
                  f"projects/{project}/*.py", "tests/extended/*.py"):
        files.extend(sorted(ROOT.glob(group)))
    required = [ROOT / "extensions/runner.py", ROOT / f"projects/{project}/model.py",
                ROOT / f"projects/{project}/audit.py", TESTS / f"test_{project.lower()}.py"]
    if any(not p.is_file() for p in required):
        raise FileNotFoundError(f"{project}: application or test sources not complete")
    raw = {p.relative_to(ROOT).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
           for p in files}
    application = {name: content for name, content in raw.items() if not name.startswith("tests/")}
    hashes = {path: sha256(data).hexdigest() for path, data in raw.items()}
    return {"code_hash": _digest(application), "review_hash": _digest(raw), "sources_sha256_lf": hashes,
            "pytest_config": sha256((ROOT / "pytest.ini").read_bytes().replace(b"\r\n", b"\n")).hexdigest()}


def code_hash(project):
    return signatures(project)["code_hash"]


def artifacts(folder):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())
            if p.is_file() and p.name != "review.json"}


def parse_log(log):
    passed = re.findall(r"(\d+) passed\b", log)
    skip = bool(re.search(r"\d+ (?:skipped|xfailed|xpassed|deselected)\b", log))
    return (int(passed[-1]) if passed else 0), skip


def check_latest(project):
    matches = sorted((ROOT / "runs").glob(f"reviewer_{project}_????????T????????????Z"))
    if not matches:
        print(f"{project} | MISSING")
        return 2
    folder = matches[-1]
    try:
        meta = json.loads((folder / "review.json").read_text(encoding="utf-8"))
        hashes = artifacts(folder)
        total, skip = parse_log((folder / "pytest.txt").read_text(encoding="utf-8"))
        valid = (
            meta["project"] == project and meta["stable_sources"]
            and meta["review_exit"] == meta["pytest_exit"] == 0
            and not skip and not meta["skipped_or_xfail"] and meta["passed"] == total >= 3
            and all(meta[name] == value for name, value in signatures(project).items())
            and meta["artifacts_sha256"] == hashes and meta["log_sha256"] == hashes["pytest.txt"]
            and {"input.json", "config.json", "metrics.json", "baseline.json", "solve.json",
                 "wrong_value.json", "detected.json", "explanation.json"}.issubset(hashes)
        )
    except (OSError, KeyError, TypeError, ValueError):
        valid = False
    print(f"{project} | {'MATCH' if valid else 'RECHECK'} | {folder.relative_to(ROOT).as_posix()}")
    return 0 if valid else 3


def run_project(project):
    before = signatures(project)
    start = datetime.now(timezone.utc)
    directory = Path("runs") / f"reviewer_{project}_{start:%Y%m%dT%H%M%S%fZ}"
    directory.mkdir(parents=True, exist_ok=False)
    args = ["-m", "pytest", "-p", "no:cacheprovider", "-vv", "--tb=short",
            f"--basetemp={directory.as_posix()}/pytest", f"tests/extended/test_{project.lower()}.py"]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", RDL_EXTENSION_REVIEW_OUT=str(directory))
    clock = time.monotonic()
    result = subprocess.run([sys.executable, *args], env=env, cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.monotonic() - clock
    log = result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    for path, text in ((ROOT, "."), (Path.home(), "<home>")):
        log = log.replace(str(path), text).replace(path.as_posix(), text)
    (directory / "pytest.txt").write_text(log, encoding="utf-8")
    stable = before == signatures(project)
    passed, skip = parse_log(log)
    verdict = result.returncode or (0 if stable and not skip and passed >= 3 else 3)
    evidence = artifacts(directory)
    report = {
        **before, "notice": NOTICE, "project": project, "started_utc": start.isoformat(),
        "command": f"python tests/extended/review.py {project}", "pytest_args": args,
        "python": platform.python_version(),
        "versions": {package: version(package) for package in ["numpy", "scipy", "pytest"]},
        "elapsed_s": elapsed, "stable_sources": stable, "passed": passed,
        "skipped_or_xfail": skip, "pytest_exit": result.returncode, "review_exit": verdict,
        "artifacts_sha256": evidence, "log_sha256": evidence["pytest.txt"],
    }
    temp = directory / "review.tmp"
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, directory / "review.json")
    print(f"{directory.as_posix()} | exit={verdict} | stable={stable} | passed={passed} | {elapsed:.2f}s")
    if verdict:
        print(log[-2600:])
    return verdict


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-latest", action="store_true")
    parser.add_argument("projects", nargs="+", choices=[*PIDS, "all"])
    args = parser.parse_args()
    queue = PIDS if "all" in args.projects else list(dict.fromkeys(args.projects))
    status = 0
    for pid in queue:
        try:
            result = check_latest(pid) if args.check_latest else run_project(pid)
        except OSError as exc:
            print(f"{pid} | {type(exc).__name__}: source or evidence not available")
            result = 2
        status = max(status, result)
    if not args.check_latest and not status:
        status = max(check_latest(pid) for pid in queue)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
