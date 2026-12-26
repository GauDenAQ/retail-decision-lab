"""Weekly envelope balances and scheduled amounts in thousands of VND."""

from __future__ import annotations

import numpy as np


def noise(rng, scale: np.ndarray, weeks: int, shock: float = 0.0) -> np.ndarray:
    """An overspend tail and a common unobserved bill shock in the test period."""
    shape = (len(scale), weeks, 7)
    innovations = rng.normal(0.05, 0.46, shape)
    bills = (rng.random(shape) < 0.075) * rng.uniform(0.8, 3.3, shape)
    return np.rint((innovations - bills - shock) * scale[:, None, None]).astype(int)


def make_accounts(world: dict) -> dict:
    """Thirteen weekly openings, with only the first twelve eligible as history."""
    rng = world["rng"]
    n = len(world["id"])
    order = np.argsort(world["id"])
    if not np.array_equal(np.asarray(world["id"])[order], np.arange(n)):
        raise ValueError("invalid account id")
    scale = np.maximum(10, np.rint(world["spend"][order] / 28)).astype(int)
    income = world["income"][order]
    reserve = np.minimum(5, world["balance"][order] / (12 * scale))
    # These are pre-funded weekly envelopes. They are not a ledger of transfers.
    balance = np.rint(
        (rng.uniform(2, 11, (n, 13)) + reserve[:, None]) * scale[:, None]
    ).astype(int)
    weekdays = np.array([0.8, 0.85, 0.9, 0.8, 1.1, 1.3, 1.2])
    planned = -np.rint(
        rng.uniform(0.75, 1.1, (n, 13, 7)) * weekdays * scale[:, None, None]
    ).astype(int)
    cycle = (rng.integers(0, 4, (n, 1)) + np.arange(13)) % 4
    payroll = rng.integers(0, 7, n)
    ii, ww = np.nonzero(cycle == 0)
    planned[ii, ww, payroll[ii]] += np.rint(income[ii] * 0.26).astype(int)
    ii, ww = np.nonzero(cycle == 2)
    planned[ii, ww, 3] -= 2 * scale[ii]
    errors = noise(rng, scale, 12)
    # Weekly ledger is usable only after the observation timestamp.
    lag = rng.integers(1, 10, (n, 12)) * (rng.random((n, 12)) < 0.30)
    known = (np.arange(12) - 11) * 7 + lag
    accounts = []
    for i in range(n):
        residual = errors[i].tolist()
        for w in np.flatnonzero(known[i] > 0):
            residual[w] = None
        accounts.append(dict(
            id=i, consent=bool(world["consent"][order[i]]),
            recent=int(world["recent"][order[i]]), scale=int(scale[i]),
            balance=balance[i].tolist(), plan=planned[i].tolist(),
            known=known[i].tolist(), residual=residual,
        ))
    return dict(accounts=accounts)


def first_breach(accounts: list[dict], truth: dict, shock_pct: int) -> np.ndarray:
    """Only the scorer can sample the next seven days. Zero encodes no shortfall."""
    size = len(accounts)
    start = np.array([a["balance"][12] for a in accounts], dtype=int)
    plan = np.array([a["plan"][12] for a in accounts], dtype=int).reshape(size, 7)
    scale = np.array([a["scale"] for a in accounts], dtype=int)
    outcomes = noise(truth["rng"], scale, 1, shock_pct / 100)[:, 0, :]
    negative = (start[:, None] + np.cumsum(plan + outcomes, axis=1)) < 0
    return np.where(negative.any(axis=1), negative.argmax(axis=1) + 1, 0)
