"""Independent evidence checks. No numerical solver, no worker review or benchmark."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from itertools import accumulate, product
import json

from quality.scheduling_review.cases import enumerate_all
from quality.scheduling_review.proof import require, review

LABELS = ("v0", "v1", "grid", "pair", "sparse", "empty")


def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def digest(x):
    return sha256(canonical(x)).hexdigest()


def stress_value(p):
    """Exact by weight-group counts. Applies to listed stress shapes only."""
    if p["staff"]:
        require(p["n"] <= 6, "Unexpected general stress shape")
        return enumerate_all(p)[0]
    require(not p["prior"] and not p["blocked"] and len(p["offers"]) == p["n"], "Stress histories")
    weights = defaultdict(list)
    for i, offer in enumerate(p["offers"]):
        require(offer["client"] == i and offer["channel"] == 1, "Stress shape")
        if offer["gain"] > 0:
            weights[offer["reserve"]].append(offer["gain"])
    quota, funds = p["capacity"][1], p["budget"]
    groups = []
    for cost, gains in weights.items():
        # At fixed count, the positive gains in descending order dominate.
        prefix = list(accumulate(sorted(gains, reverse=True), initial=0))
        groups.append((cost, prefix))
    groups.sort(key=lambda g: len(g[1]))
    require(1 <= len(groups) <= 3, "Expected one to three reservation groups")
    cost, prefix = groups.pop()
    best = 0
    for counts in product(*(range(min(quota + 1,len(g))) for _,g in groups)):
        capacity = quota - sum(counts)
        budget = funds - sum(k*b for k,(b,_) in zip(counts,groups))
        if capacity >= 0 and budget >= 0:
            used = min(capacity, len(prefix)-1, budget//cost if cost else capacity)
            amount = sum(g[k] for k,(_,g) in zip(counts,groups))
            best = max(best, amount+prefix[used])
    return best


def inspect(p, x, r, *, v0, v1, optimum=None, mode="guard", witnessed=None):
    """Validate a healthy run against a fresh pair. Indeterminate DP is reported separately."""
    require(r["mode"] == mode, "Order")
    plans = r["solutions"]
    if r["errors"]:
        require(r["errors"] == ["v1"] and v1["strategy"] == "v0_" + v0["strategy"]
                and "v1" not in plans and "v0" in plans and dict(v1,strategy=v0["strategy"]) == v0,
                "Unexpected planner failure")
    else:
        require("v1" in plans and canonical(plans["v1"]) == canonical(v1), "Invented v1")
    require(set(plans) <= set(LABELS[:-1]), "Unknown method")
    calls = "v0" in plans
    if witnessed is not None:
        require(witnessed == int(calls), "Call count")
    if calls:
        require(canonical(plans["v0"]) == canonical(v0), "Invented v0")
    else:
        require(mode == "guard", "Mandatory comparison missing")
    for q in [*plans.values(),x,v0]:
        review(p, q, cap=1)
    methods = [m for m in LABELS if m in plans]
    high = max(methods, key=lambda t: plans[t]["score"])
    cheap = min(methods, key=lambda t: plans[t]["ceiling"])
    score, ceiling = plans[high]["score"], plans[cheap]["ceiling"]
    require(score == x["score"] >= max(v0["score"],v1["score"]), "Dominance")
    require(x["rows"] == plans[high]["rows"] and x["proof"] == plans[cheap]["proof"], "Wrong source")
    require(x["ceiling"] == ceiling, "Wrong ceiling")
    signed = []
    upper, confirmed = ceiling, ceiling
    exact_methods = [m for m in ("grid","pair","sparse") if m in plans]
    require(len(exact_methods) <= 1, "Multiple specialists")
    if exact_methods:
        require(optimum is not None and plans[exact_methods[0]]["score"] == optimum, "Unverified specialist")
        upper = confirmed = optimum
    seen = set()
    stats = dict(capped=0, transitions=0)
    for item in r["checks"]:
        require(item["at"] in plans and type(item["upper"]) is int, "Malformed probe")
        require(type(item["limit"]) is int and item["limit"] in (8192,32768), "Wrong limit")
        key = (item["at"],digest(item["tree"]))
        require(item["limit"] == (32768 if key in seen else 8192), "Unexpected escalation")
        seen.add(key)
        target = plans[item["at"]]
        require(target["score"] <= item["upper"] <= target["ceiling"], "Impossible probe")
        if optimum is not None:
            require(item["upper"] >= optimum, "Excluded known optimum")
        upper = min(upper,item["upper"])
        # A repeated request with a larger worker enumeration cap has the same DP witness.
        if key in signed:
            continue
        signed.append(key)
        out = review(p, target, item["tree"])
        require(item["upper"] <= out["split"], "Unjustified raw bound")
        stats["capped"] += sum(e["dp"] == "cutoff" for e in out["leaves"])
        stats["transitions"] += sum(e["transitions"] for e in out["leaves"])
        confirmed = min(confirmed,out["upper"])
    require(score <= min(upper,confirmed), "Bound below feasible plan")
    if optimum is not None:
        require(score <= optimum <= min(upper,confirmed), "Excluded exact optimum")
        confirmed = optimum
    basis = "optimal" if score == upper else "compared"
    require(calls or basis == "optimal", "Missing baseline for an open decision")
    summary = dict(winner=high,price=cheap,upper=upper,basis=basis,v0_called=calls)
    require(canonical(r["summary"]) == canonical(summary), "Malformed summary")
    require(x["strategy"] == f"{mode}_{high}_{basis}", "Wrong conclusion")
    return dict(independent_upper=confirmed, supported=confirmed <= upper, **stats)

