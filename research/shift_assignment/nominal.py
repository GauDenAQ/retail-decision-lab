"""Nominal assignment with deadline prefixes and a checkable integer upper bound."""

from __future__ import annotations

from math import isfinite
from time import perf_counter
import warnings

from .plan import Board, ordered, require
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp, linprog
from scipy.sparse import csc_matrix


SCALE = 1000
NODE_CAP = 160


def _matrix(b: Board):
    # Rows for individual job limits, then staff capacities, then proper due prefixes.
    caps = [1] * b.n + list(b.cap)
    knots = []
    for j, s in enumerate(b.staff):
        cuts = sorted({b.jobs[i]["due"] for i in b.ids if (i, j) in b.gain
                       and b.ready[j] < b.jobs[i]["due"] < b.ready[j] + b.cap[j]})
        knots.append({t: len(caps) + k for k, t in enumerate(cuts)})
        caps.extend(t - b.ready[j] for t in cuts)
    rows, columns, values, edges, gains = [], [], [], [], []
    for (i, j), on_time_value in b.gain.items():
        d, duration = b.jobs[i]["due"], b.period[i]
        # A late copy may always be chosen. When all feasible starts finish by d
        # the on-time copy alone suffices. An impossible on-time copy is excluded.
        early_possible = b.ready[j] + duration <= d
        can_be_late = b.ready[j] + b.cap[j] > d
        for urgent in (True, False):
            if (urgent and not early_possible) or (not urgent and not can_be_late):
                continue
            value = on_time_value if urgent else on_time_value - b.loss[i]
            if value <= 0:
                continue
            col = len(edges)
            edges.append((i, j, urgent))
            gains.append(value)
            rows.extend([i, b.n + j])
            columns.extend([col, col])
            values.extend([1, duration])
            if urgent:
                for due, row in knots[j].items():
                    if due >= d:
                        rows.append(row)
                        columns.append(col)
                        values.append(duration)
    A = csc_matrix((values, (rows, columns)), shape=(len(caps), len(edges)), dtype=float)
    return edges, -np.asarray(gains, dtype=float), A, np.asarray(caps, dtype=float)


def _person(b, j, prices):
    """DP over early minutes and total minutes for a single relaxed specialist."""
    states = {(0, 0): 0}
    for i in sorted(b.ids, key=lambda k: (b.jobs[k]["due"], k)):
        if (i, j) not in b.gain:
            continue
        gain = b.gain[i, j] * SCALE - prices[i]
        if gain <= 0:
            continue
        period = b.period[i]
        late = gain - b.loss[i] * SCALE
        due = b.jobs[i]["due"] - b.ready[j]
        nxt = states.copy()
        for (early, used), val in states.items():
            if used + period > b.cap[j]:
                continue
            if early + period <= due:
                key = early + period, used + period
                nxt[key] = max(nxt.get(key, 0), val + gain)
            if late > 0:
                key = early, used + period
                nxt[key] = max(nxt.get(key, 0), val + late)
        states = nxt
    return max(states.values())


def certificate(b, prices):
    """Decouple the technicians after charging every job a nonnegative price."""
    best = [0] * b.n
    for (i, j), value in b.gain.items():
        max_gain = value - b.loss[i] * (b.ready[j] + b.period[i] > b.jobs[i]["due"])
        best[i] = max(best[i], max_gain)
    prices = [min(best[i] * SCALE, max(0, int(p))) for i, p in enumerate(prices)]
    values = [_person(b, j, prices) for j in range(b.m)]
    bound = b.base + min(sum(best), (sum(prices) + sum(values)) // SCALE)
    return dict(scale=SCALE, prices=prices, staff=values, independent=b.base + sum(best),
                empty=b.base, ceiling=bound)


def solve(b: Board, incumbents, seconds=1.0):
    """Limited nominal MIP. Never use HiGHS' floating point status as a proof."""
    edges, c, A, rhs = _matrix(b)
    start = perf_counter()
    prices = [0] * b.n
    logs = dict(edges=len(edges), lp="empty", mip="empty", nodes=0)
    plans = [*incumbents, ("empty", ordered([() for _ in b.staff]))]
    if edges:
        logs.update(lp="limit", mip="limit")
    if edges and seconds > 0:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
            try:
                lp = linprog(c, A_ub=A, b_ub=rhs, method="highs",
                             options={"time_limit": float(seconds) / 4, "threads": 1})
                logs["lp"] = "finished" if lp.status == 0 else "limit" if lp.status == 1 else "error"
                if lp.status == 0:
                    prices = [max(0, round(-float(x) * SCALE)) for x in lp.ineqlin.marginals[:b.n]]
            except (ValueError, RuntimeError, OverflowError):
                logs["lp"] = "error"
            # No interaction across territories. Solve four smaller binary models.
            tmp = [[] for _ in b.staff]
            outcomes = []
            regions = sorted({s["region"] for s in b.staff})
            for index, region in enumerate(regions):
                cols = [k for k, (_, j, _) in enumerate(edges) if b.staff[j]["region"] == region]
                if not cols:
                    continue
                remaining = (float(seconds) - (perf_counter() - start)) / (len(regions) - index)
                if remaining <= 0:
                    outcomes.append("limit")
                    continue
                try:
                    mip = milp(c[cols], integrality=1, bounds=Bounds(0, 1),
                               constraints=LinearConstraint(A[:, cols], -np.inf, rhs),
                               options={"threads": 1, "mip_rel_gap": 0.0, "presolve": True,
                                        "time_limit": remaining, "node_limit": NODE_CAP})
                    logs["nodes"] += int(getattr(mip, "mip_node_count", 0) or 0)
                    if mip.status in (0, 1) and mip.x is not None:
                        require(len(mip.x) == len(cols) and
                                all(isfinite(v) and min(abs(v), abs(v - 1)) <= 1e-6 for v in mip.x),
                                "Not a binary incumbent")
                        for k, x in zip(cols, mip.x):
                            if x > .5:
                                i, j, priority = edges[k]
                                tmp[j].append((not priority, b.jobs[i]["due"], i))
                    outcomes.append("finished" if mip.status == 0 and mip.x is not None
                                    else "limit" if mip.status == 1 else "error")
                except (RuntimeError, ValueError, OverflowError):
                    outcomes.append("error")
            logs["mip"] = ("error" if "error" in outcomes else
                           "limit" if "limit" in outcomes else "finished")
            if any(tmp):
                r = ordered([[i for _, _, i in sorted(a)] for a in tmp])
                try:
                    b.check(r)
                except ValueError:
                    logs["mip"] = "error"
                else:
                    plans.append(("mip", r))
    # If a region is separable, keep its strongest available nominal solution.
    routes, origins = [()] * b.m, []
    for region in sorted({s["region"] for s in b.staff}):
        group = [j for j, s in enumerate(b.staff) if s["region"] == region]
        name, winner = max(plans, key=lambda pair: sum(b.nominal_gain(j, pair[1][j]) for j in group))
        origins.append(name)
        for j in group:
            routes[j] = winner[j]
    result = ordered(routes)
    b.check(result)
    proof = certificate(b, prices)
    require(b.nominal(result) <= proof["ceiling"], "Mismatch of nominal bound")
    return result, proof, dict(logs, region_sources=origins)
