"""Locked development panel only. Run as a module from the repository root."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import fsum, sqrt
from pathlib import Path
import platform
from statistics import fmean, stdev
from time import perf_counter

import lab  # noqa: F401
import numpy as np
import psutil
import scipy
from scipy.stats import t
from threadpoolctl import threadpool_limits

from . import api, verify
from .contract import CASES, N, NAMES, NOTICE, UNIT, stamp
from .robust import Robust, TOL

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVE = HERE / "development.json"
SEEDS = range(4201, 4231)
ALTS = {"s16_g0": (.16, 0), "s16_g4": (.16, 4), "s08_g1": (.08, 1), "s24_g1": (.24, 1)}
KEYS = ("score", "net_k", "fee_k", "excess_k", "region_excess_k", "shortfall_k",
        "el_excess_k", "regions_over_count", "reserve_pct", "plan_value_k",
        "distance_k", "worst_shortfall_k", "over_count", "outside_count")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    paths = ["lab.py", "requirements.lock", "src/retail_lab/world.py", "projects/P04/model.py",
             "research/p04_audit/audit.py"]
    paths += ["studies/capital/" + s + ".py" for s in ("api", "contract", "policy", "verify")]
    paths += ["pilots/reserves/" + s for s in ("api.py", "contract.py", "robust.py",
                                              "verify.py", "experiment.py", "PROTOCOL.md")]
    return {p: sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in paths}


def paired(samples):
    mean, sd = fmean(samples), stdev(samples)
    radius = float(t.ppf(.975, len(samples)-1))*sd/sqrt(len(samples))
    return dict(mean=mean, sd=sd, ci95=[mean-radius, mean+radius] if sd else None,
                median=float(np.median(samples)), p10=float(np.quantile(samples, .1)),
                minimum=min(samples), maximum=max(samples),
                min_seed=SEEDS[samples.index(min(samples))], max_seed=SEEDS[samples.index(max(samples))],
                wins=sum(x > 1e-8 for x in samples), ties=sum(abs(x) <= 1e-8 for x in samples),
                losses=sum(x < -1e-8 for x in samples))


def summarize(rows):
    avg = {k: fmean(r[k] for r in rows) for k in KEYS}
    tail = sorted((r["shortfall_k"] for r in rows), reverse=True)
    return dict(means=avg, tail3_k=fmean(tail[:3]), max_shortfall_k=tail[0],
                total_hits=sum(r["over_count"] for r in rows),
                region_hits=sum(r["regions_over_count"] > 0 for r in rows),
                region_events=sum(r["regions_over_count"] for r in rows),
                el_hits=sum(r["el_excess_k"] > TOL for r in rows),
                outside_hits=sum(r["outside_count"] for r in rows),
                shortfall_hits=sum(r["shortfall_k"] > TOL for r in rows))


def panel_stats(panel):
    scores, deltas = {}, {}
    for sc, by_method in panel.items():
        scores[sc] = {m: summarize(rows) for m, rows in by_method.items()}
        deltas[sc] = {m: paired([a["score"]-b["score"] for a, b in
                                 zip(by_method["candidate"], rows)])
                      for m, rows in by_method.items() if m != "candidate"}
    for key, reduce_scores in (("mean_three", fmean), ("worst_of_three", min)):
        grouped = {m: [reduce_scores([panel[sc][m][i]["score"] for sc in CASES])
                       for i in range(len(SEEDS))] for m in panel["base"]}
        deltas[key] = {m: paired([x-y for x, y in zip(grouped["candidate"], arr)])
                       for m, arr in grouped.items() if m != "candidate"}
    return scores, deltas


def run_panel():
    start = perf_counter()
    hashes = sources()
    panel = {s: {name: [] for name in (*NAMES, *ALTS)} for s in (*CASES, "uniform10")}
    trace, timings = [], {"api_ms": [], "audit_ms": [], "bytes": [], "policy_ms": []}
    for seed in SEEDS:
        batch = {}
        for sc in CASES:
            t0 = perf_counter()
            record = api.run(seed, sc)
            timings["api_ms"].append((perf_counter()-t0)*1000)
            serialized = json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            timings["bytes"].append(len(serialized.encode("utf-8")))
            parsed = json.loads(serialized)
            t0 = perf_counter()
            errors = api.audit(parsed)
            timings["audit_ms"].append((perf_counter()-t0)*1000)
            check(not errors, (seed, sc, errors))
            batch[sc] = parsed
            for key in ("input_hash", "decisions", "certificate"):
                check(parsed[key] == batch["base"][key], (seed, sc, key))
            for name, row in parsed["methods"].items():
                check(row["status"] == "FEASIBLE" and row["violations"] == 0, (seed, sc, name))
                panel[sc][name].append(row)
        main = batch["base"]
        world, _ = api.old.make_world(N, seed)
        data = api.old.model.generate(world, {})
        decisions = dict(main["decisions"])
        t0 = perf_counter()
        sol = Robust(data).solve()
        timings["policy_ms"].append((perf_counter()-t0)*1000)
        check(sol.picks == decisions["candidate"] and sol.upper == main["certificate"]["upper_k"],
              (seed, "repeat"))
        check(abs(sol.value-main["methods"]["candidate"]["plan_value_k"]) < TOL, (seed, "plan"))
        for name, (shock, budget) in ALTS.items():
            policy = Robust(data, shock=shock, budget=budget)
            alt = policy.solve()
            check(alt.status == "FEASIBLE" and -np.inf < policy.value(alt.picks) <= alt.upper+TOL,
                  (seed, name, "feasibility"))
            decisions[name] = alt.picks
        for sc in CASES:
            digest, rows, stress = verify.ledger(seed, sc)
            check(digest == main["input_hash"], (seed, "inputs"))
            for name in ALTS:
                panel[sc][name].append(verify.compute(name, decisions[name], rows, stress))
        legacy_rows = verify._offers(verify._profiles(seed, N), verify._hidden(seed, N), 1.10)
        for name, picks in decisions.items():
            panel["uniform10"][name].append(verify.compute(name, picks, legacy_rows, stress))
        gap = sol.upper-sol.value
        trace.append(dict(seed=seed, input_hash=main["input_hash"], decisions_hash=stamp(decisions),
                          checksums={k: r["checksum"] for k, r in batch.items()},
                          gap_k=gap, gap_pct=100*gap/abs(sol.upper), repair_k=sol.value-sol.floor_value,
                          upper_k=sol.upper, packs=sol.packs, rows={
                              s: {m: [round(arr[-1][k], 8) for k in KEYS]
                                  for m, arr in by_method.items()} for s, by_method in panel.items()}))
    stats, paired_stats = panel_stats(panel)
    check(hashes == sources(), "source changed")
    result = dict(disclaimer=NOTICE, n=N, unit=UNIT, sources=hashes, fields=KEYS, traces=trace,
                  summaries=stats, candidate_minus=paired_stats, records_audited=len(timings["bytes"]),
                  optimization={k: [min(v), fmean(v), max(v)] for k in
                                ("gap_k", "gap_pct", "repair_k", "packs")
                                for v in [[x[k] for x in trace]]})
    process = psutil.Process().memory_info()
    result["runtime"] = dict(seconds=perf_counter()-start, peak_wset_bytes=getattr(process, "peak_wset", None),
                             python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                             measurements={k: [fmean(v), max(v)] for k, v in timings.items()})
    return json.loads(json.dumps(result, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--save", action="store_true")
    flags.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.save and SAVE.exists():
        parser.error("development.json already exists")
    saved = json.loads(SAVE.read_text(encoding="utf-8")) if args.verify else None
    if args.verify:
        check(saved["sources"] == sources(), "source mismatch")
    with threadpool_limits(limits=1):
        result = run_panel()
    if args.save:
        with SAVE.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            f.write("\n")
    if args.verify:
        check({**result, "runtime": saved["runtime"]} == saved, "development replay mismatch")
    print(json.dumps(dict(disclaimer=NOTICE, checked=result["records_audited"],
                          replay=args.verify, runtime=result["runtime"],
                          reference={k: v["reference"]["mean"] for k, v in result["candidate_minus"].items()}),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
