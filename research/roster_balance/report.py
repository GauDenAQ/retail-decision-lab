"""Predeclared descriptive paired comparisons. The sample unit is one day."""
from __future__ import annotations

import csv
import io
from statistics import fmean, stdev
from math import sqrt

from .experiment import LABELS, METRICS, SEEDS, ROOT
from .policy import DELTAS
from .certificate import insist

T19 = 2.093024054408263
PAIRS = (("balanced", "roster"), ("balanced", "fixed"), ("roster", "fixed"))
LEGACY_DIR = ROOT / "research/p09_followup"


def compare_old(rows):
    """Report all deviations, including decision identities, rather than retuning a tie."""
    old = {}
    for r in csv.DictReader(io.StringIO((LEGACY_DIR / "days.csv").read_text(encoding="utf-8"))):
        if r["policy"] not in ("fixed_edf", "roster_edf"):
            continue
        key = ({"normal": 0, "early": -2}[r["scenario"]], int(r["seed"]), r["policy"][:-4])
        insist(key not in old, "duplicate old observation")
        old[key] = r
    differences = []
    for r in rows:
        if r["delta"] not in (-2, 0) or r["policy"] == "balanced":
            continue
        key = (r["delta"], r["seed"], r["policy"])
        baseline = old.pop(key)
        changed = {k: dict(previous=v, current=str(r[k])) for k, v in baseline.items()
                   if k not in ("scenario", "policy") and v != str(r[k])}
        if changed:
            differences.append(dict(delta=key[0], seed=key[1], policy=key[2], fields=changed))
    insist(not old, "missing observations")
    return dict(compared=80, identical=80-len(differences), differences=differences)


def contrast(rows, left, right):
    vals = {k: [rows[s, left][k] - rows[s, right][k] for s in SEEDS] for k in METRICS}
    score = vals["on_time"]
    avg = fmean(score)
    half = T19 * stdev(score) / sqrt(len(score))
    return dict(mean={k: round(fmean(v), 6) for k, v in vals.items()},
                wins=sum(x > 0 for x in score), ties=score.count(0), losses=sum(x < 0 for x in score),
                min=min(score), worst_seeds=[s for s, x in zip(SEEDS, score) if x == min(score)],
                max=max(score), best_seeds=[s for s, x in zip(SEEDS, score) if x == max(score)],
                sd=round(stdev(score), 6), descriptive_t95=[round(avg-half, 6), round(avg+half, 6)])


def summarize(rows):
    insist(len(rows) == len(DELTAS)*len(SEEDS)*len(LABELS), "missing days")
    scenarios = {}
    for d in DELTAS:
        lookup = {(r["seed"], r["policy"]): r for r in rows if r["delta"] == d}
        insist(set(lookup) == {(s, k) for s in SEEDS for k in LABELS}, "incomplete panel")
        for s in SEEDS:
            insist(len({lookup[s, k]["input_sha256"] for k in LABELS}) == 1, "unpaired inputs")
        profiles = {}
        for k in LABELS:
            group = [lookup[s, k] for s in SEEDS]
            low = min(r["on_time"] for r in group)
            profiles[k] = dict(
                mean={m: round(fmean(r[m] for r in group), 6) for m in METRICS},
                min_on_time=low, worst_seeds=[r["seed"] for r in group if r["on_time"] == low],
                max_backlog=max(r["backlog"] for r in group),
                max_p95_wait_min=round(max(r["p95_wait_min"] for r in group), 6))
        scenarios[str(d)] = dict(policies=profiles, contrasts={
            a + "_minus_" + b: contrast(lookup, a, b) for a, b in PAIRS})
    sensitivity = {}
    for label in LABELS:
        means = {d: v["policies"][label]["mean"]["on_time"] for d, v in scenarios.items()}
        sensitivity[label] = dict(worst_mean=min(means.values()),
            worst_deltas=[int(d) for d in means if means[d] == min(means.values())],
            equal_weight_mean=round(fmean(means.values()), 6))
    return dict(notice=rows[0]["notice"], scope="development", n_days=20, jobs_per_day=750,
                unit="hồ sơ đúng hạn / ngày", t_975_df19=T19, scenarios=scenarios,
                sensitivity=sensitivity, legacy=compare_old(rows))
