"""Reference solution. Enumerate package combinations and subtract whole books."""
from __future__ import annotations

from fractions import Fraction as F
from itertools import combinations

from ..domain import KEEP, checked_case, submission


def policies(c):
    yield KEEP, ()
    variants = sorted(c["packages"], key=lambda v: v["code"])
    for size in (2, 3):
        for group in combinations(variants, size):
            if "".join(p["code"][0] for p in group) != "ABC"[:size]:
                continue
            if any(sorted({p[key] for p in group}) != [p[key] for p in group]
                   for key in ("fee_k", "threshold_k")):
                continue
            yield "+".join(p["code"] for p in group), group


def client(c, g, tariffs, params):
    """Alternatives store (utility, priority, name, margin, benefit expense), in thousands."""
    options = []
    for i, (key, u) in enumerate([("OLD", g["old_net_k"]), ("SINGLE", g["single_net_k"]), ("OUT", 0)]):
        if u is not None:
            fee, cost = c["outside"][key]
            options.append((u, -i, key, fee - cost, 0))
    if g["eligible"]:
        days = c["records_days"]
        average = F(sum(x * days for x in g["balance_30d_k"]), 90)
        rate = min(1, F(g["redeem_pct"] + params["redemption_add"], 100))
        penalty = F(g["weight_pct"] + params["weight_add"], 100)
        for package in tariffs:
            i = "ABC".index(package["code"][0])
            paid = 0 if average >= package["threshold_k"] else package["fee_k"]
            score = g["value_k"][i] - paid * penalty
            expense = rate * package["reward_k"]
            margin = (paid + F(g["usage_k"][i] * params["usage_pct"], 100)
                      - expense - package["service_k"])
            options.append((score, -3-i, package["code"], margin, expense))
    return max(options)[2:]


def book(c, tariffs, world):
    """Recompute absolute contribution in dong, including unchanged customers."""
    params = c["scenarios"][world]
    overhead = sum(p["fixed_k"] for p in tariffs) * c["months"]
    count = sum(g["count"] for g in c["groups"] if g["eligible"])
    campaign = count * params["contact_k"] if tariffs else 0
    revenue, fund = -overhead - campaign, overhead + campaign
    choices = {}
    for g in c["groups"]:
        key, margin, expense = client(c, g, tariffs, params)
        choices[g["group"]] = key
        months = g["count"] * c["months"]
        revenue += months * margin
        fund += months * expense
    if any(F(x * 1000).denominator != 1 for x in (revenue, fund)):
        raise ArithmeticError("Giá trị không nguyên đồng.")
    return int(1000 * revenue), int(1000 * fund), choices


def candidates(c):
    ref = {k: book(c, (), k)[0] for k in c["scenarios"]}
    for code, selected in policies(c):
        outcomes = {k: book(c, selected, k) for k in c["scenarios"]}
        if any(t[1] > c["budget_d"] for t in outcomes.values()):
            continue
        gains = {k: t[0] - ref[k] for k, t in outcomes.items()}
        yield code, gains["base"], min(gains.values())


def solve(case):
    checked = checked_case(case)
    options = list(candidates(checked))
    base = max(options, key=lambda row: row[1])[0]
    robust = max(options, key=lambda row: row[2])[0]
    return submission(checked, base, robust)
