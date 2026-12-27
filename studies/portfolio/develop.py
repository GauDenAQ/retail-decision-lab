"""Reproduce development results. Deliberately no CLI option to change the seed range."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from pathlib import Path

import lab  # noqa: F401 -- common single-thread bootstrap
import numpy as np
from scipy.stats import t
from threadpoolctl import threadpool_limits

from retail_lab.engine import code_hash, resources
from . import api, factors, inputs, optimize, validator

SEEDS = tuple(range(3201, 3231))
METHODS = (*inputs.NAMES, "pooled_only")
METRICS = (
    "score",
    "profit",
    "fee",
    "turnover",
    "mean_loss",
    "cvar",
    "penalty",
    "breaches",
    "max_loss",
    "historical_score",
    "fitted_min_gain",
)


def _persist(path, content):
    path.write_text(
        json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8"
    )


def _csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paired(values):
    values = list(values)
    n = len(values)
    sd = statistics.stdev(values)
    mean = statistics.fmean(values)
    radius = float(t.ppf(0.975, n - 1)) * sd / math.sqrt(n)
    return dict(
        n=n,
        mean=mean,
        sd=sd,
        median=statistics.median(values),
        p10=float(np.quantile(values, 0.1)),
        minimum=min(values),
        maximum=max(values),
        ci95=[mean - radius, mean + radius] if sd > 1e-12 else None,
        wins=sum(v > 1e-8 for v in values),
        losses=sum(v < -1e-8 for v in values),
        ties=sum(abs(v) <= 1e-8 for v in values),
    )


def summarize(rows):
    table = {(r["seed"], r["scenario"], r["policy"]): r for r in rows}
    all_keys = {(s, x, p) for s in SEEDS for x in inputs.SCENARIOS for p in METHODS}
    if len(rows) != len(all_keys) or set(table) != all_keys:
        raise ValueError("incomplete development data")
    result = {}
    for scenario in inputs.SCENARIOS:
        trial = {(s, p): table[s, scenario, p] for s in SEEDS for p in METHODS}
        means = {
            p: {k: statistics.fmean(trial[s, p][k] for s in SEEDS) for k in METRICS}
            for p in METHODS
        }
        compare = {}
        for name in ("reference", "baseline", "pooled_only"):
            diffs = {s: trial[s, "candidate"]["score"] - trial[s, name]["score"] for s in SEEDS}
            compare[name] = {**paired(diffs.values()), "worst_seed": min(diffs, key=diffs.get)}
        result[scenario] = dict(
            means=means,
            candidate_minus=compare,
            violations=sum(trial[k]["violations"] for k in trial),
            total_breaches={p: sum(trial[s, p]["breaches"] for s in SEEDS) for p in METHODS},
            repairs=[s for s in SEEDS if trial[s, "baseline"]["repaired"]],
            raw_equal_breaches=sum(trial[s, "baseline"]["raw_equal_breaches"] for s in SEEDS),
            largest_candidate_gap=max(trial[s, "candidate"]["gap"] for s in SEEDS),
        )
    return result


def _trial(seed):
    rows = []
    timings = []
    data = inputs.training(seed)
    regimes = factors.regimes(data)
    fixed = np.asarray(optimize.baseline(data)["weights"])
    pooled = optimize.candidate(data, regimes[:1], fixed)
    gap = validator.verify_proof("candidate", data, pooled, fixed, regimes[:1])
    previous = None
    for scenario in inputs.SCENARIOS:
        start = time.perf_counter()
        record = json.loads(json.dumps(api.run(seed, scenario), allow_nan=False))
        issues = api.audit(record)
        timings.append(time.perf_counter() - start)
        if issues:
            raise RuntimeError(f"audit {seed} {scenario}: {issues}")
        if record["input_hash"] != inputs.fingerprint(data):
            raise ValueError("history changed")
        decisions = record["decisions"]
        if previous is not None and decisions != previous:
            raise ValueError("decision changed after shift")
        previous = decisions
        test = inputs.future(seed, scenario, data["keys"])
        stats = api.measure(data, {**decisions, "pooled_only": pooled}, regimes, test)
        independent = validator._value(data, np.asarray(pooled["weights"]), test)
        if abs(stats["pooled_only"]["score"] - independent["score"]) > 1e-7:
            raise ValueError("ablation score mismatch")
        for policy, metrics in stats.items():
            if policy == "pooled_only":
                bound_gap = gap
            else:
                if metrics != record["methods"][policy]:
                    raise ValueError("replay mismatch")
                bound_gap = validator.verify_proof(policy, data, decisions[policy], fixed, regimes)
            rows.append(
                dict(
                    seed=seed,
                    scenario=scenario,
                    policy=policy,
                    repaired=record["repaired"],
                    raw_equal_breaches=record["raw_equal_breaches"],
                    gap=bound_gap,
                    **metrics,
                )
            )
    return rows, timings


def sensitivity():
    results = []
    for penalty, fee in ((0.45, 0.38), (0.45, 0), (0.45, 0.76), (0, 0.38), (0.90, 0.38)):
        data = inputs.training(SEEDS[0])
        data["settings"].update(penalty=penalty, fee=fee)
        decisions, regimes = api.allocate(data)
        fixed = np.asarray(decisions["baseline"]["weights"])
        for policy, decision in decisions.items():
            validator.verify_proof(policy, data, decision, fixed, regimes)
        for scenario in inputs.SCENARIOS:
            test = inputs.future(SEEDS[0], scenario, data["keys"])
            stats = api.measure(data, decisions, regimes, test)
            for policy, row in stats.items():
                w = np.asarray(decisions[policy]["weights"])
                if abs(row["score"] - validator._value(data, w, test)["score"]) > 1e-7:
                    raise ValueError("sensitivity score mismatch")
                results.append(
                    dict(
                        seed=SEEDS[0],
                        scenario=scenario,
                        policy=policy,
                        multiplier=penalty,
                        fee_percent=fee,
                        **row,
                    )
                )
    return results


def run(out):
    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=False)
    rows, timings = [], []
    try:
        with threadpool_limits(limits=1):
            for seed in SEEDS:
                sample, timing = _trial(seed)
                rows.extend(sample)
                timings.extend(timing)
            report = summarize(rows)
            extra = sensitivity()
        _csv(out / "trials.csv", rows)
        _csv(out / "sensitivity.csv", extra)
        report.update(
            disclaimer=inputs.DISCLAIMER,
            unit=inputs.UNIT,
            seed_range=[SEEDS[0], SEEDS[-1]],
            n=inputs.TRAIN_N,
            test_n=inputs.SCORE_N,
            reference_hash=code_hash("P08"),
            wall_s=round(time.perf_counter() - start, 4),
            median_run_audit_s=round(statistics.median(timings), 4),
            max_run_audit_s=round(max(timings), 4),
            peak_MiB=resources()["process_peak_MiB"],
            threads_requested=1,
        )
        _persist(out / "summary.json", report)
        print(inputs.DISCLAIMER)
        for label in inputs.SCENARIOS:
            print(label, report[label]["candidate_minus"])
        print("seconds", report["wall_s"], "peak MiB", report["peak_MiB"])
    except Exception as exc:
        _persist(
            out / "failed.json",
            dict(
                disclaimer=inputs.DISCLAIMER,
                error=str(exc),
                seed=seed if "seed" in locals() else None,
            ),
        )
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    run(parser.parse_args().out)
