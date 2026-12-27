"""Compare dispatch v0, scheduling v1, conditional and unconditional portfolios."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy
import scipy

from dispatch import audit, market, optimizer
from research.scheduling import solver as first

from . import cases, review, solver

DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
HERE = Path(__file__).resolve().parent
TARGET = HERE / "development_isolated.json"
SIZES = ("smoke", "small", "standard")
SEEDS = range(7201, 7206)
METHODS = ("v0", "v1", "guard", "compare")


def fingerprint():
    root = HERE.parents[1]
    paths = sorted(HERE.glob("*.py"))
    paths += [root / "research" / "scheduling" / (name + ".py")
              for name in ("__init__", "blocks", "certificate", "digital", "patterns",
                           "relaxation", "solver")]
    paths += [root / "dispatch" / (name + ".py") for name in
              ("audit", "market", "opt_flow", "opt_model", "optimizer")]
    return {p.relative_to(root).as_posix():
            sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in paths}


def measure(problem, source, index, expected=None):
    audit.validate(problem)
    stamp = market.stamp(problem)
    plans, records, times, outside = {}, {}, {}, {}
    first_method = index % len(METHODS)
    for method in METHODS[first_method:] + METHODS[:first_method]:
        t = perf_counter()
        if method == "v0":
            plans[method] = optimizer.solve(problem)
        elif method == "v1":
            plans[method] = first.solve(problem)
        else:
            plans[method], records[method] = solver.run(problem, mode=method, strict=True)
        times[method] = round(perf_counter() - t, 8)
        if stamp != market.stamp(problem):
            raise ValueError("Problem was modified")
    out = dict(input_sha256=stamp, seconds=times, verification_s=outside)
    for method in METHODS:
        plan = plans[method]
        t = perf_counter()
        audit.audit(problem, plan)
        if source is not None:
            market.source_check(problem, source, plan["rows"])
        if method in records:
            record = records[method]
            check = review.verify(problem, plan, record, reference=plans["v0"])
            if record["errors"] or check["basis"] == "degraded":
                raise ValueError("A planner reported an execution error")
            if record["solutions"]["v1"] != plans["v1"]:
                raise ValueError("v1 did not repeat exactly")
            if plan["score"] < max(plans["v0"]["score"], plans["v1"]["score"]):
                raise ArithmeticError("Portfolio lost to a valid candidate")
            top = check["upper"]
        else:
            top = plan["ceiling"]
        outside[method] = round(perf_counter() - t, 8)
        if expected is not None and not plan["score"] <= expected <= top:
            raise ArithmeticError("Known stress optimum outside certified interval")
        out[method] = dict(score=plan["score"], ceiling=plan["ceiling"],
                           strategy=plan["strategy"], digest=market.stamp(plan))
        if method in records:
            out[method].update(record["summary"], record_sha256=market.stamp(record),
                               specialist=next((k for k in ("grid", "pair", "sparse")
                                                if k in record["solutions"]), None),
                               passes=len(record["checks"]))
    if plans["guard"]["score"] != plans["compare"]["score"]:
        raise ArithmeticError("Conditional and unconditional scores disagree")
    if expected is not None:
        out["known_optimum"] = expected
    return out, plans["v0"]["rows"]


def summarize(rows):
    report = {}
    for family in (*SIZES, "stress"):
        group = [r for r in rows if r["profile"] == family]
        g = {"n": len(group)}
        for mode in METHODS:
            diff = [r[mode]["score"] - r["v0"]["score"] for r in group]
            ratios = [r["seconds"]["v0"] / r["seconds"][mode] for r in group]
            g[mode] = dict(
                wins=sum(d > 0 for d in diff), ties=diff.count(0), losses=sum(d < 0 for d in diff),
                min_delta=min(diff), max_delta=max(diff),
                median_ratio=round(median(ratios), 5), slower=sum(d < 1 for d in ratios),
                median_s=round(median(r["seconds"][mode] for r in group), 6),
                max_s=max(r["seconds"][mode] for r in group),
                median_external_s=round(median(r["verification_s"][mode] for r in group), 6))
            if mode in ("guard", "compare"):
                g[mode].update(
                    proved=sum(r[mode]["basis"] == "optimal" for r in group),
                    v0_called=sum(r[mode]["v0_called"] for r in group),
                    specialists=sum(r[mode]["specialist"] is not None for r in group))
            if family == "stress":
                g[mode]["matches"] = sum(r[mode]["score"] == r["known_optimum"] for r in group)
        report[family] = g
    return report


def deterministic(row):
    return {k: v for k, v in row.items() if k not in ("seconds", "verification_s")}


def execute(replay=False):
    print(DISCLAIMER, flush=True)
    original = fingerprint()
    saved = None
    if replay:
        saved = json.loads(TARGET.read_text(encoding="utf-8"))
        if saved["source"] != original or saved["summary"] != summarize(saved["rows"]):
            raise ValueError("Manifest or saved summary differs")
    rows = []

    def append(row, profile, seed, case):
        row.update(profile=profile, seed=seed, case=case)
        if saved and deterministic(row) != deterministic(saved["rows"][len(rows)]):
            raise ValueError(f"Replay mismatch at {profile} {seed} {case}")
        rows.append(row)
        print(profile, seed, case, row["guard"]["score"] - row["v0"]["score"],
              row["guard"]["strategy"], *(f"{row['seconds'][m]:.4f}" for m in METHODS),
              flush=True)

    hot, s = market.eligible(7022, "smoke")
    measure(hot, s, 0)
    for i, profile in enumerate(SIZES):
        for seed in SEEDS:
            p, s = market.eligible(seed, profile)
            initial, old = measure(p, s, i + seed)
            append(initial, profile, seed, "initial")
            q = market.revise(p, old, **market.change_set("combined", p["n"], seed))
            adjusted, _ = measure(q, s, i + seed + 1)
            append(adjusted, profile, seed, "combined")
    for j, (case, p, known) in enumerate(cases.stress()):
        record, _ = measure(p, None, j, known)
        append(record, "stress", None, case)
    if fingerprint() != original:
        raise ValueError("Code changed during measurement")
    if saved and len(saved["rows"]) != len(rows):
        raise ValueError("Incorrect record count")
    return dict(disclaimer=DISCLAIMER, versions=dict(python=platform.python_version(),
                os=platform.system(), numpy=numpy.__version__, scipy=scipy.__version__),
                source=original, unit="đồng dự báo trong 30 ngày", summary=summarize(rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true")
    mode.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    result = execute(args.replay)
    if args.record:
        with TARGET.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
    if args.replay:
        print("Replayed", len(result["rows"]), "cases, excluding timing.")
    else:
        for profile, summary in result["summary"].items():
            print(profile, summary["guard"])
