"""Suggest a witness and prices. The numeric LP/MIP status proves nothing here."""

from warnings import catch_warnings, filterwarnings

import numpy as np
from scipy.optimize import linprog, milp, LinearConstraint
from scipy.sparse import csc_matrix, vstack

from ..certificate import SCALE, split, upper
from ..oracle import need
from ..market import evaluate


def preserve(p, x, changed, score):
    """Prefer keeping an unchanged call with its incumbent worker, when jointly feasible."""
    old = dict(x["rows"])
    tentative = [[j, old.get(j, a)] for j, a in changed]
    try:
        evaluate(p, dict(x, rows=tentative, score=score))
    except ValueError:
        return changed
    return tentative


def suggest(p, x, reduced):
    model = reduced.model
    cap = np.array(model.capacity, dtype=float)
    n, m = len(model.options), len(model.reward)
    one = csc_matrix((np.ones(m), (model.client, np.arange(m))), shape=(n, m))
    use = csc_matrix(np.array(model.requirements, dtype=float).T)
    rewards = np.array(model.reward, dtype=float)
    best = x["score"]
    changed = None

    def node(domain, depth=0):
        columns = np.fromiter((k for menu in domain for k in menu), dtype=int)
        with catch_warnings():
            filterwarnings("ignore", message="Unrecognized options detected.*")
            lp = linprog(
                -rewards[columns],
                A_eq=one[:, columns],
                b_eq=np.ones(n),
                A_ub=use[:, columns],
                b_ub=cap,
                method="highs-ds",
                options={"threads": 1},
            )
        need(lp.success, "No usable price vector")
        prices = [max(0, round(-float(v) * SCALE)) for v in lp.ineqlin.marginals]
        # Purely a work heuristic. Split once when the relaxation is very loose.
        if not depth and upper(model, domain, prices) - best + reduced.constant > 250:
            choices = [
                (abs(w - 0.5), int(k))
                for k, w in zip(columns, lp.x, strict=True)
                if 1e-9 < w < 1 - 1e-9 and model.pair[k] is not None
            ]
            if choices:
                _, k = min(choices)
                a, b = split(model, domain, k)
                return dict(k=k, include=node(a, 1), exclude=node(b, 1))
        return dict(prices=prices)

    with catch_warnings():
        filterwarnings("ignore", message="Unrecognized options detected.*")
        cons = LinearConstraint(
            vstack([one, use], format="csc"),
            np.r_[np.ones(n), np.full(len(cap), -np.inf)],
            np.r_[np.ones(n), cap],
        )
        mip = milp(
            -rewards,
            constraints=cons,
            integrality=np.ones(m),
            options={
                "threads": 1,
                "mip_rel_gap": 0.0,
                "mip_abs_gap": 0.0,
                "time_limit": 8.0,
                "node_limit": 4096,
            },
        )
    if mip.x is not None:
        selected = [k for k, w in enumerate(mip.x) if w > 0.5]
        value = reduced.constant + sum(model.reward[k] for k in selected)
        if value > best:
            pairs = list(reduced.fixed)
            pairs.extend(model.pair[k] for k in selected if model.pair[k] is not None)
            changed = sorted(list(a) for a in pairs)
            evaluate(p, dict(x, rows=changed, score=value))
            changed = preserve(p, x, changed, value)
            best = value
    return dict(rows=changed, score=best, tree=node(model.options))
