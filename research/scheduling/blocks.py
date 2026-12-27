"""Two special integer subproblems: identical digital menus and staff selection."""

from __future__ import annotations

from dispatch import opt_flow, optimizer
from dispatch.opt_model import D, MAX_PRICE, Prices, prices

from .relaxation import fit_flow, relax


def group_menus(campaign):
    """Partition interchangeable customers by their complete positive remote menus."""
    if len(campaign.choices) < 96 or any(not q.channel for q in campaign.choices):
        return None
    clients = {}
    for j, q in enumerate(campaign.choices):
        clients.setdefault(q.client, []).append((q.channel, q.reserve, q.reward, j))
    blocks = {}
    for items in clients.values():
        items.sort()
        signature = tuple(t[:3] for t in items)
        blocks.setdefault(signature, []).append([t[3] for t in items])
    if len(blocks) * 2 > len(clients):
        return None
    return list(blocks.values())


def aggregate(campaign, blocks, trace):
    """One variable per menu option, count bounded by the number sharing that menu."""
    indices = [j for block in blocks for j in block[0]]
    flow = opt_flow.Flow(campaign, indices)
    m = len(campaign.limits)
    flow.b[m:] = [len(block) for block in blocks]
    fit = fit_flow(flow, m)
    if fit is None:
        return None
    costs = prices(campaign, fit[0])
    plan, state = opt_flow.integral(flow, 32)
    trace.update(group_mip=state, blocks=len(blocks), lp_columns=[len(indices)])
    if plan is None:
        return None
    order = []
    for block in blocks:
        first = 0
        for k, j in enumerate(block[0]):
            requested = min(len(block) - first, max(0, round(plan[0][j])))
            order.extend(block[i][k] for i in range(first, first + requested))
            first += requested
    return optimizer._pack(campaign, order, costs), costs, state


def _assign(campaign, plan, costs, threshold):
    weights, y = plan
    keep = {j: v for j, v in weights.items()
            if v >= threshold and not campaign.choices[j].channel}
    return optimizer._stabilize(campaign, optimizer._repair(campaign, (keep, y), costs))


def call_anchor(campaign, costs, plan, trace):
    """Use LP calls when integral. Otherwise solve only for the residual call value."""
    positive = {j: w for j, w in plan[0].items()
                if not campaign.choices[j].channel and w > 1e-7}
    anchor = _assign(campaign, plan, costs, .5)
    if len(positive) == len(anchor) and all(abs(w - 1) <= 1e-7 for w in positive.values()):
        trace["staff"] = "integral"
        return anchor, False

    remote = [0] * campaign.n
    for j, q in enumerate(campaign.choices):
        if q.channel:
            remote[q.client] = max(remote[q.client], costs.margins[j])
    indices, objective = [], []
    for j, q in enumerate(campaign.choices):
        if q.channel:
            continue
        lift = q.reward * D - costs.units[0] * q.reserve - remote[q.client]
        if lift > 0:
            indices.append(j)
            objective.append(-lift / D)
    if not indices:
        trace["staff"] = "none"
        return [], True
    if len(indices) > 1200:
        trace["staff"] = "large"
        return anchor, True
    flow = opt_flow.Flow(campaign, indices)
    flow.c[:len(indices)] = objective
    mixed, state = opt_flow.integral(flow, 12)
    trace.update(staff=state, staff_columns=len(indices))
    if mixed is not None:
        anchor = _assign(campaign, mixed, costs, .5)
    return anchor, True


def remote_prices(campaign, costs, calls, trace):
    """Reprice digital options only, treating selected calls as irrevocable here."""
    residual, served = optimizer._residual(campaign, calls)
    indices = [j for j, q in enumerate(campaign.choices)
               if q.channel and q.client not in served and q.reserve <= residual[0]]
    if not indices:
        return costs
    stats = {}
    fit = relax(campaign, stats, indices=indices, limits=residual,
                warm=[p / D for p in costs.units[:4]])
    trace["digital_lp"] = stats
    if fit is None:
        return costs
    return Prices(campaign, [min(MAX_PRICE, max(0, round(D * p))) for p in fit[0]])
