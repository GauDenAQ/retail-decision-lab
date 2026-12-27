"""Search for a schedule and integer price proof, without using the tested optimizer.

HiGHS only suggests a feasible candidate, a split or nonnegative prices. The solver's
status and numerical bound are never used to certify optimality.
"""

from warnings import catch_warnings, filterwarnings

import numpy as np
from scipy.optimize import LinearConstraint, linprog, milp
from scipy.sparse import csc_matrix, vstack

from .certificate import (
    MAX_DEPTH,
    MAX_LP,
    SCALE,
    exceeding,
    matrix,
    split,
    stamp,
    tree_bound,
    upper,
    verify,
)
from .oracle import ledger


def build(p):
    model = matrix(p)
    cap = np.array(model.capacity, dtype=float)
    n, m = p["n"], len(model.reward)
    one = csc_matrix((np.ones(m), (model.client, np.arange(m))), shape=(n, m))
    use = csc_matrix(np.array(model.requirements, dtype=float).T)
    gains = np.array(model.reward, dtype=float)
    combined = vstack([use, one], format="csc")
    constraint = LinearConstraint(
        combined, np.r_[np.full(len(cap), -np.inf), np.ones(n)], np.r_[cap, np.ones(n)]
    )
    with catch_warnings():
        filterwarnings("ignore", message="Unrecognized options detected.*")
        mip = milp(
            -gains,
            integrality=np.ones(m),
            constraints=constraint,
            options={
                "mip_rel_gap": 0.0,
                "mip_abs_gap": 0.0,
                "threads": 1,
                "node_limit": 4096,
                "time_limit": 5.0,
            },
        )
    incumbent = []
    best = ledger(p, incumbent)
    visits = 0

    def submit(cols):
        nonlocal incumbent, best
        proposed = sorted(list(model.pair[k]) for k in cols if model.pair[k] is not None)
        value = ledger(p, proposed)
        if value > best:
            best, incumbent = value, proposed

    if mip.x is not None:
        submit(np.flatnonzero(mip.x > 0.5))

    def recurse(domain, depth, prior):
        nonlocal visits
        if exceeding(model, domain):
            return {}
        if visits >= MAX_LP or upper(model, domain, prior) <= best:
            return dict(prices=prior)
        columns = np.fromiter((k for group in domain for k in group), dtype=int)
        visits += 1
        with catch_warnings():
            filterwarnings("ignore", message="Unrecognized options detected.*")
            lp = linprog(
                -gains[columns],
                A_ub=use[:, columns],
                b_ub=cap,
                A_eq=one[:, columns],
                b_eq=np.ones(n),
                method="highs-ds",
                options={"threads": 1},
            )
        if not lp.success:
            return dict(prices=prior)
        prices = [max(0, round(-float(x) * SCALE)) for x in lp.ineqlin.marginals]
        if upper(model, domain, prices) > upper(model, domain, prior):
            prices = prior
        if upper(model, domain, prices) <= best or depth >= MAX_DEPTH:
            return dict(prices=prices)
        candidates = [
            (abs(x - 0.5), int(k))
            for k, x in zip(columns, lp.x, strict=True)
            if 1e-8 < x < 1 - 1e-8 and model.pair[k] is not None
        ]
        if not candidates:
            submit(columns[lp.x > 0.5])
            return dict(prices=prices)
        _, k = min(candidates)
        left, right = split(model, domain, k)
        return dict(
            k=k, include=recurse(left, depth + 1, prices), exclude=recurse(right, depth + 1, prices)
        )

    tree = recurse(model.options, 0, [0] * len(model.capacity))
    record = dict(
        problem=stamp(p), rows=incumbent, score=best, upper=tree_bound(model, tree)[0], tree=tree
    )
    verify(p, record)
    return record
