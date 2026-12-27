"""Independent exact arithmetic for the 28 analytical controls, plus a MILP benchmark."""

from bisect import bisect_right
from collections import defaultdict
from itertools import accumulate

from .oracle import capacities, menus, need, payoff, usage


def _sms_groups(p, options):
    """Only customers with a single, standalone SMS and no history may be grouped."""
    old = {p["offers"][j]["client"] for j, _ in p["prior"]}
    groups = defaultdict(list)
    rest = []
    for i, choices in enumerate(options):
        if len(choices) == 1:
            continue
        if len(choices) == 2 and i not in old:
            o = p["offers"][choices[1][0]]
            if o["channel"] == 1:
                groups[o["reserve"]].append(o["gain"])
                continue
        rest.append(i)
    states = {(0, 0): 0}
    for amount, scores in groups.items():
        benefits = list(accumulate(sorted(scores, reverse=True), initial=0))
        nxt = {}
        for (spent, qty), value in states.items():
            for add, extra in enumerate(benefits):
                key = spent + amount * add, qty + add
                if key[0] > p["budget"] or key[1] > p["capacity"][1]:
                    break
                nxt[key] = max(value + extra, nxt.get(key, value + extra))
        states = nxt
    return states, rest


def _free_calls(p, options, rest, sms):
    """When every call could run concurrently, the leftover cash alone matters."""
    workers = p["staff"]
    allotted = [0] * len(workers)
    jobs = []
    for i in rest:
        need(len(options[i]) == 2, "Multiple jobs for one person")
        j, a = options[i][1]
        o = p["offers"][j]
        need(o["channel"] == 0, "Expected calls only")
        allotted[a] += o["minutes"]
        jobs.append((o["reserve"], o["gain"]))
    need(len(jobs) <= p["capacity"][0] and not p["prior"], "Call count or penalties")
    need(all(t <= w["minutes"] for t, w in zip(allotted, workers, strict=True)), "Concurrent calls")
    if all(benefit == cost for cost, benefit in jobs):
        # Bit k is set iff some subset costs exactly k. No returned schedule is needed.
        reachable = 1
        for cost, _ in jobs:
            reachable |= reachable << cost

        def best_cash(b):
            mask = (1 << min(b + 1, reachable.bit_length())) - 1
            return (reachable & mask).bit_length() - 1
    else:
        need(all(reward == 1 for _, reward in jobs), "Unsupported rewards")
        cost_prefix = list(accumulate(sorted(w for w, _ in jobs)))

        def best_cash(b):
            return bisect_right(cost_prefix, b)

    return max(value + best_cash(p["budget"] - spent) for (spent, _), value in sms.items())


def _sparse(p, options, rest, sms, indices):
    """Remaining clients. State stores actual used resources with no price pruning."""
    d = [capacities(p)[k] for k in indices]
    states = {}
    for (amount, n), prize in sms.items():
        init = (amount, 0, n, 0, *([0] * len(p["staff"])))
        key = tuple(init[k] for k in indices)
        states[key] = max(states.get(key, prize), prize)
    for i in rest:
        nxt = {}
        for a in options[i]:
            all_usage = usage(p, a)
            take = tuple(all_usage[k] for k in indices)
            benefit = payoff(p, i, a)
            for old, value in states.items():
                key = tuple(t + u for t, u in zip(old, take, strict=True))
                if any(t > b for t, b in zip(key, d, strict=True)):
                    continue
                candidate = value + benefit
                if key not in nxt or nxt[key] < candidate:
                    nxt[key] = candidate
        states = nxt
        need(len(states) <= 300_000, "Independent state budget exceeded")
    return max(states.values())


def exact_control(p, family, label):
    """Specialized for the control families. Ignore all reported optimum labels."""
    options = menus(p)
    sms, rest = _sms_groups(p, options)
    fixed = sum(payoff(p, i, None) for i, g in enumerate(options) if len(g) == 1)
    if family == "ragged" or label in ("powers_8", "powers_17", "proportional"):
        return fixed + _free_calls(p, options, rest, sms)
    if family == "teams":
        # Every quota and the budget are loose. Keep all four worker dimensions.
        need(
            p["capacity"][0] == p["capacity"][2] == p["n"]
            and not p["capacity"][1]
            and not p["prior"]
            and not any(o["reserve"] for o in p["offers"]),
            "Team shape",
        )
        indices = range(4, 4 + len(p["staff"]))
    else:
        need(family in ("known", "links"), "Unsupported family")
        indices = range(len(capacities(p)))
    return fixed + _sparse(p, options, rest, sms, indices)
