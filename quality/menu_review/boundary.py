"""Reconcile both integer tie diagnostics without changing locked observations.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from fractions import Fraction
import math

import numpy as np

from . import DEV, NOTICE, require, replay
from .book import FIXED

PIN = "1e5b7c8799fb0b09a14562a0b01e102900c1e3c746e96bbbf0c5cf35a0d0fc4f"
TIE = 1e-9
EDGE = 5e-10
ONE = Fraction(1, 10**9)


def reference(path, sha, read):
    require(sha(path) == PIN, "changed tie reference")
    data = read(path)
    require(data["notice"] == NOTICE and [item["seed"] for item in data["rows"]] == list(DEV),
            "reference order")
    return {item["seed"]:item for item in data["rows"]}


def posterior(p, m, k, values, pair):
    """Binomial likelihood with a common integer denominator; no BLAS or PMF."""
    ratios = [float(x).as_integer_ratio() for x in p]
    require(len(ratios)==len(values) and all(0 < n < d for n,d in ratios), "posterior domain")
    # Binary64 denominators are powers of two. At a fixed K the common binomial
    # coefficient, uniform prior and D**m all cancel before any division.
    d = max(b for _,b in ratios)
    nums = [a*(d//b) for a,b in ratios]
    weights = [a**k*(d-a)**(m-k) for a in nums]
    total = sum(weights)
    exact = [sum(w*Fraction.from_float(float(x)) for w,x in zip(weights,values[:,a]))/total
             for a in pair]
    probs = [w/total for w in weights]
    full = np.array([math.fsum(p*v for p,v in zip(probs,column))
                     for column in values.T.tolist()])
    return exact,full


def measure(means, pair, levels):
    """Use the original binary64 comparison order, including the threshold subtraction."""
    gaps, mismatches = [], []
    for side,q in enumerate(levels):
        scores = [q*v-(1-q)*float(FIXED[a]) for a,v in zip(pair,means,strict=True)]
        gap = scores[1]-scores[0]
        require(abs(gap-TIE) < EDGE, "not a threshold tie")
        target = int(scores[0] < max(scores)-TIE)
        if target != side:
            mismatches.append(side)
        gaps.append(gap)
    require(gaps[0] < gaps[1] and len(mismatches) <= 1, "inconsistent tie direction")
    return dict(count=len(mismatches), sides=mismatches, gaps=gaps)


def inspect(ref, values, p, means, lottery, weights, ties):
    """Prove both diagnostics concern only one independently discovered menu switch."""
    left,right = lottery
    require(left.m == right.m == 144 and left.j == right.j == 0, "unexpected design")
    changed = np.flatnonzero(left.action[0] != right.action[0])
    require(len(changed) == 1, "unexpected number of menu switches")
    k = int(changed[0])
    pair = [int(a.action[0,k]) for a in lottery]
    require(k == ref["k"] and pair == ref["actions"] and pair[0] < pair[1], "switch identity")
    grid = 2**48
    require(all((w*grid).is_integer() for w in weights) and
            weights[1]-weights[0] == 1/grid, "adjacent search points")
    levels = [.25+.75*w for w in weights]
    exact,full = posterior(p,144,k,values,pair)
    require(np.max(abs(full-means[k])) < 1e-6, "posterior reconstruction")
    original = [float.fromhex(value) for value in ref["means_hex"]]
    current = [float(means[k,j]) for j in pair]
    require(len(original)==2 and all(abs(x-Fraction.from_float(y)) < ONE/2
            for sample in (original,current) for x,y in zip(exact,sample,strict=True)),
            "tie posterior disagrees with integer likelihood")
    fixed = [int(FIXED[j]) for j in pair]
    for q in levels:
        # Remove the two contenders and check every other action is separated.
        for vector in (full,means[k]):
            scores = q*vector-(1-q)*FIXED
            smaller = min(scores[pair])
            scores[pair] = -np.inf
            require(smaller-scores.max() > 1e-6, "unexpected third candidate")
        level = Fraction.from_float(q)
        gap = level*(exact[1]-exact[0])-(1-level)*(fixed[1]-fixed[0])
        require(abs(gap-ONE)<ONE/2, "exact threshold discrepancy")
    archived = measure(original,pair,levels)
    actual = measure(current,pair,levels)
    # action_check accumulated *all* mismatches. This pair is a subset, so equality
    # rules out any other mismatch, even in very low probability cells.
    replay.compare(actual["count"],ties,"/current/edge_ties")
    return dict(seed=ref["seed"], k=k, actions=pair, reference=archived, current=actual)


def compare(current, reference_report, edges):
    """Use the two measured integer counts, then compare all remaining fields normally."""
    require([e["seed"] for e in edges] == list(DEV), "incomplete boundary review")

    def checked(report, mode):
        details = []
        for item,e in zip(report["details"],edges,strict=True):
            require(item["seed"] == e["seed"], "tie seed")
            plan = dict(item["plan"])
            require("edge_ties" in plan, "missing edge count")
            replay.compare(e[mode]["count"],plan.pop("edge_ties"),
                           f"/{mode}/{item['seed']}/edge_ties")
            details.append(dict(item,plan=plan))
        return dict(report,details=details)

    return replay.compare(checked(current,"current"),checked(reference_report,"reference"))


def summary(edges):
    return dict(switches=len(edges),
                reference=[e["seed"] for e in edges if e["reference"]["count"]],
                current=[e["seed"] for e in edges if e["current"]["count"]],
                changed=[e["seed"] for e in edges if e["current"]["sides"] != e["reference"]["sides"]],
                max_distance=max(abs(g-TIE) for e in edges
                                 for k in ("current","reference") for g in e[k]["gaps"]))
