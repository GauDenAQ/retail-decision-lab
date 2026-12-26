"""Expected daily incremental cash flows. No optimization logic."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

PERIODS = 90
OFFERS = [(kind, days) for kind in (1, 2) for days in (15, 30, 45)]
UNITS = np.array([kind * days // 15 for kind, days in OFFERS], dtype=int)


@lru_cache(maxsize=32)
def kernel(season: float, persistence: float) -> tuple:
    """Compress 90 daily cash flows by common region, segment and plan.

    A new flow on day t contributes to all following closing balances through
    a finite geometric sum. No terminal value is credited beyond day 90.
    """
    days = np.arange(1, PERIODS + 1)
    revenue, balance, end = (np.empty((4, 3, 6)) for _ in range(3))
    for reg in range(4):
        factor = 1 + season * (
            0.16 * np.sin(2 * np.pi * (days + 3 * reg) / 30)
            + 0.09 * np.cos(2 * np.pi * (days + reg) / 7)
            + 0.12 * (days % 30 <= 3)
        )
        for group in range(3):
            carry = 0.66 + 0.05 * group
            annuity = (1 - carry ** (PERIODS + 1 - days)) / (1 - carry)
            for j, (kind, length) in enumerate(OFFERS):
                floor = min(1.0, persistence * (0.22 + 0.115 * group + 0.07 * (kind - 1)))
                active = floor + (1 - floor) * np.exp(-np.maximum(days - length, 0) / 18)
                revenue[reg, group, j] = (active * factor).sum()
                balance[reg, group, j] = active @ (factor * annuity)
                end[reg, group, j] = active[-1]
    for arr in (revenue, balance, end):
        arr.flags.writeable = False
    return revenue, balance, end


def economics(data: dict, p: dict, truth: dict | None = None) -> dict:
    reg, group, household = (
        np.asarray(data[k], dtype=int) for k in ("region", "segment", "household")
    )
    digital = np.asarray(data["digital"])
    active = np.asarray(data["activity"])
    sales = np.asarray(data["turnover"])
    observed_internal = np.asarray(data["internal"])
    if truth is None:
        demand = sensitivity = np.ones(len(group))
    else:
        demand = np.asarray(truth["demand"])[2 * household]
        sensitivity = np.asarray(truth["sensitivity"])[2 * household]
    internal = np.minimum(1.0, p["internal_scale"] * observed_internal * sensitivity)
    p0 = 0.07 + 0.4 * digital + 0.15 * active
    rate = np.column_stack((0.17 + 0.16 * digital, 0.19 + 0.28 * active + 0.12 * group))
    # Additional activation in the support window, before decay.
    extra = np.stack(
        [(1 - p0) * (1 - np.exp(-demand * rate[:, kind - 1] * days / 15)) for kind, days in OFFERS],
        axis=1,
    )
    turnover, balances, ending = (
        factor[reg, group] for factor in kernel(p["season"], p["persistence"])
    )
    gross = sales[:, None] * extra
    external = gross * (1 - internal[:, None])
    net_balance = external * balances
    contribution = (
        external * turnover * p["take_rate"] / 10000
        + net_balance * p["funding_rate"] / 36500
        - p["unit_k"] * UNITS
    )
    return dict(
        profit=contribution,
        balance_days=net_balance,
        gross_days=gross * balances,
        p0=p0,
        lift=extra,
        sustained_lift=extra * ending,
    )
