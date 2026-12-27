"""Solver-free supplementary proof from raw offers and the submitted result.

This verifier does not import the new planner, Campaign, Prices, or a solver.
It checks if one more integral unit is possible, from the final incumbent.
"""

from __future__ import annotations

from collections import defaultdict
from heapq import nlargest

from dispatch import audit
from research.portfolio_solver import review as archived

from .limits import Budget, Interrupted

D = 1_000_000


def _raw(p, x, meter):
    """Build signed rewards directly, retaining the worker attached to each call."""
    vector = x["proof"]
    units = [vector["budget"], *vector["capacity"], *vector["staff"]]
    capacity = [p["budget"], *p["capacity"], *(w["minutes"] for w in p["staff"])]
    threshold = (x["ceiling"] - x["score"]) * D - 1  # rounded UP to be conservative
    lost, switched, moved = p["penalties"]
    items, blocked = p["offers"], set(p["blocked"])
    old = {items[j]["client"]: (j, a) for j, a in p["prior"]
           if items[j]["client"] not in blocked}
    by_client = defaultdict(list)
    for j, offer in enumerate(items):
        if (offer["client"] not in blocked and p["capacity"][offer["channel"]]
                and offer["reserve"] <= p["budget"]):
            by_client[offer["client"]].append(j)
    constant = -lost * len(old)
    menus = []
    for client, choices in by_client.items():
        meter.tick()
        candidates = [(0, 0, ())]
        for j in choices:
            o = items[j]
            worker_ids = range(len(p["staff"])) if not o["channel"] else (None,)
            for worker in worker_ids:
                spend = [(1 + o["channel"], 1)]
                if o["reserve"]:
                    spend.append((0, o["reserve"]))
                if worker is not None:
                    staff = p["staff"][worker]
                    if (o["region"] != staff["region"] or o["product"] not in staff["skills"]
                            or o["minutes"] > staff["minutes"]):
                        continue
                    spend.append((4 + worker, o["minutes"]))
                gain = o["gain"]
                if client in old:
                    previous, assigned = old[client]
                    gain += lost
                    if previous != j:
                        gain -= switched
                    elif assigned != worker:
                        gain -= moved
                if gain > 0:
                    net = gain * D - sum(units[k] * v for k, v in spend)
                    candidates.append((net, gain, tuple(sorted(spend))))
        high = max(r[0] for r in candidates)
        options = [(spend, gain) for value, gain, spend in candidates if high - value <= threshold]
        meter.allow("actions", sum(bool(spend) for spend, _ in options))
        if len(options) == 1:
            use, gain = options[0]
            constant += gain
            for key, amount in use:
                capacity[key] -= amount
                if capacity[key] < 0:
                    return None
        else:
            menus.append(options)
    return constant, capacity, units, menus


def _groups(constant, capacity, units, menus, meter):
    """Single-choice quotas only. No two-menu aggregation or union-find."""
    high = [0] * len(capacity)
    for choices in menus:
        most = {}
        for spend, _ in choices:
            for k, v in spend:
                most[k] = max(most.get(k, 0), v)
        for k, v in most.items():
            high[k] += v
    kept = [k for k, cap in enumerate(capacity) if high[k] > cap]
    positions = {k: j for j, k in enumerate(kept)}
    values = [units[k] for k in kept]
    original = tuple(capacity[k] for k in kept)
    layers, repeated = [], defaultdict(list)
    for serial, options in enumerate(menus):
        if not serial % 1024:
            meter.tick()
        gains = {}
        for raw, reward in options:
            if any(capacity[k] < v for k, v in raw):
                continue
            cost = tuple((positions[k], v) for k, v in raw if k in positions)
            gains[cost] = max(gains.get(cost, reward), reward)
        if not gains:
            return None
        if () in gains and len(gains) <= 2:
            baseline = gains.pop(())
            constant += baseline
            if gains:
                weight, prize = gains.popitem()
                if prize > baseline:
                    repeated[weight].append(prize - baseline)
        else:
            layers.append(list(gains.items()))
    # With skip as the other alternative, no more than q rows of this cost
    # can appear. Keep the best q lifts and process them one client at a time.
    for use, prizes in repeated.items():
        q = min(original[k] // v for k, v in use)
        for gain in nlargest(q, prizes):
            layers.append([((), 0), (use, gain)])
    layers.sort(key=lambda layer: tuple(sorted({k for cost, _ in layer for k, _ in cost})),
                reverse=True)
    if len(original) == 1:
        layers.sort(key=lambda layer: max((v for items, _ in layer for _, v in items),
                                         default=0), reverse=True)
    return layers, original, values, constant


def _obstruction(layers, original, values, constant, target, meter):
    """Prove impossibility of reaching target using ordinary remaining capacity tuples."""
    last = {}
    optimistic = []
    for step, options in enumerate(layers):
        scores = []
        for usage, gain in options:
            scores.append(gain*D - sum(values[k]*v for k, v in usage))
            for k, _ in usage:
                last[k] = step
        optimistic.append(max(scores))
    closing = defaultdict(list)
    for k, step in last.items():
        closing[step].append(k)
    outstanding = sum(optimistic)
    if len(original) == 1:
        required = [max((v for items, _ in row for _, v in items), default=0) for row in layers]
        useful = sum(required)
    frontier = {original: constant}
    meter.state(1)
    priced = [(k, price) for k, price in enumerate(values) if price and k in last]
    for step, options in enumerate(layers):
        meter.tick()
        outstanding -= optimistic[step]
        if len(original) == 1:
            useful -= required[step]
        finish = closing[step]
        if finish:
            priced = [(k, price) for k, price in priced if k not in finish]
        nxt = {}
        meter.allow("transitions", len(frontier) * len(options))
        for serial, (remaining, previous) in enumerate(frontier.items()):
            if not serial % 256:
                meter.tick()
            for cost, benefit in options:
                if any(remaining[k] < amount for k, amount in cost):
                    continue
                balances = list(remaining)
                for k, amount in cost:
                    balances[k] -= amount
                for k in finish:
                    balances[k] = 0
                if len(original) == 1:
                    # No continuation can spend more than this suffix maximum.
                    balances[0] = min(useful, balances[0])
                score = previous + benefit
                bound = D*score + outstanding + sum(price*balances[k] for k, price in priced)
                if bound >= target * D:
                    key = tuple(balances)
                    if key not in nxt or score > nxt[key]:
                        nxt[key] = score
                        meter.state(len(nxt))
        if not nxt:
            return True
        if len(original) == 1 and len(nxt) > 8:
            # Direct, unscaled reward. More remaining resource is always preferable
            # when two partial assignments have achieved the same reward.
            best = None
            for left in sorted(nxt, reverse=True):
                score = nxt[left]
                if best is not None and best >= score:
                    del nxt[left]
                else:
                    best = score
        frontier = nxt
    return max(frontier.values()) < target


def proves(problem, result, meter=None):
    """True iff a completed independent calculation rules out strict improvement."""
    audit.validate(problem)
    audit.audit(problem, result)
    if result["score"] == result["ceiling"]:
        return True
    meter = meter if meter is not None else Budget(clock=False)
    raw = _raw(problem, result, meter)
    if raw is None:
        return True
    prepared = _groups(*raw, meter)
    del raw
    if prepared is None:
        return True
    answer = _obstruction(*prepared, result["score"] + 1, meter)
    meter.tick()
    return answer


def verify(problem, result, record, *, reference=None, prior=None):
    """Replay a public result and all supporting evidence, without invoking v0/v2.

    External v0 and v2 reruns are optional. Their provenance is the caller's job.
    """
    audit.validate(problem)
    audit.audit(problem, result)
    if type(record) is not dict or set(record) != {"plan", "portfolio", "summary"}:
        raise ValueError("Unexpected evidence")
    before, portfolio, summary = record["plan"], record["portfolio"], record["summary"]
    original = archived.verify(problem, before, portfolio, reference=reference)
    if portfolio["mode"] != "guard":
        raise ValueError("Wrong underlying method")
    if prior is not None:
        if type(prior) is not tuple or len(prior) != 2:
            raise ValueError("Expected the two-part v2 return value")
        archived.verify(problem, prior[0], prior[1], reference=reference)
        if (before, portfolio) != prior:
            raise ValueError("Different v2 replay")
    if (result["score"] < before["score"] or result["proof"] != before["proof"]
            or result["score"] > original["upper"]):
        raise ValueError("Not a refinement of this portfolio")
    if result["score"] == before["score"] and result["rows"] != before["rows"]:
        raise ValueError("Incumbent must win a tie")
    if type(summary) is not dict or type(summary.get("upper")) is not int:
        raise ValueError("Malformed summary")
    changed = result["score"] > before["score"]
    winner = "dp" if changed else "v2"
    upper = original["upper"]
    if result["score"] == upper:
        source = "portfolio"
    elif summary.get("certificate") == "separation":
        try:
            valid = proves(problem, result)
        except Interrupted as exc:
            raise ValueError("Supplementary evidence exceeds its limit") from exc
        if not valid:
            raise ValueError("A better assignment exists")
        source, upper = "separation", result["score"]
    else:
        source = "open"
    basis = "optimal" if upper == result["score"] else original["basis"]
    expected = dict(winner=winner, certificate=source, upper=upper, basis=basis)
    if summary != expected or result["strategy"] != f"components_{winner}_{basis}":
        raise ValueError("Summary or strategy inconsistent with evidence")
    return dict(expected, v0_checked=reference is not None, v2_checked=prior is not None)
