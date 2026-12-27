"""Reproduce the fixed, descriptive development comparison on a single thread."""

import csv
import json
from pathlib import Path
from statistics import fmean, median, stdev
from time import perf_counter

import lab  # noqa: F401 - project bootstrap before importing numerical libraries
import numpy as np
from scipy.stats import t

from retail_lab import DISCLAIMER
from retail_lab.world import make_world

from . import cash, planner, population as p
from .api import run, audit

HERE = Path(__file__).resolve().parent
SEEDS = range(4501, 4531)
ABLATIONS = {
    "nominal_curve": dict(curves=False),
    "independent": dict(common=False),
    "no_worst": dict(robust=0.0),
}


def clean(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def paired(values):
    x = list(values)
    n = len(x)
    sd = stdev(x)
    half = float(t.ppf(0.975, n - 1)) * sd / n**0.5
    return dict(
        n=n,
        mean=fmean(x),
        sd=sd,
        median=median(x),
        p10=float(np.quantile(x, 0.1)),
        min=min(x),
        max=max(x),
        ci95=[fmean(x) - half, fmean(x) + half] if sd else None,
        wins=sum(d > 1e-8 for d in x),
        ties=sum(abs(d) <= 1e-8 for d in x),
        losses=sum(d < -1e-8 for d in x),
    )


def ablations(q):
    choices = {}
    for label, kwargs in ABLATIONS.items():
        program = planner.build(q, **kwargs)
        choices[label] = planner.emit(program, *planner.optimize(program))
    return choices


def experiment():
    timings = []
    rows = []
    records = []
    for seed in SEEDS:
        profiles, hidden = make_world(p.N, seed)
        idx, q = p.prepare(profiles)
        others = ablations(q)
        future = p.future(hidden, idx, q)
        signatures = set()
        for mode, (curve, rho) in p.SCENARIOS.items():
            start = perf_counter()
            record = clean(run(seed, mode))
            middle = perf_counter()
            errors = audit(record)
            timings.append([middle - start, perf_counter() - middle])
            if errors:
                raise RuntimeError((seed, mode, errors))
            signatures.add((record["input_hash"], record["decisions_hash"]))
            methods = record["methods"]
            variants = cash.settle(q, future, others, curve, rho)
            # For fixed policies, change one factor at a time on the same future draws.
            fixed = {k: record["decisions"][k] for k in ("reference", "candidate")}
            curves_only = cash.settle(q, future, fixed, curve, p.SCENARIOS["base"][1])
            dependence_only = cash.settle(q, future, fixed, p.SCENARIOS["base"][0], rho)
            row = dict(
                seed=seed,
                scenario=mode,
                input_hash=record["input_hash"],
                decisions_hash=record["decisions_hash"],
                eligible=len(idx),
                **{k: r["score"] for k, r in {**methods, **variants}.items()},
            )
            row["delta"] = row["candidate"] - row["reference"]
            for name in fixed:
                decision = fixed[name]
                row[name + "_lp_gap"] = (
                    decision["certificate"]["upper"] - decision["objective"]
                )
                row[name + "_only_curve"] = curves_only[name]["score"]
                row[name + "_only_dependence"] = dependence_only[name]["score"]
            row["disclaimer"] = DISCLAIMER
            rows.append(row)
            records.append(record)
        if len(signatures) != 1:
            raise RuntimeError(f"Decision depends on scenario for seed {seed}")
        print(f"{seed} checked", flush=True)
    result = dict(
        disclaimer=DISCLAIMER,
        stage="development",
        n=p.N,
        paths=p.DRAWS,
        seeds=list(SEEDS),
        unit=p.UNIT,
        scenarios={},
    )
    for mode in p.SCENARIOS:
        local = [r for r in rows if r["scenario"] == mode]
        details = [r["methods"] for r in records if r["scenario"] == mode]
        summary = {}
        for name in p.POLICIES:
            summary[name] = {
                k: fmean(m[name][k] for m in details) for k in details[0][name]
            }
            summary[name]["negative_seeds"] = sum(m[name]["score"] < 0 for m in details)

        def sensitivity(key):
            return paired(r["candidate" + key] - r["reference" + key] for r in local)

        result["scenarios"][mode] = dict(
            means=summary,
            paired={
                k: paired(r["candidate"] - r[k] for r in local)
                for k in (*p.POLICIES, *ABLATIONS)
                if k != "candidate"
            },
            only_curve=sensitivity("_only_curve"),
            only_dependence=sensitivity("_only_dependence"),
            min_delta=min(local, key=lambda r: r["delta"]),
            max_lp_gap={
                k: max(r[k + "_lp_gap"] for r in local)
                for k in ("candidate", "reference")
            },
        )
    return rows, clean(result), timings


if __name__ == "__main__":
    print(DISCLAIMER, flush=True)
    rows, report, timing = experiment()
    with (HERE / "by_seed.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (HERE / "summary.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    for name, times in zip(("run", "audit"), zip(*timing)):
        print(
            name,
            len(times),
            "median_s",
            round(median(times), 5),
            "max_s",
            round(max(times), 5),
        )
