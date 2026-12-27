"""Independent backward dynamic program indexed by the inventory before service."""

import numpy as np


def _check(condition):
    if not condition:
        raise ValueError("Invalid state or capacity in the hindsight check")


def opportunity(stock, capacity, demand):
    """Best achievable service with each allowed number of visits, between zero and N*T."""
    demands = np.asarray(demand)
    start = np.asarray(stock)
    high = np.asarray(capacity)
    _check(demands.ndim == 2 and demands.dtype.kind in "iu" and (demands >= 0).all()
           and (demands <= 10000).all() and start.dtype.kind in "iu" and high.dtype.kind in "iu")
    n, days = demands.shape
    _check(1 <= n <= 180 and 1 <= days <= 14 and start.shape == high.shape == (n,)
           and ((0 <= start) & (start <= high) & (1 <= high) & (high <= 128)).all())
    start, high, demands = (x.astype(np.int64) for x in (start, high, demands))
    # Work in served units. A full refill weakly dominates a partial one at equal trip count.
    machine = np.arange(n)
    stock_grid = np.arange(int(high.max())+1)[None, :]
    valid = np.minimum(stock_grid, high[:, None])
    value = np.zeros((n, valid.shape[1], days+1), dtype=np.int64)
    for t in reversed(range(days)):
        today = np.minimum(valid, demands[:, t, None])
        after = valid - today
        wait = today[:, :, None] + value[machine[:, None], after]
        refill = wait[machine, high, :-1]
        wait[:, :, 1:] = np.maximum(wait[:, :, 1:], refill[:, None, :])
        value = wait
    offers = value[machine, start]

    # At most b visits in total. Keep the network capacity value for b=0,...,N*T.
    best = np.zeros(1, dtype=np.int64)
    for profits in offers:
        previous = np.concatenate((np.full(days, -10**9), best, np.full(days, best[-1])))
        windows = np.lib.stride_tricks.sliding_window_view(previous, days+1)
        best = (windows + profits[::-1]).max(axis=1)
    _check(np.all(np.diff(best) >= 0) and best[-1] == np.minimum(high[:, None], demands).sum())
    return best


def certify(data, demand, held):
    n, days = demand.shape
    used = sum(x > 0 for row in held for x in row)
    k = held.shape[1]
    _check(0 <= k < days and held.shape == (n, k) and held.dtype.kind in "iu"
           and np.all(held >= 0) and np.all(held <= np.asarray(data["capacities"])[:, None])
           and used <= data["visits"])
    current = np.asarray(data["initial"], dtype=np.int64)
    made = 0
    for t in range(k):
        current = current + (held[:, t] - current).clip(min=0)
        actual = np.minimum(demand[:, t], current)
        made += int(actual.sum())
        current -= actual
    service = made + opportunity(current, data["capacities"], demand[:, k:])
    total = int(demand.sum())
    minimum = (49*total + 49)//50
    threshold = int(np.searchsorted(service, minimum))
    served = int(service[min(len(service)-1, data["visits"]-used)])
    return {
        "spent": int(used), "lost": int(demand[:, :k].sum())-made,
        "least_total_visits": None if threshold == len(service) else int(used)+threshold,
        "best_lost": total-served, "attainable": served >= minimum,
        "gap": max(0, minimum-served), "physical_lost": total-int(service[-1]),
    }


def shared(lows, highs, caps):
    """Recover the common-day inventory inequality with scalar arithmetic."""
    _check(np.array_equal(lows[:, :7], highs[:, :7]))
    required = 0
    inside = outside = 0
    for q, r, limit in zip(lows.tolist(), highs.tolist(), caps, strict=True):
        debt = 0
        for t, x in enumerate(r):
            impossible = max(0, x-limit)
            if 7 <= t <= 9:
                inside += impossible
                required += max(0, x-q[t]-debt)
                debt += max(0, q[t]-x)
            else:
                outside += impossible
    remaining = int(highs.sum())//50 - outside
    return dict(inventory_plus_lost=required, physical_ok=remaining >= inside,
                min_idle_if_met=max(0, required-remaining) if remaining >= inside else None)
