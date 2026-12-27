"""Reconstruct the certificate's numbered columns and price axes. No solver modules."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import lcm

from .contract import PUBLIC, check


@dataclass
class Residual:
    offset: int
    caps: list
    values: list
    resources: list
    owner: list
    domains: list
    axes: list


def compact(book, original, q, floor):
    """Threshold U-D(L+1) is inclusive. Preserve the submitted-order tie rule for branch IDs."""
    slack = book.root(q) - (floor + 1) * PUBLIC
    check(slack >= 0, "price alone sufficient")
    chosen = book.assignment(original)[0]
    groups = []
    fixed = 0
    for i, options in book.menus():
        if len(options) == 1:
            fixed += options[0][2]
            continue
        reduced = [PUBLIC * value - sum(q[k] * u for k, u in vector)
                   for _, _, value, vector in options]
        cutoff = max(reduced) - slack
        items = []
        old = chosen.get(i, [None, None])
        for (j, a, value, vector), v in zip(options, reduced, strict=True):
            if v >= cutoff:
                if [j, a] == old:
                    items.insert(0, (value, vector))
                else:
                    items.append((value, vector))
        groups.append((i, items))

    remaining = book.limits.copy()
    live = tuple(range(len(remaining)))
    while groups:
        totals = Counter()
        for _, items in groups:
            largest = Counter()
            for _, use in items:
                for k, v in use:
                    largest[k] = max(largest[k], v)
            totals.update(largest)
        live = tuple(k for k in live if totals[k] > remaining[k])
        retain = set(live)
        unresolved = []
        for i, items in groups:
            values = {}
            for score, use in items:
                label = tuple((k, x) for k, x in use if k in retain)
                if all(x <= remaining[k] for k, x in label):
                    values[label] = max(values.get(label, score), score)
            if not values:
                return None
            if len(values) > 1:
                unresolved.append((i, [(v, key) for key, v in values.items()]))
            else:
                (use, score), = values.items()
                fixed += score
                for k, x in use:
                    remaining[k] -= x
        if len(unresolved) == len(groups):
            # A swap is safe only within identical footprints and binary menus.
            candidates = defaultdict(list)
            for idx, (_, choices) in enumerate(unresolved):
                if len(choices) == 2:
                    by_usage = {usage: value for value, usage in choices}
                    if () in by_usage:
                        outside = by_usage.pop(())
                        (key, score), = by_usage.items()
                        candidates[key].append((score - outside, idx, outside))
            discard = set()
            for use, candidates_here in candidates.items():
                room = min(remaining[k] // x for k, x in use)
                candidates_here.sort(key=lambda z: -z[0])  # stable customer order
                for rank, (profit, idx, outside) in enumerate(candidates_here):
                    if profit <= 0 or rank >= room:
                        discard.add(idx)
                        fixed += outside
            if not discard:
                return add_axes(book, fixed, remaining, live, unresolved)
            unresolved = [v for idx, v in enumerate(unresolved) if idx not in discard]
        groups = unresolved
    return Residual(fixed, [], [], [], [], [], [])


def slots(cap, lengths):
    """Unbounded minute knapsack proves the valid row, without listing call count tuples."""
    count = {d: cap // d for d in lengths if d <= cap}
    factors = {d: lcm(*count.values()) // q for d, q in count.items()}
    dp = [0] * (cap + 1)
    for t in range(1, cap + 1):
        dp[t] = max([dp[t-1]] + [dp[t-d] + a for d, a in factors.items() if d <= t])
    return dp[cap], factors


def cover_check(cap, lengths, row, rhs):
    """Verify each named inequality by a 0-1 minute DP on its own columns."""
    dp = [0] * (cap + 1)
    for idx, coefficient in row.items():
        for t in range(cap, lengths[idx] - 1, -1):
            dp[t] = max(dp[t], dp[t-lengths[idx]] + coefficient)
    check(dp[-1] <= rhs, "invalid named inequality")


def covers(cap, calls):
    """Column order must match the published local-price format."""
    if len(calls) > 64 or len(set(calls.values())) < 2:
        return
    s = min(calls.values())
    short = [k for k, d in calls.items() if d == s]
    long = [k for k, d in calls.items() if d > s]
    least_long = min(calls[k] for k in long)
    t = 1 + (cap - least_long) // s
    if 1 <= t <= 2:
        for selection in combinations(short, t):
            yield t, dict.fromkeys((*selection, *long), 1)
    k = cap // s
    for j in long:
        a = k - (cap - calls[j]) // s
        if a > max(1, k - len(short)):
            yield k, {j: a, **dict.fromkeys(short, 1)}


def add_axes(book, fixed, remaining, live, groups):
    axes = [("resource", k) for k in live]
    obj = Residual(fixed, [remaining[k] for k in live], [], [], [], [], axes)
    idx = {k: j for j, k in enumerate(live)}
    workers = {k: {} for k in live if k >= 4}
    for i, menu in groups:
        items = []
        for value, use in menu:
            col = len(obj.values)
            items.append(col)
            obj.values.append(value)
            obj.owner.append(i)
            obj.resources.append({idx[k]: x for k, x in use})
            for k, x in use:
                if k >= 4:
                    workers[k][col] = x
        obj.domains.append(items)
    for k, calls in workers.items():
        cap = remaining[k]
        lengths = [12 + 4 * s for s in book.people[k-4]["skills"]]
        rhs, weights = slots(cap, lengths)
        for col, minutes in calls.items():
            obj.resources[col][len(axes)] = weights[minutes]
        axes.append(("slot", k))
        obj.caps.append(rhs)
    if len(axes) > 8:
        count = terms = 0
        for k, calls in workers.items():
            for rhs, row in covers(remaining[k], calls):
                terms += len(row)
                if count >= 768 or terms > 30000:
                    return obj
                cover_check(remaining[k], calls, row, rhs)
                for col, x in row.items():
                    obj.resources[col][len(axes)] = x
                axes.append(("cover", k))
                obj.caps.append(rhs)
                count += 1
    return obj

