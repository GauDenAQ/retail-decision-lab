"""Only draws for calibration enter this stage. No scoring samples or seed."""
from functools import lru_cache
from math import comb

import numpy as np

from . import CAL, N, EPS, FAMILIES, LEVELS, require
from research.reserve_design.design import loss_matrix


@lru_cache(maxsize=8)
def cutoff(level):
    """Find c with P(Bin(1024,level/100)<=c) <= 1/40 by integer arithmetic."""
    require(level in LEVELS, "unknown calibration target")
    p = int(level)
    cumulative = 0
    for k in range(CAL+1):
        cumulative += comb(CAL, k)*p**k*(100-p)**(CAL-k)
        if cumulative*40 > 100**CAL:
            return k-1
    raise ArithmeticError("binomial cutoff")


def decide(plans, counts):
    result = {level: {} for level in LEVELS}
    chosen = {"saturation": plans[0]["picks"], "keep": []}
    for family, path in zip(FAMILIES, (plans[1:22], plans[22:43])):
        series = counts[family]
        require(len(path) == 21 and type(series) is list and 1 <= len(series) <= 21
                and all(type(c) is int and 0 <= c <= CAL for c in series), "invalid counts")
        for level in LEVELS:
            c = cutoff(level)
            n = next((i for i, k in enumerate(series) if k > c), len(series))
            require(n < len(series) or n == 21, "missing stop")
            if level == "05":
                require(len(series) == min(n+1, 21), "continued past failure")
            best = max([*path[:n], plans[0]], key=lambda item: item["plan_value_k"])
            result[level][family] = dict(counts=series[:n+1], passed=n, cutoff=c, selected=best["key"])
            chosen[family if level == "05" else family+"_"+level] = best["picks"]
    return result, chosen


def calibrate(data, plans, demand):
    require(demand.shape == (CAL, N) and np.isfinite(demand).all()
            and demand.min() >= .3 and demand.max() <= 2., "calibration sample")
    counts = {}
    for family, path in zip(FAMILIES, (plans[1:22], plans[22:43])):
        series = []
        for plan in path:
            e = loss_matrix(data, plan["picks"], demand)
            k = int(np.count_nonzero(e.max(axis=1) > EPS))
            series.append(k)
            if k > cutoff("05"):
                break
        counts[family] = series
    return decide(plans, counts)
