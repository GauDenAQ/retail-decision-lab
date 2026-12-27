"""Bounded meet-in-the-middle over remote choices after fixing all calls."""

from __future__ import annotations

from bisect import bisect_right
from heapq import heappop, heappush
from itertools import count

from dispatch.opt_model import D

_INF = 10**50


def _moves(campaign, costs, calls):
    """Each client has one anchor and several possible replacements, including skip."""
    frozen = {campaign.data["offers"][j]["client"] for j, _ in calls}
    residual = campaign.limits[0] - sum(campaign.data["offers"][j]["reserve"] for j, _ in calls)
    options = {}
    for j, q in enumerate(campaign.choices):
        if q.channel and q.client not in frozen and q.reserve <= residual:
            options.setdefault(q.client, []).append(
                (costs.margins[j], q.reward, q.reserve, int(q.channel == 1),
                 int(q.channel == 2), q.offer)
            )
    anchor = {}
    total = [0, 0, 0, 0, 0]
    moves = []
    for i, items in options.items():
        items.append((0, 0, 0, 0, 0, -1))
        items.sort(reverse=True)
        d, gain, spend, sms, app, offer = items[0]
        anchor[i] = offer
        for j, v in enumerate(items[0][:5]):
            total[j] += v
        moves.append([(d - d2, g - gain, b - spend, s - sms, a - app, i, other)
                      for d2, g, b, s, a, other in items[1:]])
    moves.sort(key=lambda menu: (menu[0][0], menu[0][-2]))
    return total, anchor, moves


def _stream(menus):
    """Enumerate variations in non-decreasing lost margin, without a visited set."""
    empty = (0, 0, 0, 0, 0, None)
    yield empty
    if not menus:
        return
    queue = []
    serial = count()

    def push(parent, i, k):
        loss = parent[0] + menus[i][k][0]
        heappush(queue, (loss, next(serial), parent, i, k))

    push(empty, 0, 0)
    while queue:
        loss, _, parent, i, k = heappop(queue)
        _, gain, spend, sms, app, client, choice = menus[i][k]
        current = (loss, gain + parent[1], spend + parent[2], sms + parent[3],
                   app + parent[4], (client, choice, parent[5]))
        yield current
        if k + 1 < len(menus[i]):
            push(parent, i, k + 1)
        if i + 1 < len(menus):
            push(current, i + 1, 0)
            if k == 0:
                push(parent, i + 1, 0)


def _frontiers(states):
    """Key by exact channel changes and retain the best reward at each budget."""
    groups = {}
    for _, gain, spend, sms, app, path in states:
        groups.setdefault((sms, app), []).append((spend, gain, path))
    lookup = {}
    for key, items in groups.items():
        funds, profits, paths = [], [], []
        for b, g, path in sorted(items, key=lambda row: (row[0], -row[1])):
            if not profits or profits[-1] < g:
                funds.append(b)
                profits.append(g)
                paths.append(path)
        lookup[key] = (funds, profits, paths)
    return lookup


def _pair(left, right, residual, base, bound, price, score, work_limit):
    """Scan capacity-compatible signatures and binary search their Pareto frontiers."""
    money, sms, app = residual
    lookup = _frontiers(right)
    best = None
    visits = 0
    capped = False

    def try_signature(key):
        nonlocal score, best
        if key in lookup:
            funds, profits, paths = lookup[key]
            k = bisect_right(funds, money - spend) - 1
            if k >= 0 and base + gain + profits[k] > score:
                score = base + gain + profits[k]
                best = (path, paths[k])

    for loss, gain, spend, s, a, path in left:
        if loss > bound - D * (score + 1):
            break
        u, v = sms - s, app - a
        # Test the exact match first. Often both positive-price quotas must bind.
        try_signature((u, v))
        room = bound - D * (score + 1) - loss
        if min(price) > room or capped:
            continue
        for x, y in lookup:
            visits += 1
            if visits > work_limit:
                capped = True
                break
            if x <= u and y <= v and (x != u or y != v):
                if price[0] * (u - x) + price[1] * (v - y) <= room:
                    try_signature((x, y))
    return score, best, capped


def _expand(anchor, calls, paths):
    result = anchor.copy()
    for path in paths:
        while path is not None:
            i, offer, path = path
            result[i] = offer
    return sorted(calls + [[j, None] for j in result.values() if j >= 0])


def complete(campaign, costs, calls, score, trace, *, budget=4096, work_limit=160_000):
    """Return a strictly better plan with these calls, or None. No status changes."""
    totals, anchor, moves = _moves(campaign, costs, calls)
    margin, gain, spend, sms, app = totals
    base = campaign.score(calls)
    money = campaign.limits[0] - sum(campaign.data["offers"][j]["reserve"] for j, _ in calls)
    caps = campaign.limits[2:4]
    prices = costs.units[2:4]
    bound = D * base + margin + costs.units[0] * money + sum(p * c for p, c in zip(prices, caps))
    residual = money - spend, caps[0] - sms, caps[1] - app
    trace.update(fixed_ceiling=bound // D, sizes=[], exhausted=False)
    if bound // D <= score:
        trace["exhausted"] = True
        return None
    sides = [_stream(moves[k::2]) for k in range(2)]
    states = [[], []]
    paths = None
    size = min(64, budget)
    while size:
        unseen = _INF
        for stream, pool in zip(sides, states):
            while len(pool) <= size:
                item = next(stream, None)
                if item is None:
                    break
                pool.append(item)
                if item[0] > bound - D * (score + 1):
                    break
            if len(pool) > size:
                unseen = min(unseen, pool[size][0])
        score, pair, capped = _pair(states[0][:size], states[1][:size], residual,
                                    base + gain, bound, prices, score, work_limit)
        if pair is not None:
            paths = pair
        trace["sizes"].append(size)
        if not capped and unseen > bound - D * (score + 1):
            trace["exhausted"] = True
            break
        if size == budget:
            break
        size = min(8 * size, budget)
    return _expand(anchor, calls, paths) if paths is not None else None
