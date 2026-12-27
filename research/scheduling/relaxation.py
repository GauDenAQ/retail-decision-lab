"""Active-client LP with exact integer pricing after the numerical solve."""

from __future__ import annotations

import warnings

import numpy as np
from scipy.optimize import OptimizeWarning, linprog, minimize

from dispatch.opt_flow import Flow


def _coarse(campaign, indices, limits):
    """Estimate four prices, ignoring the workforce, only to seed the active set."""
    # The soft maximum includes a zero-valued outside option for every client.
    q = campaign.choices
    block = np.array([(q[j].client, q[j].channel, q[j].reserve, q[j].reward)
                      for j in indices], dtype=float)
    clients = block[:, 0].astype(int)
    channels = block[:, 1].astype(int) + 1
    money_unit = max(1.0, float(np.mean(block[:, 2])))
    reward_unit = max(1.0, float(np.median(block[:, 3])))
    spend = block[:, 2] / money_unit
    value = block[:, 3] / reward_unit
    caps = np.array(limits[:4], dtype=float)
    caps[0] /= money_unit
    temperature = 0.006

    def objective(lam):
        profit = value - spend * lam[0] - lam[channels]
        best = np.zeros(campaign.n)
        np.maximum.at(best, clients, profit)
        w = np.exp((profit - best[clients]) / temperature)
        partition = np.bincount(clients, weights=w, minlength=campaign.n) + np.exp(-best / temperature)
        weight = w / partition[clients]
        used = np.bincount(channels, weights=weight, minlength=4)
        used[0] = spend @ weight
        f = (best.sum() + temperature * np.log(partition).sum() + lam @ caps) / campaign.n
        return f, (caps - used) / campaign.n

    result = minimize(objective, np.zeros(4), method="L-BFGS-B", jac=True,
                      bounds=[(0, None)] * 4, options={"maxiter": 22, "gtol": 1e-5})
    lam = result.x * reward_unit
    lam[0] /= money_unit
    if not np.isfinite(lam).all():
        raise ValueError("Nonfinite initial prices")
    return lam, reward_unit * 0.02


def _partition(campaign, indices, lam, window):
    """Fix only remote offers or a skipped client. Keep all possible calls flexible."""
    q = campaign.choices
    best = [0.0] * campaign.n
    second = [float("-inf")] * campaign.n
    winners = {}
    for j in indices:
        item = q[j]
        i = item.client
        net = item.reward - lam[0] * item.reserve - lam[1 + item.channel]
        if net > best[i]:
            second[i], best[i], winners[i] = best[i], net, j
        elif net > second[i]:
            second[i] = net
    return {i: winners.get(i) for i in range(campaign.n)
            if best[i] - second[i] > window and (i not in winners or q[winners[i]].channel)}


def _open(campaign, indices, pinned, dual):
    """Detect all clients for whom unpinning can raise reduced profit."""
    q = campaign.choices
    cheapest = [min((dual[4 + a] for a in pool), default=0.0) for pool in campaign.pools]

    def profit(j):
        if j is None:
            return 0.0
        item = q[j]
        value = item.reward - dual[0] * item.reserve - dual[1 + item.channel]
        if item.direct is not None:
            return value - item.minutes * dual[4 + item.direct]
        if item.pool is not None:
            return value - item.minutes * cheapest[item.pool]
        return value

    incumbents = {i: profit(j) for i, j in pinned.items()}
    violated = {i for i, v in incumbents.items() if v < -1e-7}
    for j in indices:
        i = q[j].client
        if i in pinned and profit(j) > incumbents[i] + 1e-7:
            violated.add(i)
    return violated


def fit_flow(flow, resources):
    k = flow.num_ub
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=OptimizeWarning, message="Unrecognized options.*")
        for presolve in (False, True):
            fit = linprog(flow.c, A_ub=flow.a[:k], b_ub=flow.b[:k],
                          A_eq=flow.a[k:], b_eq=flow.b[k:],
                          method="highs-ipm" if len(flow.indices) >= 3000 else "highs-ds",
                          options={"threads": 1, "parallel": False, "presolve": presolve})
            if getattr(fit, "success", False):
                break
        else:
            return None
    marginal = getattr(getattr(fit, "ineqlin", None), "marginals", None)
    if marginal is None:
        return None
    price = -np.asarray(marginal[:resources], dtype=float)
    plan = flow.unpack(getattr(fit, "x", None))
    if plan is None or price.shape != (resources,) or not np.isfinite(price).all():
        return None
    return np.maximum(price, 0.0).tolist(), plan


def relax(campaign, trace, *, full=False, indices=None, limits=None, warm=None):
    """Solve a restricted LP and release violating clients. Fall back to a full LP."""
    q = campaign.choices
    if indices is None:
        indices = range(len(q))
    if limits is None:
        limits = campaign.limits
    pinned = {}
    trace["lp_columns"] = []
    trace["releases"] = []
    if not full and len(indices) > 850:
        if warm is None:
            lam, window = _coarse(campaign, indices, limits)
            lam = lam.tolist()
        else:
            lam = warm
            window = max(1, sum(q[j].reward for j in indices) / len(indices) * 0.016)
        pinned = _partition(campaign, indices, lam, window)
    for iteration in range(4):
        if iteration == 3:
            pinned.clear()
        residual = limits.copy()
        fixed = [j for j in pinned.values() if j is not None]
        for j in fixed:
            residual[0] -= q[j].reserve
            residual[1 + q[j].channel] -= 1
        active = [j for j in indices if q[j].client not in pinned]
        if min(residual) < 0 or not active:
            pinned.clear()
            continue
        trace["lp_columns"].append(len(active))
        result = fit_flow(Flow(campaign, active, residual), len(residual))
        if result is None:
            if not pinned:
                return None
            pinned.clear()
            continue
        dual, (weights, workers) = result
        violated = _open(campaign, indices, pinned, dual) if pinned else set()
        trace["releases"].append(len(violated))
        if violated:
            for i in violated:
                del pinned[i]
            continue
        weights.update((j, 1.0) for j in fixed)
        return dual, (weights, workers)
    return None
