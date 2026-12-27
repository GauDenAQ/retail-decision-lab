"""Development measurements only. Run from the project root with one numerical thread."""

from __future__ import annotations

import argparse
import json
import os
import platform
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy
import scipy

from dispatch import audit, market, optimizer

from . import certificate, solver

DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
HERE = Path(__file__).resolve().parent
SEEDS = tuple(range(7101, 7106))
PROFILES = ("smoke", "small", "standard")
CASES = ("initial", "combined")
PATH = HERE / "development.json"


def fingerprint():
    files = [*sorted(HERE.glob("*.py")), *[
        HERE.parents[1] / "dispatch" / (name + ".py")
        for name in ("audit", "market", "optimizer", "opt_model", "opt_flow")
    ]]
    return {p.relative_to(HERE.parents[1]).as_posix():
            sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}


def _pair(problem, source, seed, replay):
    audit.validate(problem)
    stamp = market.stamp(problem)
    results, times, meta = {}, {"v0": [], "v1": []}, {}
    for repeat in range(1 if replay else 2):
        names = ("v0", "v1") if (seed + repeat) % 2 else ("v1", "v0")
        for name in names:
            trace = {}
            start = perf_counter()
            if name == "v0":
                result = optimizer.solve(problem)
            else:
                result = solver.run(problem, stats=trace)
            seconds = perf_counter() - start
            if stamp != market.stamp(problem):
                raise ValueError("A planner changed the problem")
            audit.audit(problem, result)
            market.source_check(problem, source, result["rows"])
            tree = solver.witness(result, trace) if name == "v1" else None
            times[name].append(round(seconds, 8))
            if name in results and (result, tree) != results[name]:
                raise ValueError("Decision or branch tree was not repeatable")
            results[name] = (result, tree)
            if name == "v1":
                meta = dict(columns=trace["columns"], lp_columns=trace.get("lp_columns", []),
                            fallback=trace.get("fallback"), tree_sha256=market.stamp(tree))
    out = dict(input_sha256=stamp, **meta)
    for name, (result, _) in results.items():
        out[name] = dict(score=result["score"], ceiling=result["ceiling"],
                         strategy=result["strategy"], status=result["status"],
                         hash=market.stamp(result), seconds=times[name])
    start = perf_counter()
    out["verification"] = certificate.verify(problem, *results["v1"])
    out["verify_s"] = round(perf_counter() - start, 8)
    best = max(out[name]["score"] for name in ("v0", "v1"))
    upper = min(out["v0"]["ceiling"], out["verification"]["secondary_ceiling"])
    if best > upper:
        raise ArithmeticError("A verified upper bound is below a feasible plan")
    return out, results["v0"][0]["rows"]


def _seconds(row, field):
    return sum(row[field]["seconds"]) / len(row[field]["seconds"])


def summarize(rows):
    out = {}
    for profile in PROFILES:
        cases = [r for r in rows if r["profile"] == profile]
        changes = [r["v1"]["score"] - r["v0"]["score"] for r in cases]
        ratios = [_seconds(r, "v0") / _seconds(r, "v1") for r in cases]
        out[profile] = dict(
            pairs=len(cases), wins=sum(x > 0 for x in changes),
            ties=changes.count(0), losses=sum(x < 0 for x in changes),
            min_delta=min(changes), max_delta=max(changes),
            median_v0_s=round(median(_seconds(r, "v0") for r in cases), 6),
            median_v1_s=round(median(_seconds(r, "v1") for r in cases), 6),
            median_ratio=round(median(ratios), 4), slower=sum(r < 1 for r in ratios),
            median_gap_v0=median(r["v0"]["ceiling"] - r["v0"]["score"] for r in cases),
            median_gap_v1=median(r["v1"]["ceiling"] - r["v1"]["score"] for r in cases),
            median_verify_s=round(median(r["verify_s"] for r in cases), 6),
            contract_met=sum(r["v1"]["status"] == "BOUND_MET" for r in cases),
            proved=sum(r["verification"]["proved"] for r in cases),
            fallback=sum(r["fallback"] is not None for r in cases))
    return out


def _untimed(row):
    return {k: {key: v for key, v in val.items() if key != "seconds"}
            if k in ("v0", "v1") else val for k, val in row.items() if k != "verify_s"}


def execute(replay=False):
    print(DISCLAIMER, flush=True)
    before = fingerprint()
    if replay:
        saved = json.loads(PATH.read_text(encoding="utf-8"))
        if saved["source"] != before or saved["summary"] != summarize(saved["rows"]):
            raise ValueError("Source manifest or summary mismatch")
    rows = []
    warm, src = market.eligible(7021, "smoke")
    _pair(warm, src, 7021, True)
    for profile in PROFILES:
        for seed in SEEDS:
            p, src = market.eligible(seed, profile)
            old = []
            for case in CASES:
                q = p if case == "initial" else market.revise(
                    p, old, **market.change_set(case, p["n"], seed))
                row, old = _pair(q, src, seed, replay)
                row.update(profile=profile, seed=seed, case=case)
                if replay and _untimed(row) != _untimed(saved["rows"][len(rows)]):
                    raise ValueError(f"Replay mismatch at {profile} {seed} {case}")
                print(profile, seed, case, row["v1"]["score"] - row["v0"]["score"],
                      f"{_seconds(row, 'v0'):.4f}s / {_seconds(row, 'v1'):.4f}s",
                      "proved" if row["verification"]["proved"] else "open", flush=True)
                rows.append(row)
    if before != fingerprint():
        raise ValueError("A source file changed during the benchmark")
    if replay and len(rows) != len(saved["rows"]):
        raise ValueError("Different number of rows")
    return dict(disclaimer=DISCLAIMER, source=before, unit="đồng dự báo trong 30 ngày",
                versions=dict(python=platform.python_version(), scipy=scipy.__version__,
                              numpy=numpy.__version__, os=platform.system()),
                summary=summarize(rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--record", action="store_true")
    commands.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    report = execute(args.replay)
    if args.record:
        with PATH.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
    if args.replay:
        print("Replayed", len(report["rows"]), "pairs without comparing timing.")
    else:
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
