"""Exact specialists for digital-only campaigns with provably small state spaces."""

from __future__ import annotations

from bisect import bisect_right
from math import gcd

import numpy as np

from dispatch.opt_model import Campaign

_WORK = 2_500_000
_WIDTH = 120_000


def _slack(campaign):
    """Each quota is redundant if even its cheapest distinct customers exhaust funds."""
    cheapest = [{}, {}, {}]
    for q in campaign.choices:
        d = cheapest[q.channel]
        d[q.client] = min(d.get(q.client, q.reserve), q.reserve)
    for c in (1, 2):
        need = campaign.limits[1 + c] + 1
        if len(cheapest[c]) >= need:
            if sum(sorted(cheapest[c].values())[:need]) <= campaign.limits[0]:
                return False
    return True


def _grid(menus, unit, max_budget):
    # The dispatch contract caps each lift below 1.002e9, and n at 10,000.
    # Values fit in int64. Four digital choices per client fit into uint8.
    values = np.zeros(max_budget + 1, dtype=np.int64)
    chosen = np.zeros((len(menus), max_budget + 1), dtype=np.uint8)
    for i, menu in enumerate(menus):
        last = values.copy()
        for j, option in enumerate(menu, 1):
            size = option.reserve // unit
            candidate = option.reward + last[:max_budget + 1 - size]
            replace = values[size:] < candidate
            values[size:][replace] = candidate[replace]
            chosen[i, size:][replace] = j
    rows, cursor = [], max_budget
    for i in reversed(range(len(menus))):
        j = int(chosen[i, cursor])
        if j:
            pick = menus[i][j - 1]
            rows.append([pick.offer, None])
            cursor -= pick.reserve // unit
    return sorted(rows)


def _top_two(queue, new):
    values = sorted([*queue, new], key=lambda q: (-q.reward, q.offer))
    first = values[0]
    for other in values[1:]:
        if other.client != first.client:
            return first, other
    return (first,)


def _pairs(campaign):
    """Prefix tables of top two distinct clients, one table per digital channel."""
    channels = {1: ([], []), 2: ([], [])}
    for q in sorted(campaign.choices, key=lambda q: q.reserve):
        reserve, top = channels[q.channel]
        reserve.append(q.reserve)
        top.append(_top_two(top[-1] if top else (), q))
    score, best = 0, ()
    for q in campaign.choices:
        if q.reward > score:
            score, best = q.reward, (q.offer,)
        for c, (reserve, top) in channels.items():
            if q.channel == c and campaign.limits[1 + c] < 2:
                continue
            at = bisect_right(reserve, campaign.limits[0] - q.reserve) - 1
            if at >= 0:
                for other in top[at]:
                    if q.client != other.client and q.reward + other.reward > score:
                        score = q.reward + other.reward
                        best = q.offer, other.offer
    return [[j, None] for j in sorted(best)]


def _sparse(campaign, menus):
    """Pareto frontiers for low-cardinality plans with very large irregular spend."""
    frontier = {(0, 0, 0): (0, None)}
    work = 0
    for menu in menus:
        work += len(frontier) * len(menu)
        if work > 150_000:
            return None
        expanded = frontier.copy()
        for (sms, app, cost), (score, path) in frontier.items():
            for q in menu:
                key = sms + (q.channel == 1), app + (q.channel == 2), cost + q.reserve
                if (key[0] <= campaign.limits[2] and key[1] <= campaign.limits[3]
                        and key[2] <= campaign.limits[0]):
                    if key not in expanded or score + q.reward > expanded[key][0]:
                        expanded[key] = score + q.reward, (q.offer, path)
        frontier, best = {}, {}
        for key in sorted(expanded):
            counts = key[:2]
            if expanded[key][0] > best.get(counts, -1):
                frontier[key] = expanded[key]
                best[counts] = expanded[key][0]
        if len(frontier) > 2048:
            return None
    _, path = max(frontier.values(), key=lambda st: st[0])
    rows = []
    while path is not None:
        j, path = path
        rows.append([j, None])
    return sorted(rows)


def try_solve(problem):
    """Return (class, rows, score) or decline when a specialist is inapplicable."""
    c = Campaign(problem)
    if not c.choices or any(not q.channel for q in c.choices):
        return None
    by_client, unit = {}, 0
    for q in c.choices:
        by_client.setdefault(q.client, []).append(q)
        unit = gcd(unit, q.reserve)
    menus = list(by_client.values())
    unit = max(unit, 1)
    hi = min(c.limits[0], sum(max(q.reserve for q in menu) for menu in menus)) // unit
    if hi <= _WIDTH and (hi + 1) * len(c.choices) <= _WORK and _slack(c):
        rows = _grid(menus, unit, hi)
        return "grid", rows, c.score(rows)
    cheapest = sorted(min(q.reserve for q in menu) for menu in menus)
    if len(cheapest) < 3 or sum(cheapest[:3]) > c.limits[0] or sum(c.limits[2:4]) <= 2:
        rows = _pairs(c)
        return "pair", rows, c.score(rows)
    if all(len(group) == 1 for group in menus):
        # For identical resource consumption, at most this many distinct
        # customers can be present. An exchange preserves all constraints.
        groups = {}
        for q in c.choices:
            groups.setdefault((q.channel, q.reserve), []).append(q)
        menus = []
        for (ch, spend), items in groups.items():
            take = c.limits[1 + ch]
            if spend > 0:
                take = min(take, c.limits[0] // spend)
            items.sort(key=lambda q: (-q.reward, q.offer))
            menus.extend([q] for q in items[:take])
    rows = _sparse(c, menus)
    if rows is not None:
        return "sparse", rows, c.score(rows)
    return None
