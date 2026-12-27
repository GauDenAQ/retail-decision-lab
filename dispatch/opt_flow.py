"""Sparse LP and bounded integer search. No solver status serves as a certificate."""

from __future__ import annotations

import warnings

import numpy as np
from scipy.optimize import LinearConstraint, OptimizeWarning, linprog, milp
from scipy.sparse import coo_matrix

from .opt_model import minutes


class Flow:
    def __init__(self, campaign, indices, remaining=None, costs=None, threshold=None):
        self.indices = indices
        limits = campaign.limits if remaining is None else remaining
        clients, groups = {}, {}
        rows, cols, vals, reward = [], [], [], []

        def add(row, col, value):
            if value:
                rows.append(row)
                cols.append(col)
                vals.append(value)

        for col, j in enumerate(indices):
            q = campaign.choices[j]
            reward.append(-q.reward)
            add(0, col, q.reserve)
            add(1 + q.channel, col, 1)
            if q.direct is not None:
                add(4 + q.direct, col, q.minutes)
            if q.pool is not None:
                groups.setdefault(q.pool, len(groups))
            client_row = len(limits) + clients.setdefault(q.client, len(clients))
            add(client_row, col, 1)
        self.num_ub = len(limits) + len(clients)
        self.required = []
        if costs is not None:
            self.required = [len(limits) + row for i, row in clients.items()
                             if costs.maxima[i] > threshold]
        for col, j in enumerate(indices):
            group = campaign.choices[j].pool
            if group is not None:
                add(self.num_ub + groups[group], col, 1)
        self.arcs = []
        for group, row in groups.items():
            for a in campaign.pools[group]:
                if limits[4 + a] < minutes(group):
                    continue
                if costs is not None and costs.staff_loss(group, a) > threshold:
                    continue
                self.arcs.append((group, a))
                col = len(reward)
                reward.append(0)
                add(self.num_ub + row, col, -1)
                add(4 + a, col, minutes(group))
        self.c = np.asarray(reward, dtype=float)
        self.b = np.array([*limits, *([1] * len(clients)), *([0] * len(groups))], dtype=float)
        self.a = coo_matrix((vals, (rows, cols)), shape=(len(self.b), len(self.c)), dtype=float).tocsc()

    def unpack(self, x):
        if x is None:
            return None
        x = np.asarray(x, dtype=float)
        if x.shape != self.c.shape or not np.isfinite(x).all():
            return None
        n = len(self.indices)
        assigned = {arc: float(v) for arc, v in zip(self.arcs, x[n:]) if v > 1e-7}
        return dict(zip(self.indices, x[:n].tolist())), assigned


def relaxation(campaign):
    flow = Flow(campaign, list(range(len(campaign.choices))))
    k = flow.num_ub
    # SciPy passes these options to HiGHS. Keep its process-wide scheduler single-threaded.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=OptimizeWarning, message="Unrecognized options.*")
        result = linprog(flow.c, A_ub=flow.a[:k], b_ub=flow.b[:k],
                         A_eq=flow.a[k:], b_eq=flow.b[k:],
                         method="highs-ds", options={"threads": 1, "parallel": False})
    if not getattr(result, "success", False):
        return None
    marginal = getattr(getattr(result, "ineqlin", None), "marginals", None)
    if marginal is None:
        return None
    dual = -np.asarray(marginal[:len(campaign.limits)], dtype=float)
    if dual.shape != (len(campaign.limits),) or not np.isfinite(dual).all():
        return None
    return dual, flow.unpack(getattr(result, "x", None))


def integral(flow, node_limit):
    lower = np.full(len(flow.b), -np.inf)
    lower[flow.num_ub:] = 0
    lower[flow.required] = 1
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning, message="Unrecognized options.*")
        result = milp(flow.c, integrality=1, constraints=LinearConstraint(flow.a, lower, flow.b),
                      options={"node_limit": node_limit, "mip_rel_gap": 0.0, "mip_abs_gap": 0.0,
                               "mip_feasibility_tolerance": 1e-9, "threads": 1, "parallel": False,
                               "random_seed": 0})
    # "done" is termination of the submitted subproblem, never a claim of
    # optimality for the original campaign. A limit can still supply an incumbent.
    status = getattr(result, "status", None)
    state = {0: "done", 1: "limit", 2: "infeas"}.get(status, "fail")
    # SciPy 1.15.3 maps HiGHS termination 16 to status 4, including a node cap.
    if status == 4 and ((getattr(result, "mip_node_count", 0) or 0) >= node_limit
                        or "HiGHS Status 16: Solution limit reached" in str(getattr(result, "message", ""))):
        state = "limit"
    plan = flow.unpack(getattr(result, "x", None))
    if state == "done" and plan is None:
        state = "fail"
    return plan, state
