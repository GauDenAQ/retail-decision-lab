"""Explicit artificial stress cases. No outcomes, campaigns or held-out records."""

from __future__ import annotations

from random import Random


def remote(items, budget, cap=None):
    n = len(items)
    return dict(n=n, budget=budget, capacity=[0, n if cap is None else cap, 0],
                prior=[], penalties=[0] * 3, blocked=[], staff=[],
                offers=[dict(client=i, product=0, region=0, channel=1, minutes=0,
                             gain=g, reserve=b) for i, (b, g) in enumerate(items)])


def exchange(n=151, unit=1):
    # One large best-density job leaves insufficient money for even the small one.
    return remote([(52 * unit, 5_200_000)] +
                  [(51 * unit, 5_100_000 - i) for i in range(1, n - 1)] +
                  [(50 * unit, 4_975_000)], 101 * unit)


def last_place(k, n=801):
    # k ordinary jobs are too expensive. k jobs including the final one fit
    # only if the k-1 other jobs have the lower cost, starting at index k-1.
    if not 2 <= k <= 80 or not 2*k <= n <= 1000:
        raise ValueError("Outside the analytical test family")
    regular = [(34_000_000 + (i < k-1), 3_400_000 - i) for i in range(n-1)]
    return remote(regular + [(33_000_002, 3_290_000)], (k-1) * 34_000_000 + 33_000_002, k)


def phone():
    return dict(n=2, budget=0, capacity=[2, 0, 0],
                staff=[dict(region=0, skills=[0], minutes=18)],
                offers=[dict(client=i, product=0, region=0, channel=0, minutes=12,
                             gain=40, reserve=0) for i in range(2)],
                prior=[], penalties=[0, 0, 0], blocked=[])


def stress():
    """Yield (family, problem, known optimum). Each formula has a short direct proof."""
    yield "exchange_101", exchange(), 10_074_999
    yield "exchange_scaled", exchange(600, 12_000_000), 10_074_999
    yield "zero_cost", remote([(0, 100)] * 80, 0, 8), 800
    yield "one_short", remote([(500_000_000, 10**9), (500_000_001, 10**9-1)], 10**9), 10**9
    yield "attendance", phone(), 40
    for k in (2, 3, 4, 9, 16, 24, 48, 64):
        answer = (k-1) * 3_400_000 - sum(range(k-1, 2*k-2)) + 3_290_000
        yield f"last_{k}", last_place(k), answer
    for seed in range(7301, 7305):
        rng = Random(seed)
        n = rng.choice((510, 701, 900))
        items = [(100, 100)] * n
        for i in rng.sample(range(480, n), 2):
            items[i] = (99, 99)
        yield f"ties_{seed}", remote(items, 198), 198
        unit = rng.randint(200_000, 12_000_000)
        # A cheap job is the only one that permits a second job. The +1
        # produces a large irregular grid after removing the common divisor.
        p = exchange(n, unit)
        p["offers"][-1]["reserve"] += 1
        p["budget"] += 1
        yield f"pair_{seed}", p, 10_074_999
