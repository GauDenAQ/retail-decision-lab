"""Paired descriptive statistics. Models have different scores, never pool their units."""

from statistics import fmean, stdev, median
from math import sqrt, isfinite
from scipy.stats import t
import numpy as np

TOL = 1e-8


def paired(deltas):
    x = list(deltas)
    n = len(x)
    if n < 2 or not all(type(a) in (float, int) and isfinite(a) for a in x):
        raise ValueError("Require paired, finite values")
    mean = fmean(x)
    sd = stdev(x)
    se = sd / sqrt(n)
    width = float(t.ppf(0.975, n - 1)) * se
    p = None if sd == 0 else float(2 * t.sf(abs(mean / se), n - 1))
    wins = sum(v > TOL for v in x)
    losses = sum(v < -TOL for v in x)
    return dict(
        n=n,
        mean=mean,
        sd=sd,
        median=median(x),
        p10=float(np.quantile(x, 0.10)),
        min=min(x),
        max=max(x),
        wins=wins,
        losses=losses,
        ties=n - wins - losses,
        ci95=None if sd == 0 else [mean - width, mean + width],
        p_two_sided=p,
    )


def holm(pvalues):
    if not pvalues or any(
        v is not None and (not isfinite(v) or not 0 <= v <= 1) for v in pvalues.values()
    ):
        raise ValueError("Invalid p-values")
    order = sorted(pvalues, key=lambda k: 1 if pvalues[k] is None else pvalues[k])
    adjusted = {}
    prior = 0.0
    for i, k in enumerate(order):
        p = pvalues[k]
        if p is None:
            adjusted[k] = None
        else:
            prior = max(prior, min(1.0, (len(order) - i) * p))
            adjusted[k] = prior
    return adjusted


def summarize(rows):
    if len({r["seed"] for r in rows}) != len(rows):
        raise ValueError("Sample contains repeated seeds")
    if len(rows) < 2 or len({r["unit"] for r in rows}) != 1 or len({r["n"] for r in rows}) != 1:
        raise ValueError("Insufficient observations or inconsistent dimensions")
    policies = sorted(rows[0]["methods"])
    if any(sorted(r["methods"]) != policies for r in rows):
        raise ValueError("Mismatched policy set")
    means = {}
    for policy in policies:
        values = [r["methods"][policy] for r in rows]
        keys = sorted(set.intersection(*[set(m) for m in values]))
        means[policy] = {
            k: fmean(m[k] for m in values)
            for k in keys
            if all(type(m[k]) in (int, float) for m in values)
        }

    def score(r, k):
        return r["methods"][k]["score"]

    comparisons = {
        k: paired(score(r, "candidate") - score(r, k) for r in rows)
        for k in policies
        if k != "candidate"
    }
    return dict(
        unit=rows[0]["unit"],
        n=rows[0]["n"],
        seeds=[r["seed"] for r in rows],
        means=means,
        paired=comparisons,
        violations=sum(m["violations"] for r in rows for m in r["methods"].values()),
    )
