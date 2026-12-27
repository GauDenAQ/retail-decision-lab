"""Single-campaign rescheduling for validated records. See CONTRACT.md and ALGORITHM.md."""

from __future__ import annotations

from collections import Counter, defaultdict

from . import opt_flow
from .opt_model import Campaign, D, prices


def _residual(campaign, fixed):
    rem = campaign.limits.copy()
    used = set()
    for j, a in fixed:
        o = campaign.data["offers"][j]
        used.add(o["client"])
        rem[0] -= o["reserve"]
        rem[1 + o["channel"]] -= 1
        if a is not None:
            rem[4 + a] -= o["minutes"]
    return rem, used


def _stabilize(campaign, rows):
    """Match retained appointments to their former worker within each fixed flow."""
    if not campaign.prior:
        return rows
    offers = campaign.data["offers"]
    by_group = defaultdict(list)
    for j, a in rows:
        if a is not None:
            o = offers[j]
            by_group[o["region"], o["product"]].append((j, a))
    worker = {}
    for appointments in by_group.values():
        slots = Counter(a for j, a in appointments)
        # Preserve existing exact matches. Then take as many more as possible.
        for exact in (True, False):
            for j, a in appointments:
                old = campaign.prior.get(offers[j]["client"])
                if old and old[0] == j and (a == old[1]) == exact and slots[old[1]]:
                    worker[j] = old[1]
                    slots[old[1]] -= 1
        for j, a in appointments:
            if j not in worker and slots[a]:
                worker[j] = a
                slots[a] -= 1
        remaining = iter(sorted(slots.elements()))
        for j, _ in appointments:
            if j not in worker:
                worker[j] = next(remaining)
    return [[j, worker.get(j, a)] for j, a in rows]


def _pack(campaign, order, costs, allocations=None, fixed=()):
    """Rebuild from integers even after fractional or interrupted solver output."""
    rem, used = _residual(campaign, fixed)
    rows, targets = list(fixed), dict(allocations or {})
    staff = campaign.data["staff"]
    for j in order:
        q = campaign.choices[j]
        if q.client in used or rem[0] < q.reserve or not rem[1 + q.channel]:
            continue
        a = q.direct
        if a is not None and rem[4 + a] < q.minutes:
            continue
        if q.pool is not None:
            old = campaign.prior.get(q.client)

            def priority(worker):
                quota = targets.get((q.pool, worker), 0)
                return (quota < 1 - 1e-7, old != (q.offer, worker), -quota,
                        costs.units[4 + worker], len(staff[worker]["skills"]), rem[4 + worker], worker)

            a = min((a for a in campaign.pools[q.pool] if rem[4 + a] >= q.minutes),
                    key=priority, default=None)
            if a is None:
                continue
            targets[q.pool, a] = max(0, targets.get((q.pool, a), 0) - 1)
        rem[0] -= q.reserve
        rem[1 + q.channel] -= 1
        if a is not None:
            rem[4 + a] -= q.minutes
        used.add(q.client)
        rows.append([q.offer, a])
    return sorted(rows)


def _repair(campaign, solution, costs, fixed=()):
    offer_weights, assigned = solution
    # Reserve direct calls first when the weights tie. If the plan is an integer
    # feasible point, each pooled call can then use one of the remaining quotas.
    def priority(j):
        q = campaign.choices[j]
        weight = offer_weights[j]
        return (-round(weight, 6), q.pool is not None, -costs.margins[j], -q.reward, j)

    return _pack(campaign, sorted(offer_weights, key=priority), costs, assigned, fixed)


def _pack_expensive_first(campaign, solution, costs):
    # A nearly integral high-value selection can exceed the residual budget
    # by one dong. Give it priority over the cheapest full-weight columns.
    weights, assigned = solution

    def priority(j):
        q = campaign.choices[j]
        return (weights[j] < .5, q.pool is not None, -q.reward, j)

    return _pack(campaign, sorted(weights, key=priority), costs, assigned)


def _screen(campaign, costs, score):
    """Safe loss filter for strict improvement. It is not a heuristic score cutoff."""
    slack = costs.bound - D * (score + 1)
    active = {}
    for j, q in enumerate(campaign.choices):
        loss = costs.maxima[q.client] - costs.margins[j]
        if loss <= slack:
            active.setdefault(q.client, []).append(j)
    return slack, active


def _band(campaign, costs, active, slack, width):
    """Try to open at most 'width' ambiguous clients before ties and pooled work."""
    gaps = []
    for i, options in active.items():
        best = costs.maxima[i]
        losses = [best - costs.margins[j] for j in options]
        losses.append(best)  # omit this client
        gaps.append(sorted(losses)[1])
    if len(gaps) <= width:
        return slack
    return min(slack, sorted(gaps)[width - 1])


def _mandatory(campaign, costs, active, slack):
    fixed, free = [], {}
    for i, options in active.items():
        keep = [j for j in options if costs.maxima[i] - costs.margins[j] <= slack]
        if not keep:
            continue
        q = campaign.choices[keep[0]]
        if len(keep) == 1 and costs.maxima[i] > slack and q.pool is None:
            fixed.append([q.offer, q.direct])
        else:
            free[i] = keep
    return fixed, free


def _subproblem(campaign, costs, active, rows, limit):
    """If needed, optimize an explicit neighbourhood with all other choices fixed."""
    if len(active) <= limit:
        return [j for opts in active.values() for j in opts], []
    selected = {campaign.data["offers"][j]["client"]: (j, a) for j, a in rows}

    def priority(i):
        # Low opportunity cost of a change indicates a promising free client.
        current = selected.get(i)
        best = costs.maxima[i]
        loss = best if current is not None else None
        for j in active[i]:
            q = campaign.choices[j]
            if current is not None and q.offer == current[0] and q.direct == current[1]:
                continue
            gap = best - costs.margins[j]
            if loss is None or loss > gap:
                loss = gap
        return (0 if current and current[1] is not None else 1,
                best if loss is None else loss, i)

    free = set(sorted(active, key=priority)[:limit])
    fixed = [[j, a] for i, (j, a) in selected.items() if i in active and i not in free]
    return [j for i, options in active.items() if i in free for j in options], fixed


def _run(problem, node_limit=32, max_clients=480, stats=None, width=48):
    campaign = Campaign(problem)
    best, score, strategy = [], campaign.base, "empty"
    costs = prices(campaign)
    lp_state, mip_states = "skip", []
    best_tie = (0, 0)

    def retain(rows, name):
        nonlocal best, score, strategy, best_tie
        rows = _stabilize(campaign, rows)
        value = campaign.score(rows)
        if value >= score:
            offers = problem["offers"]
            tie = (sum(campaign.prior.get(offers[j]["client"]) == (j, a) for j, a in rows),
                   -sum(offers[j]["reserve"] for j, _ in rows))
            if value > score or tie > best_tie:
                best, score, strategy, best_tie = rows, value, name, tie

    if stats is not None:
        stats.update(choices=len(campaign.choices), base=score, unpriced=costs.ceiling)
    if campaign.choices:
        options = range(len(campaign.choices))
        order = sorted(options, key=lambda j: -campaign.choices[j].reward)
        retain(_pack(campaign, order, costs), "greedy")
        if campaign.prior and score < costs.ceiling:
            old = {j for j, _ in campaign.prior.values()}
            preferred = sorted(order, key=lambda j: campaign.choices[j].offer not in old)
            retain(_pack(campaign, preferred, costs), "greedy_prior")
        if stats is not None:
            stats["greedy"] = score
        if score < costs.ceiling:
            try:
                relaxed = opt_flow.relaxation(campaign)
            except (RuntimeError, ValueError, ArithmeticError, MemoryError):
                relaxed = None
            lp_state = "fail" if relaxed is None else "ok"
            if relaxed is not None:
                dual, plan = relaxed
                costs = prices(campaign, dual)
                if plan is not None:
                    retain(_repair(campaign, plan, costs), "lp_repair")
                    retain(_pack_expensive_first(campaign, plan, costs), "lp_value_repair")
            if stats is not None:
                stats.update(lp_score=score, bound=costs.ceiling, lp_ok=relaxed is not None)
            for stage in range(2):
                if score == costs.ceiling or node_limit <= 0:
                    break
                exact, active = _screen(campaign, costs, score)
                slack = exact
                if not stage and width and relaxed is not None:
                    slack = _band(campaign, costs, active, exact, width)
                forced, free = _mandatory(campaign, costs, active, slack)
                indices, keep = _subproblem(campaign, costs, free, best, max_clients)
                fixed = forced + keep
                if stats is not None:
                    stats.update(active_clients=len(active), free_clients=min(len(free), max_clients),
                                 active=sum(map(len, active.values())), searched=len(indices))
                    stats.setdefault("passes", []).append((slack, len(forced), len(free), len(indices)))
                remaining, _ = _residual(campaign, fixed)
                if min(remaining) < 0:
                    mip_states.append("infeas")
                    if slack == exact:
                        break
                    continue
                retain(sorted(fixed), "price_fixed")
                if indices:
                    try:
                        flow = opt_flow.Flow(campaign, indices, remaining, costs, slack)
                        plan, termination = opt_flow.integral(flow, node_limit)
                    except (RuntimeError, ValueError, ArithmeticError, MemoryError):
                        plan, termination = None, "fail"
                    mip_states.append(termination)
                    if plan is not None:
                        name = "lp_core_mip" if len(free) > max_clients else "lp_filtered_mip"
                        if slack < exact:
                            name = "lp_band_mip"
                        retain(_repair(campaign, plan, costs, fixed), name if relaxed else "greedy_mip")
                    if stats is not None:
                        stats["mip_incumbent"] = plan is not None
                else:
                    mip_states.append("fixed")
                if costs.bound - D * (score + 1) <= slack:
                    break
    if score > costs.ceiling:
        raise ArithmeticError("Schedule exceeds the recomputed price certificate")
    mip_state = "_".join(mip_states) or ("off" if node_limit <= 0 else "skip")
    label = f"{strategy}__lp_{lp_state}_mip_{mip_state}"
    return dict(rows=best, score=score, ceiling=costs.ceiling,
                status="BOUND_MET" if score == costs.ceiling else "FEASIBLE",
                strategy=label, proof=costs.proof)


def solve(problem):
    """Accept only a previously validated campaign. Never mutate its data."""
    return _run(problem)
