"""Single-process paired development benchmark for the optional v3 refinement."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

for _thread in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_thread] = "1"

import numpy
import psutil
import scipy

from dispatch import audit, market, optimizer
from research.portfolio_solver import solver as previous, review as prior_review

from . import cases, review, solver

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "development.json"
DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PROFILES = ("smoke", "small", "standard")
METHODS = ("v0", "v2", "v3")
STAGES = ("v2_s", "history_s", "search_s", "repair_s", "check_s")


def sources():
    root = HERE.parents[1]
    files = [*HERE.glob("*.py"), HERE / "PROTOCOL.md"]
    for folder, names in {
        "research/portfolio_solver": ("__init__", "solver", "review", "exact", "cases"),
        "research/scheduling": ("__init__", "blocks", "certificate", "digital", "patterns",
                                "relaxation", "solver"),
        "dispatch": ("audit", "market", "optimizer", "opt_flow", "opt_model"),
        "src/retail_lab": ("world", "integrated"),
    }.items():
        files.extend(root / folder / (name + ".py") for name in names)
    return {f.relative_to(root).as_posix():
            sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in sorted(files)}


def peak_mib():
    if sys.platform == "win32":
        return round(psutil.Process().memory_info().peak_wset / (1024**2), 4)
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(value / (1024**2 if sys.platform == "darwin" else 1024), 4)


def measure(problem, source, index, known=None):
    audit.validate(problem)
    digest = market.stamp(problem)
    timing, records, plans, stats = {}, {}, {}, {}
    k = index % len(METHODS)
    order = METHODS[k:] + METHODS[:k]
    for method in order:
        start = perf_counter()
        if method == "v0":
            plans[method] = optimizer.solve(problem)
        elif method == "v2":
            plans[method], records[method] = previous.run(problem, mode="guard", strict=True)
        else:
            plans[method], records[method] = solver.run(problem, strict=True, stats=stats)
        timing[method] = round(perf_counter() - start, 8)
        if market.stamp(problem) != digest:
            raise ValueError("Planner changed the problem")
    if not plans["v0"]["score"] <= plans["v2"]["score"] <= plans["v3"]["score"]:
        raise ValueError("Monotone score requirement breached")
    if records["v2"]["errors"]:
        raise ValueError("Archive reported an internal error")
    if any(stats[label] in {"error", "disagreed", "clock"} for label in ("search", "repair", "check")):
        raise ValueError(f"Unexpected supplement error or clock interruption: {stats}")
    row = dict(problem_sha256=digest, order=list(order), n=problem["n"], offers=len(problem["offers"]),
               staff=len(problem["staff"]), seconds=timing, known_optimum=known, outside_s={})
    for method in METHODS:
        plan = plans[method]
        start = perf_counter()
        audit.audit(problem, plan)
        if source is not None:
            market.source_check(problem, source, plan["rows"])
        if method == "v2":
            prior_review.verify(problem, plan, records["v2"], reference=plans["v0"])
        if method == "v3":
            review.verify(problem, plan, records["v3"], reference=plans["v0"],
                          prior=(plans["v2"], records["v2"]))
        row["outside_s"][method] = round(perf_counter() - start, 8)
        upper = plan["ceiling"] if method == "v0" else records[method]["summary"]["upper"]
        if known is not None and not plan["score"] <= known <= upper:
            raise ValueError("Known optimum outside certified interval")
        detail = dict(score=plan["score"], ceiling=plan["ceiling"], status=plan["status"],
                      upper=upper, strategy=plan["strategy"], plan_sha256=market.stamp(plan))
        if method in records:
            detail.update(records[method]["summary"])
            detail["record_sha256"] = market.stamp(records[method])
        row[method] = detail
    timing.update({key: round(stats.pop(key), 8) for key in STAGES})
    row["progress"] = stats
    row["peak_process_mib_to_date"] = peak_mib()
    return row, plans["v0"]["rows"]


def deterministic(row):
    return {k: v for k, v in row.items() if k not in ("seconds", "outside_s", "peak_process_mib_to_date")}


def summarize(rows):
    by = {}
    sets = {"market": PROFILES, **{p: (p,) for p in PROFILES}, "explored": ("known", "links"),
            "teams": ("teams",), "mixed": ("mixed",), "ragged": ("ragged",)}
    for title, kinds in sets.items():
        group = [row for row in rows if row["profile"] in kinds]
        if not group:
            continue
        d = dict(n=len(group), formulas=sum(x["known_optimum"] is not None for x in group))
        for method in METHODS:
            t = [x["seconds"][method] for x in group]
            d[method] = dict(total_s=round(sum(t), 6), median_s=round(median(t), 6),
                             max_s=round(max(t), 6),
                             proved=sum(x[method]["score"] == x[method]["upper"] for x in group),
                             matches=sum(x[method]["score"] == x["known_optimum"] for x in group),
                             outside_s=round(sum(x["outside_s"][method] for x in group), 6))
        for key in STAGES:
            d[key] = round(sum(x["seconds"][key] for x in group), 6)
        for other in ("v0", "v2"):
            deltas = [x["v3"]["score"] - x[other]["score"] for x in group]
            d["vs_" + other] = dict(
                wins=sum(v > 0 for v in deltas), ties=deltas.count(0),
                losses=sum(v < 0 for v in deltas), min_delta=min(deltas), max_delta=max(deltas),
                faster=sum(r["seconds"]["v3"] < r["seconds"][other] for r in group),
                tighter=sum(r["v3"]["upper"] < r[other]["upper"] for r in group))
        d["supplement"] = sum(x["progress"]["search"] != "skip" for x in group)
        d["repair"] = sum(x["progress"]["repair"] != "skip" for x in group)
        d["secondary"] = sum(x["v3"]["certificate"] == "separation" for x in group)
        by[title] = d
    return by


def execute(replay=False):
    print(DISCLAIMER, flush=True)
    original = sources()
    rows = []
    saved = None
    if replay:
        saved = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if (saved["source"] != original or saved["summary"] != summarize(saved["rows"])
                or saved["disclaimer"] != DISCLAIMER):
            raise ValueError("Protocol, code or saved summary differs")

    def append(problem, source, family, seed, label, known=None):
        row, old = measure(problem, source, len(rows), known)
        row.update(profile=family, seed=seed, case=label)
        if saved and market.stamp(deterministic(row)) != market.stamp(
                deterministic(saved["rows"][len(rows)])):
            raise ValueError(f"Replay mismatch at {family} {seed} {label}")
        rows.append(row)
        print(len(rows), family, seed, label, row["v3"]["score"] - row["v2"]["score"],
              row["v3"]["certificate"], row["progress"]["search"], row["progress"]["repair"],
              *(f"{row['seconds'][m]:.4f}" for m in METHODS), flush=True)
        return old

    warm, private = market.eligible(7401, "smoke")
    measure(warm, private, 0)
    for family in PROFILES:
        for seed in range(7501, 7506):
            p, s = market.eligible(seed, family)
            old = append(p, s, family, seed, "initial")
            q = market.revise(p, old, **market.change_set("combined", p["n"], seed))
            append(q, s, family, seed, "combined")
    for family, label, seed, problem, known in cases.panels():
        append(problem, None, family, seed, label, known)
    if sources() != original:
        raise ValueError("Code changed during measurement")
    if len(rows) != 63 or (saved and len(saved["rows"]) != len(rows)):
        raise ValueError("Unexpected panel size")
    return dict(disclaimer=DISCLAIMER, unit="đồng dự báo trong 30 ngày",
                versions=dict(os=platform.system(), python=platform.python_version(),
                              scipy=scipy.__version__, numpy=numpy.__version__, psutil=psutil.__version__),
                source=original, summary=summarize(rows), peak_process_mib=peak_mib(), rows=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--record", action="store_true")
    action.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    if args.record and OUTPUT.exists():
        raise FileExistsError("The development manifest already exists")
    data = execute(args.replay)
    if args.record:
        with OUTPUT.open("x", encoding="utf-8", newline="\n") as target:
            json.dump(data, target, indent=2, ensure_ascii=False, allow_nan=False)
            target.write("\n")
    print("Replayed" if args.replay else "Measured", len(data["rows"]),
          "cases. Peak process MiB", data["peak_process_mib"])
