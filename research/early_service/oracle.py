"""Retrospective diagnostics only. No function here may be called from a decision."""

from __future__ import annotations

import numpy as np


def _check(ok):
    if not ok:
        raise ValueError("Invalid retrospective instance")


def profile(initial, capacity, demand):
    """Minimum lost volume for every affordable visit count, with perfect foresight."""
    d = np.asarray(demand)
    s, c = map(np.asarray, (initial, capacity))
    _check(d.ndim == 2 and d.dtype.kind in "iu" and 0 < len(d) <= 180 and
           1 <= d.shape[1] <= 14 and np.all((0 <= d) & (d <= 10000)))
    n, days = d.shape
    _check(s.shape == c.shape == (n,) and s.dtype.kind in "iu" and c.dtype.kind in "iu" and
           np.all((s >= 0) & (s <= c) & (c > 0) & (c <= 128)))
    s, c = s.astype(np.int64), c.astype(np.int64)
    cumulative = np.zeros((days+1, n), dtype=np.int64)
    cumulative[1:] = d.T.cumsum(axis=0)
    no_visit = np.maximum(cumulative - s, 0)
    # edge[t,u] pays lost demand from t through u-1 after a full refill on t.
    edge = np.maximum(cumulative[None, :, :] - cumulative[:, None, :] - c, 0)
    costs = np.empty((n, days+1), dtype=np.int64)
    costs[:, 0] = no_visit[-1]
    tail = edge[:-1, -1, :]
    for k in range(1, days+1):
        if k > 1:
            # Tail begins with a visit at t, and has k-1 further visits strictly later.
            before = np.empty((len(tail)-1, n), dtype=np.int64)
            for t in range(len(before)):
                before[t] = (edge[t, t+1:len(tail)] + tail[t+1:]).min(axis=0)
            tail = before
        costs[:, k] = (no_visit[:len(tail)] + tail).min(axis=0)

    # Independent min-plus updates. The vector after machine i has i*days+1 entries.
    frontier = np.zeros(1, dtype=np.int64)
    for menu in costs:
        new = np.full(len(frontier)+days, 10**12, dtype=np.int64)
        for k, loss in enumerate(menu):
            target = new[k:k+len(frontier)]
            np.minimum(target, frontier + loss, out=target)
        frontier = new
    _check(frontier[-1] == np.maximum(d.astype(np.int64)-c[:, None], 0).sum())
    return np.minimum.accumulate(frontier)


def evaluate(data, demand, fixed):
    """A fixed prefix followed by free access to every remaining day."""
    start = fixed.shape[1]
    capacity = np.asarray(data["capacities"], dtype=np.int64)
    supply = np.asarray(data["initial"], dtype=np.int64)
    _check(0 <= start < demand.shape[1] and fixed.shape[0] == len(capacity) and
           fixed.dtype.kind in "iu" and np.all((fixed >= 0) & (fixed <= capacity[:, None])))
    used, lost = int(np.count_nonzero(fixed)), 0
    _check(used <= data["visits"])
    for t, target in enumerate(fixed.T):
        delta = np.maximum(supply, target)-demand[:, t]
        lost += int(np.maximum(0, -delta).sum())
        supply = np.maximum(delta, 0)
    frontier = profile(supply, capacity, demand[:, start:]) + lost
    tolerance = int(demand.sum()) // 50
    reached = np.flatnonzero(frontier <= tolerance)
    minimum = used + int(reached[0]) if reached.size else None
    possible = int(frontier[min(len(frontier)-1, data["visits"]-used)])
    return dict(spent=used, lost=lost, best_lost=possible, physical_lost=int(frontier[-1]),
                least_total_visits=minimum, attainable=possible <= tolerance,
                gap=max(0, possible-tolerance))


def common_prefix(quiet, surge, capacities):
    """Necessary quiet-world idle inventory under a common day-7,8,9 appointment plan."""
    q, r = np.asarray(quiet), np.asarray(surge)
    c = np.asarray(capacities, dtype=np.int64)
    _check(q.shape == r.shape == (len(c), 14) and q.dtype.kind in "iu" and r.dtype.kind in "iu" and
           np.all(q >= 0) and np.all(r >= 0) and np.array_equal(q[:, :7], r[:, :7]))
    q, r = q.astype(np.int64), r.astype(np.int64)
    # Inventory in the quiet world can trail the other stock by no more than
    # the sum of prior positive demand differences in the wrong direction.
    debt = np.zeros(len(c), dtype=np.int64)
    required = 0
    for day in (7, 8, 9):
        diff = r[:, day]-q[:, day]
        required += int(np.maximum(0, diff-debt).sum())
        debt += np.maximum(0, -diff)
    unavoidable = np.maximum(0, r-c[:, None])
    tolerance = int(r.sum())//50
    spare = tolerance - int(unavoidable[:, :7].sum() + unavoidable[:, 10:].sum())
    viable = tolerance >= int(unavoidable.sum())
    return dict(inventory_plus_lost=required, physical_ok=viable,
                min_idle_if_met=max(0, required-spare) if viable else None)


def segment(data, target, path):
    """Idle inventory and lost demand on the deliberately unobservable block."""
    current = np.array(data["initial"])
    idle = lost = 0
    for day in range(10):
        diff = np.maximum(current, target[:, day])-path[:, day]
        current = np.maximum(0, diff)
        if day >= 7:
            idle += int(current.sum())
            lost += int(np.maximum(0, -diff).sum())
    return idle, lost
