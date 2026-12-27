"""Decisions and small dual witnesses. Only observed data may enter this module."""

from __future__ import annotations

import warnings

import numpy as np
from scipy.optimize import linprog

from projects.P08 import model

GAP = 0.025
MAX_ROUNDS = 100


def _lp(cost, A, b, eq, rhs, bounds):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        res = linprog(
            cost,
            A_ub=A,
            b_ub=b,
            A_eq=[eq],
            b_eq=[rhs],
            bounds=bounds,
            method="highs",
            options={
                "threads": 1,
                "time_limit": 8,
                "primal_feasibility_tolerance": 1e-9,
                "dual_feasibility_tolerance": 1e-9,
            },
        )
    if not res.success:
        raise RuntimeError(f"LP failed with status {res.status}: {res.message}")
    return res


def _constraints(data):
    c = data["settings"]
    p, t, r = np.asarray(data["keys"]).T
    B = np.vstack(
        [
            *(p == j for j in range(3)),
            *(r == j for j in range(4)),
            -(t == 0).astype(float),
            data["loss"],
        ]
    )
    h = np.r_[
        np.full(3, c["product_max"]),
        np.full(4, c["region_max"]),
        -c["min_short"],
        np.full(len(data["loss"]), c["loss_limit"]),
    ]
    # Bx is a convex combination of the row entries. Drop provably redundant rows.
    active = np.flatnonzero(B.max(axis=1) > h)
    return B[active], h[active], active


def _structural(data):
    B, h, ids = _constraints(data)
    m = len(data["old"])
    identity = np.eye(m)
    w0 = data["old"]
    A = np.vstack(
        [np.c_[B, np.zeros_like(B)], np.c_[identity, -identity], np.c_[-identity, -identity]]
    )
    rhs = np.r_[h, w0, -w0]
    eq = np.r_[np.ones(m), np.zeros(m)]
    bounds = [(0, data["settings"]["cell_max"])] * m + [(0, None)] * m
    return A, rhs, eq, bounds, ids


def _sparse(ids, x):
    return [[int(i), float(v)] for i, v in zip(ids, x, strict=True) if v > 0]


def _dual(sol, ids):
    return dict(
        nu=-float(sol.eqlin.marginals[0]),
        mu=_sparse(ids, -sol.ineqlin.marginals[: len(ids)]),
        upper=-float(sol.fun),
    )


def baseline(data):
    """Keep equal weights when feasible. Otherwise minimize the required L1 change."""
    old = data["old"]
    if model.fits(data, old):
        return dict(policy="equal", weights=old.tolist(), proof=None)
    A, rhs, eq, bounds, ids = _structural(data)
    sol = _lp(1 - eq, A, rhs, eq, 1, bounds)
    return dict(policy="l1_repair", weights=sol.x[: len(old)].tolist(), proof=_dual(sol, ids))


def _reference_proof(data, w):
    """Fit a dual bound at an existing optimum. Only tied VaR scenarios need free masses."""
    c = data["settings"]
    B, h, ids = _constraints(data)
    L = data["loss"]
    old = data["old"]
    m = len(w)
    losses = L @ w
    count = (1 - c["alpha"]) * len(L)
    # Round-off at integer tail sizes should not add an extra scenario.
    q = np.sort(losses)[::-1][int(np.ceil(round(count, 10))) - 1]
    above = losses > q + 1e-8
    ties = np.flatnonzero(np.abs(losses - q) <= 1e-8)
    mass = max(0, 1 - int(above.sum()) / count)
    factor = c["fund"]
    fee = factor * c["fee"] * 0.005
    constant = factor * (data["pre"] - L.mean(axis=0) - c["penalty"] * L[above].sum(axis=0) / count)
    # Variables: free equality price, nonnegative row prices, coordinate maxima, tail masses.
    rows, rhs = [], []
    for x in (np.zeros(m), old, np.full(m, c["cell_max"])):
        rows.append(
            np.c_[
                -x, -B.T * x[:, None], -np.eye(m), -c["penalty"] * factor * L[ties].T * x[:, None]
            ]
        )
        rhs.append(fee * np.abs(x - old) - constant * x)
    cost = np.r_[1, h, np.ones(m), np.zeros(len(ties))]
    eq = np.r_[np.zeros(1 + len(h) + m), np.ones(len(ties))]
    bounds = (
        [(None, None)] + [(0, None)] * len(h) + [(None, None)] * m + [(0, 1 / count)] * len(ties)
    )
    sol = _lp(cost, np.vstack(rows), np.concatenate(rhs), eq, mass, bounds)
    tail = above.astype(float) / count
    tail[ties] = sol.x[-len(ties) :]
    return dict(
        nu=float(sol.x[0]),
        mu=_sparse(ids, sol.x[1 : 1 + len(h)]),
        upper=float(sol.fun),
        tail=_sparse(range(len(L)), tail),
    )


def reference(data):
    """Use the original LP unchanged. A different, small LP constructs a witness only."""
    decision = model.solve(data, {})
    if decision["status"] != "OPTIMAL" or decision["method"] != "cvar_lp":
        raise RuntimeError(f"reference failed: {decision['status']}")
    w = np.array([r["weight"] for r in decision["rows"]])
    return dict(policy="empirical_cvar", weights=w.tolist(), proof=_reference_proof(data, w))


def _tail_vector(loss, w, mass):
    """Any worst-tail selection defines a supporting hyperplane of CVaR."""
    rates = np.sum(loss * w, axis=1)
    size = int(np.ceil(mass))
    # Explicit index tie-break, including equal losses with different cell vectors.
    indices = np.lexsort((np.arange(len(rates)), rates))[::-1][:size]
    minority = size - mass
    total = loss[indices].sum(axis=0)
    if minority > 0:
        total -= minority * loss[indices[-1]]
    return total / mass


def candidate(data, distributions, fixed):
    """Cutting-plane maximization of worst improvement over the feasible comparator."""
    c = data["settings"]
    A, rhs, eq, bounds, ids = _structural(data)
    A = np.c_[A, np.zeros(len(rhs))]
    bounds.append((None, None))
    old = data["old"]
    m = len(old)
    fee = c["fund"] * c["fee"] * 0.005
    cost = np.r_[np.zeros(m), np.full(m, fee), -1]
    linear = [c["fund"] * (data["pre"] - L.mean(axis=0)) for L in distributions]

    def slopes(w):
        return [
            f - c["fund"] * c["penalty"] * _tail_vector(L, w, len(L) * (1 - c["alpha"]))
            for f, L in zip(linear, distributions, strict=True)
        ]

    def values(w, gradients):
        return np.asarray(gradients) @ w - fee * np.abs(w - old).sum()

    w = np.asarray(fixed)
    start = values(w, slopes(w))
    best, best_w = 0.0, w.copy()
    history, cuts, intercepts = [], [], []
    for _ in range(MAX_ROUNDS):
        gradients = slopes(w)
        gain = float((values(w, gradients) - start).min())
        if gain > best:
            best, best_w = gain, w.copy()
        for i, f in enumerate(gradients):
            history.append((i, w.tolist()))
            cuts.append(np.r_[-f, np.zeros(m), 1])
            intercepts.append(-start[i])
        sol = _lp(cost, np.vstack([A, cuts]), np.r_[rhs, intercepts], np.r_[eq, 0], 1, bounds)
        if -sol.fun < best - 1e-6:
            raise ArithmeticError("master upper bound below feasible value")
        if -sol.fun - best <= GAP:
            proof = _dual(sol, ids)
            multipliers = -sol.ineqlin.marginals[len(rhs) :]
            proof["cuts"] = [
                [i, float(weight), anchor]
                for (i, anchor), weight in zip(history, multipliers, strict=True)
                if weight > 0
            ]
            return dict(policy="factor_robust", weights=best_w.tolist(), proof=proof)
        w = sol.x[:m]
    raise RuntimeError("uncertified factor solution: cutting-plane limit reached")
