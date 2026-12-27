"""Deterministic operating rules for the synthetic campaign."""

from collections import defaultdict
from fractions import Fraction

from .market import overview


def schedule(problem, rule="value"):
    """value: reset all, rank by gain. protect: keep unaffected work first.
    incremental: rank by objective gain over dropping the old appointment.
    density: use gain over dropping per dong reserved.
    """
    if rule not in ("value", "protect", "incremental", "density"):
        raise ValueError("Unknown priority rule")
    p = problem
    offers = p["offers"]
    slots = p["capacity"][:]
    cash = p["budget"]
    load = [m["minutes"] for m in p["staff"]]
    staff = defaultdict(list)
    for k, s in enumerate(p["staff"]):
        for product in s["skills"]:
            staff[s["region"], product].append(k)
    used = set(p["blocked"])
    taken = []
    old = {offers[j]["client"]: (j, a) for j, a in p["prior"]}
    drop, change, move = p["penalties"]

    def fit(j, exact=False):
        o = offers[j]
        i = o["client"]
        if i in used or slots[o["channel"]] == 0 or cash < o["reserve"]:
            return None
        gain = o["gain"]
        past = old.get(i)
        if past and rule != "value":
            gain += drop - (change if j != past[0] else 0)
        if o["channel"]:
            return gain, None
        candidates = staff[o["region"], o["product"]]
        available = [k for k in candidates if load[k] >= o["minutes"]]
        if not available:
            return None
        if past and past[0] == j and rule != "value":
            if past[1] in available:
                return gain, past[1]
            if exact:
                return None
            gain -= move
        agent = min(available, key=lambda k: (len(p["staff"][k]["skills"]), load[k], k))
        return gain, agent

    def book(j, exact=False):
        nonlocal cash
        match = fit(j, exact)
        if match is None or match[0] <= 0:
            return
        agent = match[1]
        o = offers[j]
        slots[o["channel"]] -= 1
        used.add(o["client"])
        if agent is not None:
            load[agent] -= o["minutes"]
        cash -= o["reserve"]
        taken.append([j, agent])

    if rule == "protect":
        for j, a in sorted(p["prior"], key=lambda pair: (-offers[pair[0]]["gain"], pair[0])):
            book(j, True)
    priority = []
    for j, o in enumerate(offers):
        x = fit(j)
        if x is not None and x[0] > 0:
            order = Fraction(x[0], max(1, o["reserve"])) if rule == "density" else x[0]
            priority.append((-order, -x[0], j))
    for _, _, j in sorted(priority):
        book(j)
    return sorted(taken)


def alternatives(problem):
    rules = ("protect", "value", "incremental", "density")
    return {rule: schedule(problem, rule) for rule in rules}


def preferred(problem, plans):
    """Select only on planning information. Ties follow the registered rule order."""
    return max(plans, key=lambda key: overview(problem, plans[key])["score"])
