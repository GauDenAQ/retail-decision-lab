"""Exercise the CLI in isolated child processes, never use its validator as the oracle."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from quality.certificate_review import NOTICE, UNIT
from quality.certificate_review.contract import canonical, check, same, stamp

from .audit import audit, exclude_increment, reconstruct, VERSION

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "scheduling_app"
SAMPLES = ("combined", "exchange", "open")
EXTRA = {
    "zero_cash": ["--budget-pct", 0],
    "no_slots": ["--capacity-pct", 0],
    "initial": ["--scenario", "initial", "--seed", 13699, "--seconds", 0],
    "steady": ["--scenario", "steady", "--seed", 13603],
    "absence": ["--scenario", "absence", "--seed", 13611],
    "withdrawals": ["--scenario", "withdrawals", "--seed", 13607],
    "cut": ["--scenario", "contraction", "--seed", 13612],
    "override": ["--budget-pct", 83, "--capacity-pct", 49, "--seed", 13699, "--seconds", 0],
    "one_free_call": ["--scenario", "exchange", "--budget-pct", 0],
    "at_50": ["--scenario", "exchange", "--budget-pct", 50, "--seed", 13604],
    "at_51": ["--scenario", "exchange", "--budget-pct", 51, "--seed", 13604],
    "no_calls": ["--scenario", "exchange", "--capacity-pct", 99],
    "no_pair": ["--profile", "small", "--scenario", "exchange", "--budget-pct", 99],
    "closed": ["--profile", "small", "--seed", 13603, "--seconds", 5],
}


def child(argv, code, *, pure=False):
    settings = dict(os.environ)
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS"):
        settings[key] = "1"
    settings.update(PYTHONUTF8="1", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    settings.pop("PYTHONPATH", None)
    cmd = [sys.executable, "-B", *(["-S"] if pure else []), "-m", "scheduling_app", *map(str, argv)]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, env=settings, timeout=90, check=False)
    error = proc.stderr.decode("utf-8", errors="replace")
    check(proc.returncode == code, f"Unexpected status {proc.returncode} vs {code}: {error[:240]}")
    if code in (0, 3, 7):
        check(not error and proc.stdout, "expected successful JSON, no warnings")
        return json.loads(proc.stdout)
    check(not proc.stdout and error and "Traceback" not in error, "error channel")
    return None


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sample(folder, code, *, rebuild=False):
    raw = json.loads((folder / "result.json").read_bytes())
    row = audit(raw)
    same(row["code"], code, "expected sample code")
    summary = json.loads((folder / "summary.json").read_bytes())
    same(raw["summary"], summary, "summary.json")
    text = (folder / "report.md").read_text(encoding="utf-8")
    check(NOTICE in text and f"Mã kết thúc {code}." in text and row["problem_sha256"] in text, "markdown")
    args = ["verify", "--input", folder / "result.json", "--bundle", "--json"]
    same(child(args, code, pure=True), summary, "offline CLI response")
    if folder.parent == APP / "examples":
        # A fresh proof of the actual optimum, independent of v3 or screen.
        # Never feed this result to the original decision or backfill its status.
        data = raw["payload"]
        book, _ = reconstruct(data)
        stats = {}
        check(exclude_increment(book, data["v0"], row["score"], stats=stats), "better plan exists")
        row["posthoc"] = dict(direct_optimum=row["score"], **stats)
    if rebuild:
        same(child([*args, "--rebuild"], code), summary, "generated source and plans")
    return row


def zero_time_tamper(record, folder):
    """A successful tree must not be accepted as the zero-second recipe."""
    modified = deepcopy(record)
    proof = modified["payload"]["screen_evidence"]
    check(proof["proof"]["method"] == "tree" and proof["proposal"] is None,
          "this platform did not reproduce the known tree")
    for part in (modified["payload"], modified["summary"]):
        part["recipe"]["seconds"] = 0
        part["signals"]["screen"] = "disabled"
    modified["payload_sha256"] = stamp(modified["payload"])
    path = folder / "zero.json"
    path.write_bytes(canonical(modified))
    try:
        audit(modified)
    except ValueError as exc:
        check("zero-second" in str(exc), "test did not isolate the recipe error")
    else:
        raise ValueError("local audit failed to reject relabelled tree")
    args = ["verify", "--input", path, "--json"]
    child(args, 4, pure=True)
    child([*args, "--rebuild"], 4)


def degraded_guard(folder):
    """A mathematically feasible empty v3 is still impossible in strict mode."""
    record = json.loads((APP / "examples/combined/result.json").read_bytes())
    p, summary = record["payload"], record["summary"]
    v0 = p["v0"]
    info = p["v3_evidence"]
    hi = v0["ceiling"]
    check(hi == 133_987 and v0["score"] == 133_179, "change to the combined example")
    empty = dict(v0, rows=[], score=-9000, strategy="empty")
    history = dict(basis="degraded", winner="empty", price="empty", v0_called=True, upper=hi)
    info["portfolio"].update(solutions={"empty": empty}, checks=[], errors=["v0", "v1"], summary=history)
    info["plan"] = dict(empty, strategy="guard_empty_degraded")
    info["summary"] = dict(basis="degraded", winner="v2", certificate="open", upper=hi)
    p["v3"] = dict(empty, strategy="components_v2_degraded")
    record["payload_sha256"] = stamp(p)
    changes = dict(kept=0, added=0, dropped=15, changed=0, moved=0, withdrawn=3)
    summary["methods"]["v3"].update(
        score=-9000, gross=0, penalty=9000, price_upper=hi, upper=hi, gap=hi+9000, reserve=0,
        contacts=0, usage=[0]*3, minutes=0, worker_minutes=[0]*4, changes=changes,
        delta_vs_v0=-142_179, changed_vs_v0=19, gap_to_shared_upper=142_179)
    summary["decision"].update(tied=["v0", "screen"], bound_sources=["screen"])
    summary.update(degraded=True, exit_code=3)
    try:
        audit(record)
    except ValueError as exc:
        check("strict mode" in str(exc), "test did not isolate strict mode")
    else:
        raise ValueError("independent check did not reject a non-strict portfolio")
    path = folder / "degraded.json"
    path.write_bytes(canonical(record))
    child(["verify", "--input", path, "--json"], 4, pure=True)


def snapshot(*, replay):
    rows = {name: sample(APP / "examples" / name, code, rebuild=replay)
            for name, code in zip(SAMPLES, (0, 0, 3), strict=True)}
    paths = [*sorted((APP / "examples").glob("*/*")),
             *(APP / f"{name}.py" for name in ("__init__", "__main__", "app", "check", "rules", "report"))]
    baseline = dict(version=VERSION, disclaimer=NOTICE, unit=UNIT, examples=rows,
                    files={path.relative_to(ROOT).as_posix(): digest(path) for path in paths})
    if not replay:
        return baseline
    with TemporaryDirectory(dir=HERE) as home:
        folder = Path(home)
        checks = {}
        for name, args in EXTRA.items():
            dest = folder / name
            code = 3 if name == "initial" else 0
            result = child(["run", *args, "--out", dest, "--json"], code)
            same(result, json.loads((dest / "summary.json").read_bytes()), "new CLI summary")
            print(name, result["decision"]["score"], result["decision"]["gap"], code, flush=True)
            checks[name] = sample(dest, code)
        witness = json.loads((folder / "closed/result.json").read_bytes())
        zero_time_tamper(witness, folder)
        degraded_guard(folder)
    same([checks["closed"][k] for k in ("problem_sha256", "score")],
         [rows["open"][k] for k in ("problem_sha256", "score")], "replayed problem/score")
    check(rows["open"]["gap"] == 141 and checks["closed"]["gap"] == 0, "expected closure")
    baseline["generated"] = checks
    baseline["tree_as_disabled"] = dict(seed=13603, profile="small", seconds=0,
                                        offline_exit=4, rebuild_exit=4)
    baseline["non_strict_guard"] = dict(seed=13601, profile="smoke", forged_score=-9000, offline_exit=4)
    return baseline
