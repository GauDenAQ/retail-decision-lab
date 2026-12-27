"""A prefix envelope indexed by budget and last contact. No P10 solver imports."""

import numpy as np

from . import BASE, LIMIT, NOTICE, SEEDS, UNIT, need


def _values(values, cap):
    a = np.asarray(values)
    need(type(cap) is int and 0 <= cap <= LIMIT, "capacity in 4000 VND units")
    need(a.ndim == 2 and a.shape[1] == 2 and len(a) <= 4096, "shape")
    need(
        a.dtype.kind in "if"
        and np.isfinite(a).all()
        and np.all((-300000 <= a) & (a <= 300000)),
        "score range",
    )
    return a.astype(np.int64 if a.dtype.kind == "i" else np.float64, copy=False)


def envelope(values, cap=LIMIT, *, recover=False):
    """F(b,i) = max(0, max_{j<=i,a>0} F(b-cost[a],j-1)+v[j,a]).

    Only four budget rows are live. A contact at the largest differing UID
    loses ties to skipping that UID, then action 1 beats action 2.
    """
    a = _values(values, cap)
    n = len(a)
    table = np.zeros((4, n + 1), dtype=a.dtype)
    optimum = np.zeros(cap + 1, dtype=a.dtype)
    if recover:
        need(a.dtype.kind == "i", "use integer forecasts for path recovery")
        # 0 is no contact; 2*i+1 and 2*i+2 encode actions 1 and 2, zero-based i.
        code = 2 * np.arange(n, dtype=np.uint16) + 1
        parent = np.zeros((cap + 1, n + 1), dtype=np.uint16)
    for b in range(1, cap + 1):
        cheap = table[(b - 1) % 4, :-1] + a[:, 0]
        if b >= 3:
            assisted = table[(b - 3) % 4, :-1] + a[:, 1]
            if recover:
                selected = code + (assisted > cheap)
            np.maximum(cheap, assisted, out=cheap)
        elif recover:
            selected = code
        row = table[b % 4]
        np.maximum(cheap, 0, out=row[1:])
        np.maximum.accumulate(row, out=row)
        optimum[b] = row[-1]
        if recover:
            records = np.where(row[1:] > row[:-1], selected, 0)
            np.maximum.accumulate(records, out=parent[b, 1:])
    if not recover:
        return optimum
    # Reconstruct all budgets by following predecessors of the last contact.
    plans = np.zeros((cap + 1, n), dtype=np.uint8)
    active = np.arange(1, cap + 1)
    money = active.copy()
    prefix = np.full(cap, n, dtype=np.int64)
    while active.size:
        take = parent[money, prefix].astype(np.int64)
        valid = take > 0
        active = active[valid]
        index, option = np.divmod(take[valid] - 1, 2)
        plans[active, index] = option + 1
        money = money[valid] - 1 - 2 * option
        prefix = index
    return optimum, plans


def exact_spending(values, cap=LIMIT):
    """A separate recursion. Unattainable exact costs stay at -infinity.

    Integer inputs fit exactly in float64 even after adding all 4,096 rows.
    No rounding occurs for the hidden bound.
    """
    a = _values(values, cap)
    exact = np.full(cap + 1, -np.inf)
    exact[0] = 0
    for first, second in a:
        old = exact
        exact = old.copy()
        np.maximum(exact[1:], old[:-1] + first, out=exact[1:])
        np.maximum(exact[3:], old[:-3] + second, out=exact[3:])
    return np.maximum.accumulate(exact)


def projected(model, cap=LIMIT):
    optimum, plans = envelope(model, cap, recover=True)
    need(np.array_equal(optimum, exact_spending(model, cap)), "integer optimum")
    need((np.diff(optimum) >= 0).all(), "forecast must be nondecreasing")
    return optimum, plans


def heuristics(t, untreated, cap=LIMIT):
    """Input rows in increasing UID order. Build each comparator for every cap."""
    values = _values(t, cap)
    need(values.dtype.kind == "i", "rounded positive scores")
    p = np.asarray(untreated)
    need(p.shape == (len(t),) and ((0 <= p) & (p <= 1)).all(), "risk probabilities")
    limits = np.arange(cap + 1)
    ranks = np.argsort(np.argsort(p, kind="stable"))
    risk = (limits[:, None] > ranks).astype(np.uint8)
    ratio = np.zeros_like(risk)
    # Rank by 12,000 times forecast gain / fee, with UID and action as tie breakers.
    queue = sorted(
        (-(int(value) * (3 if j == 0 else 1)), i, j + 1)
        for i, gains in enumerate(values)
        for j, value in enumerate(gains)
        if value > 0
    )
    left = limits.copy()
    for _, i, action in queue:
        cost = 1 if action == 1 else 3
        take = (left >= cost) & (ratio[:, i] == 0)
        ratio[take, i] = action
        left[take] -= cost
    return dict(ratio=ratio, risk=risk, none=np.zeros_like(risk))


def policy_inputs(data):
    """Restrict labels and reconstruct the precomputed gains before using them."""
    need(
        type(data) is dict
        and set(data) == {"seed", "version", "notice", "budget", "rows"}
        and data["version"] == 1
        and data["notice"] == NOTICE
        and data["budget"] == BASE * UNIT
        and type(data["seed"]) is int
        and data["seed"] in SEEDS,
        "unexpected pre-decision data",
    )
    rows = data["rows"]
    need(0 < len(rows) <= 4096, "cohort size")
    need(
        all(
            set(row) == {"id", "margin", "T", "R", "t", "r"}
            and type(row["id"]) is int
            and row["id"] >= 0
            for row in rows
        ),
        "pre-decision fields",
    )
    ids = np.array([r["id"] for r in rows], dtype=np.int64)
    margins = np.array([r["margin"] for r in rows], dtype=float)
    need(
        (np.diff(ids) > 0).all() and ((70000 <= margins) & (margins <= 270000)).all(),
        "identity or margin",
    )
    inputs = {}
    for model in ("T", "R"):
        values = np.asarray([r[model.lower()] for r in rows])
        p = np.asarray([r[model] for r in rows], dtype=float)
        need(p.shape == (len(rows), 3) and ((0 <= p) & (p <= 1)).all(), "probabilities")
        expected = np.rint(
            ((margins[:, None] / 1000) * (p[:, 1:] - p[:, :1]) - [4, 12]) * 1000
        )
        need(
            values.dtype.kind == "i" and np.array_equal(values, expected),
            "rounded gains",
        )
        inputs[model] = values
    return inputs


def decide(data):
    """No outcome object exists on this side of the handoff."""
    values = policy_inputs(data)
    optima, plans = {}, {}
    for model in ("T", "R"):
        optima[model], plans[model] = projected(values[model])
    plans.update(heuristics(values["T"], [r["T"][0] for r in data["rows"]]))
    for matrix in plans.values():
        matrix.setflags(write=False)
    return values, optima, plans
