"""Solver-free review of a scheduling portfolio and its optional evidence."""

from __future__ import annotations

from heapq import heappop, heappush, nlargest
from math import gcd

from dispatch.audit import audit, validate
from research.scheduling.certificate import verify as check_tree


def _digital(problem):
    """Rebuild available choices from raw data, including any positive phone call."""
    blocked = set(problem["blocked"])
    items = problem["offers"]
    old = {items[j]["client"]: (j, a) for j, a in problem["prior"]
           if items[j]["client"] not in blocked}
    cancel, change, swap = problem["penalties"]
    positive = {}
    for j, o in enumerate(items):
        i, c = o["client"], o["channel"]
        if i in blocked or not problem["capacity"][c] or o["reserve"] > problem["budget"]:
            continue
        lift = o["gain"]
        if i in old:
            lift += cancel - (change if old[i][0] != j else 0)
        if lift <= 0:
            continue
        if c:
            positive.setdefault(i, []).append((o["reserve"], lift, c))
            continue
        for a, worker in enumerate(problem["staff"]):
            if (worker["region"] != o["region"] or o["product"] not in worker["skills"]
                    or worker["minutes"] < o["minutes"]):
                continue
            moved = i in old and old[i][0] == j and old[i][1] != a
            if lift > (swap if moved else 0):
                raise ValueError("A competing call prevents a digital-only proof")
    return -cancel * len(old), positive


def _grid_bound(problem, menus):
    """Integer, one-array descending recurrence. No reconstruction or NumPy."""
    budget = problem["budget"]
    for c in (1, 2):
        minima = []
        for choices in menus.values():
            eligible = [b for b, _, k in choices if k == c]
            if eligible:
                minima.append(min(eligible))
        k = problem["capacity"][c] + 1
        if len(minima) >= k and sum(sorted(minima)[:k]) <= budget:
            raise ValueError("A digital quota may bind")
    step = 0
    for choices in menus.values():
        for b, _, _ in choices:
            step = gcd(step, b)
    step = max(1, step)
    width = min(budget // step, sum(max(b // step for b, _, _ in g) for g in menus.values()))
    if width > 120_000 or (width + 1) * sum(map(len, menus.values())) > 2_500_000:
        raise ValueError("Proof grid too large")
    values = [0] * (width + 1)
    for choices in menus.values():
        options = [(b // step, reward) for b, reward, _ in choices]
        for t in reversed(range(width + 1)):
            value = values[t]
            for b, reward in options:
                if t >= b:
                    value = max(value, reward + values[t-b])
            values[t] = value
    return values[-1]


def _pair_bound(problem, menus):
    """Independent decreasing-cost sweep with channel-specific priority queues."""
    budget = problem["budget"]
    cap = problem["capacity"]
    cheapest = sorted(min(b for b, _, _ in options) for options in menus.values())
    if len(cheapest) >= 3 and sum(cheapest[:3]) <= budget and cap[1] + cap[2] >= 3:
        raise ValueError("Three offers may fit")
    rows = sorted((b, reward, i, c) for i, menu in menus.items() for b, reward, c in menu)
    queues = {1: [], 2: []}
    pos, ans = 0, 0
    for cost, gain, client, channel in reversed(rows):
        ans = max(ans, gain)
        while pos < len(rows) and rows[pos][0] + cost <= budget:
            _, reward, i, c = rows[pos]
            heappush(queues[c], (-reward, i))
            pos += 1
        for c, queue in queues.items():
            if channel == c and cap[c] <= 1:
                continue
            removed = []
            while queue and queue[0][1] == client:
                removed.append(heappop(queue))
            if queue:
                ans = max(ans, gain - queue[0][0])
            for entry in removed:
                heappush(queue, entry)
    return ans


def _sparse_bound(problem, menus):
    """Reverse customer order and do not use the planner's dominance pruning."""
    cap = problem["capacity"]
    frontier = {(0, 0, 0): 0}
    work = 0
    sequence = list(menus.values())
    if all(len(group) == 1 for group in sequence):
        by_weight = {}
        for (item,) in sequence:
            b, gain, c = item
            by_weight.setdefault((b, c), []).append(gain)
        sequence = []
        for (b, c), benefits in by_weight.items():
            quota = min(cap[c], problem["budget"] // b) if b else cap[c]
            sequence.extend([(b, gain, c)] for gain in nlargest(quota, benefits))
    for options in reversed(sequence):
        work += len(frontier) * len(options)
        if work > 500_000 or len(frontier) > 8192:
            raise ValueError("Independent sparse check exceeded its cap")
        nxt = dict(frontier)
        for spend, gain, channel in options:
            for (b, s, a), value in frontier.items():
                if b + spend > problem["budget"]:
                    continue
                if (s if channel == 1 else a) >= cap[channel]:
                    continue
                to = (b + spend, s + (channel == 1), a + (channel == 2))
                nxt[to] = max(nxt.get(to, 0), value + gain)
        frontier = nxt
    return max(frontier.values())


def exact_score(problem, method):
    """Precondition: input has passed dispatch.audit.validate."""
    constant, menus = _digital(problem)
    if method == "grid":
        return constant + _grid_bound(problem, menus)
    if method == "pair":
        return constant + _pair_bound(problem, menus)
    if method == "sparse":
        return constant + _sparse_bound(problem, menus)
    raise ValueError("Unknown exact method")


def verify(problem, result, record, *, reference=None):
    """Replay every certificate. An independent v0 output can also verify provenance."""
    validate(problem)
    audit(problem, result)
    if type(record) is not dict or set(record) != {"mode", "solutions", "checks", "errors", "summary"}:
        raise ValueError("Unexpected portfolio record")
    mode = record["mode"]
    plans, checks, errors = record["solutions"], record["checks"], record["errors"]
    if mode not in ("guard", "compare") or type(plans) is not dict or not plans:
        raise ValueError("Invalid mode or absent plans")
    names = ("v0", "v1", "grid", "pair", "sparse", "empty")
    if not set(plans).issubset(names) or type(errors) is not list or type(checks) is not list:
        raise ValueError("Unknown plan or malformed evidence")
    if len(errors) > 8 or any(s not in ("v0", "v1", "tree", "specialist") for s in errors):
        raise ValueError("Unknown error indicator")
    for name in ("v0", "v1"):
        if name in errors and name in plans:
            raise ValueError("A failed plan also appears as validated")
    if "v1" not in plans and "v1" not in errors:
        raise ValueError("Missing v1 attempt")
    if (mode == "compare" or "v1" in errors) and "v0" not in plans and "v0" not in errors:
        raise ValueError("Missing baseline attempt")
    if "empty" in plans and (len(plans) != 1 or plans["empty"]["rows"]):
        raise ValueError("Invalid emergency plan")
    for plan in plans.values():
        audit(problem, plan)
    winner = max((name for name in names if name in plans), key=lambda name: plans[name]["score"])
    price = min((name for name in names if name in plans), key=lambda name: plans[name]["ceiling"])
    lower, upper = plans[winner]["score"], plans[price]["ceiling"]
    if result["rows"] != plans[winner]["rows"] or result["proof"] != plans[price]["proof"]:
        raise ValueError("Not the best recorded plan and price")
    if len(checks) > 8:
        raise ValueError("Unexpected number of checks")
    for item in checks:
        if type(item) is not dict or set(item) != {"at", "tree", "limit", "upper"}:
            raise ValueError("Malformed price check")
        if item["at"] not in plans or type(item["upper"]) is not int:
            raise ValueError("Unknown proof target")
        d = check_tree(problem, plans[item["at"]], item["tree"], limit=item["limit"])
        if d["secondary_ceiling"] != item["upper"]:
            raise ValueError("Incorrect recorded supplementary bound")
        upper = min(upper, item["upper"])
    for method in ("grid", "pair", "sparse"):
        if method in plans:
            if exact_score(problem, method) != plans[method]["score"]:
                raise ValueError("Incorrect exact plan")
            upper = min(upper, plans[method]["score"])
    if upper < lower:
        raise ValueError("A feasible plan exceeds a claimed upper bound")
    basis = "optimal" if upper == lower else "compared" if "v0" in plans else "degraded"
    if basis == "degraded" and "v0" not in errors:
        raise ValueError("No proof or valid comparison")
    expected = dict(winner=winner, price=price, basis=basis, upper=upper, v0_called=(
        "v0" in plans or "v0" in errors))
    summary = record["summary"]
    if (type(summary) is not dict or type(summary.get("upper")) is not int or
            type(summary.get("v0_called")) is not bool or summary != expected or
            result["strategy"] != f"{mode}_{winner}_{basis}"):
        raise ValueError("Inconsistent portfolio summary")
    if reference is not None:
        audit(problem, reference)
        if "v0" in plans and plans["v0"] != reference:
            raise ValueError("Recorded v0 differs from independent replay")
        if basis != "degraded" and result["score"] < reference["score"]:
            raise ValueError("Dominance contradicted by independent replay")
    return dict(expected, reference_checked=reference is not None)
