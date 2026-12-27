"""Paired development summaries. All alternative prices leave schedules fixed."""
from math import sqrt
from statistics import mean, median, quantiles, stdev

from scipy.stats import t

from .planning import METHODS
from .world import NOTICE, UNIT


def rounded(x):
    return round(x, 8)


def describe(values):
    n = len(values)
    mu, sd = mean(values), stdev(values)
    half = float(t.ppf(.975, n-1)) * sd / sqrt(n)
    return dict(n=n, mean=rounded(mu), sd=rounded(sd), median=rounded(median(values)),
                p10=rounded(quantiles(values, n=10, method="inclusive")[0]),
                low=rounded(min(values)), high=rounded(max(values)),
                wins=sum(x > 1e-8 for x in values), losses=sum(x < -1e-8 for x in values),
                ties=sum(abs(x) <= 1e-8 for x in values),
                ci95=[rounded(mu-half), rounded(mu+half)] if sd > 1e-12 else None)


def line(intercept, slope, points, upper_bound=float("inf")):
    root = -intercept/slope if abs(slope) > 1e-12 else None
    return dict(intercept=rounded(intercept), slope=rounded(slope),
                root=rounded(root) if root is not None and 0 <= root <= upper_bound else None,
                values={str(p): rounded(intercept+p*slope) for p in points})


def prices(sample, other):
    def delta(k):
        return mean(m["candidate"][k]-m[other][k] for m in sample)
    fee = delta("option_cost") + delta("move_cost")
    wait = delta("long_wait_count")
    score = delta("score")
    return dict(fees=line(score+fee, -fee, [0, .5, 1, 2, 5, 10]),
                wait=line(score+.5*wait, -wait, [0, .25, .5, 1, 2]))


def summarize(rows, measurements):
    result = dict(disclaimer=NOTICE, unit=UNIT, seeds=[4301, 4330], by_scenario={})
    others = [k for k in METHODS if k != "candidate"]
    for scenario in ("base", "shift", "reversal"):
        selected = [r for r in rows if r["scenario"] == scenario]
        sample = [measurements[r["seed"], scenario] for r in selected]
        def diff(m, other):
            return round(m["candidate"]["score"] - m[other]["score"], 2)
        paired = {k: describe([diff(m, k) for m in sample]) for k in others}
        metrics = {k: {field: rounded(mean(m[k][field] for m in sample))
                       for field in sample[0][k] if field != "status"} for k in METHODS}
        regret = {k: describe([r["regret_"+k] for r in selected])
                  for k in METHODS if "regret_"+k in selected[0]}
        result["by_scenario"][scenario] = dict(
            paired=paired, metrics=metrics, hindsight_regret=regret,
            prices={k: prices(sample, k) for k in others})
        if scenario == "reversal":
            result["same_prefix_to_90"] = {
                str(flag): describe([diff(m, "reference") for r, m in zip(selected, sample, strict=True)
                                     if r["same_to_90"] == flag]) for flag in (0, 1)}
    mixtures = {}
    for k in others:
        a, b = (result["by_scenario"][s]["paired"][k]["mean"] for s in ("shift", "reversal"))
        mixtures[k] = line(a, b-a, [0, .05, .10, .25, .50, .75, 1], upper_bound=1)
    result["reversal_share"] = mixtures
    return result
