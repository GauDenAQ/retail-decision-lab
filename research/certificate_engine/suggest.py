"""Optional one-thread numerical hints. Nothing in here is a proof."""

from __future__ import annotations

import warnings

from .limits import PRICES, SCALE, Stop


def _lp(cost, price_matrix, caps, equalities, rhs, meter):
    from scipy.optimize import linprog
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options.*")
        result = linprog(cost, A_ub=price_matrix, b_ub=caps, A_eq=equalities, b_eq=rhs,
                         method="highs-ds", options={"threads": 1, "parallel": False,
                                                    "time_limit": min(5.0, meter.remaining())})
    return result if result.success else None


def warm(p, meter):
    """Compact dispatch relaxation for a raw or weakly priced submission."""
    from dispatch.opt_model import Campaign, prices
    from dispatch.opt_flow import Flow
    from dispatch.optimizer import _repair
    campaign = Campaign(p)
    if not campaign.choices:
        return None
    flow = Flow(campaign, list(range(len(campaign.choices))))
    k = flow.num_ub
    result = _lp(flow.c, flow.a[:k], flow.b[:k], flow.a[k:], flow.b[k:], meter)
    if result is None:
        return None
    hint = prices(campaign, -result.ineqlin.marginals[:len(campaign.limits)])
    rows = _repair(campaign, flow.unpack(result.x), hint)
    return hint.proof, rows


class Suggestions:
    def __init__(self, m):
        if len(m.options) > 40_000:
            raise Stop("lp_size")
        import numpy as np
        from scipy.sparse import csc_matrix
        n, count = len(m.groups), len(m.options)
        self.model = m
        self.one = csc_matrix((np.ones(count), (m.owner, np.arange(count))), shape=(n, count))
        rows, cols, vals = [], [], []
        for k, opt in enumerate(m.options):
            for resource, demand in opt.use:
                rows.append(resource)
                cols.append(k)
                vals.append(demand)
        self.use = csc_matrix((vals, (rows, cols)), shape=(len(m.caps), count), dtype=float)
        self.rhs = np.ones(n)
        self.caps = np.array(m.caps, dtype=float)
        self.cost = np.array([-a.value for a in m.options], dtype=float)

    def mip(self, meter):
        import numpy as np
        from scipy.optimize import LinearConstraint, milp
        from scipy.sparse import vstack
        if len(self.cost) > 12_000:
            raise Stop("mip_size")
        if not meter.limits.mip_nodes:
            raise Stop("mip_nodes")
        rows = vstack([self.one, self.use], format="csc")
        constraint = LinearConstraint(rows,
                                      np.r_[self.rhs, np.full(len(self.caps), -np.inf)],
                                      np.r_[self.rhs, self.caps])
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Unrecognized options.*")
            result = milp(self.cost, constraints=constraint, integrality=1, options={
                "threads": 1, "parallel": False, "random_seed": 0,
                "node_limit": meter.limits.mip_nodes, "time_limit": min(8.0, meter.remaining()),
                "mip_abs_gap": 0.0, "mip_rel_gap": 0.0, "mip_feasibility_tolerance": 1e-9,
            })
        witness = [] if result.x is None else np.flatnonzero(result.x > 0.5).tolist()
        return witness, int(result.status), int(getattr(result, "mip_node_count", None) or 0)

    def lp(self, domains, meter):
        import numpy as np
        idx = np.fromiter((k for g in domains for k in g), dtype=int)
        result = _lp(self.cost[idx], self.use[:, idx], self.caps, self.one[:, idx], self.rhs, meter)
        if result is None:
            return None
        prices = [max(0, min(PRICES, round(-SCALE * float(v)))) for v in result.ineqlin.marginals]
        fractions = [(abs(v - 0.5), self.model.options[k].pair is None, int(k))
                     for k, v in zip(idx, result.x, strict=True)
                     if 1e-9 < v < 1 - 1e-9 and len(domains[self.model.owner[k]]) > 1]
        split = min(fractions)[-1] if fractions else None
        selected = idx[result.x > 0.5].tolist() if split is None else []
        return prices, split, selected
