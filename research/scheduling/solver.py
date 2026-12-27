"""Research-only price-guided scheduling under dispatch/CONTRACT.md."""

from __future__ import annotations

from copy import copy
from statistics import median

from dispatch import opt_flow, optimizer
from dispatch.opt_model import Campaign, D, Prices, prices

from . import blocks, digital, patterns, relaxation


def _open_calls(campaign, costs, rows):
    """Can a change in the set of calls or a cheaper worker beat this score?"""
    threshold = costs.bound - D * (campaign.score(rows) + 1)
    if threshold < 0:
        return False
    offers = campaign.data["offers"]
    picked = {offers[j]["client"]: (j, a) for j, a in rows if a is not None}
    for i, (j, a) in picked.items():
        old = campaign.prior.get(i)
        if costs.maxima[i] <= threshold:
            return True
        if old and old[0] == j and old[1] != a and campaign.data["penalties"][2]:
            return True
    for k, q in enumerate(campaign.choices):
        if costs.maxima[q.client] - costs.margins[k] > threshold:
            continue
        if q.client in picked:
            if picked[q.client][0] != q.offer:
                return True
        elif not q.channel:
            return True
    return False


def _window(campaign, costs, active, slack, width):
    """Measure changes in the offer, not alternate encodings of the same call."""
    changes = []
    for i, columns in active.items():
        best = costs.maxima[i]
        options = {-1: best}
        for j in columns:
            offer = campaign.choices[j].offer
            loss = best - costs.margins[j]
            options[offer] = min(options.get(offer, loss), loss)
        changes.append(sorted(options.values())[1])
    if len(changes) <= width:
        return slack
    return min(slack, sorted(changes)[width - 1])


def _polish(campaign, costs, rows, width, nodes, stats):
    score = campaign.score(rows)
    exact, active = optimizer._screen(campaign, costs, score)
    slack = _window(campaign, costs, active, exact, width)
    forced, free = optimizer._mandatory(campaign, costs, active, slack)
    indices, keep = optimizer._subproblem(campaign, costs, free, rows, 600)
    fixed = forced + keep
    rem, _ = optimizer._residual(campaign, fixed)
    state, updated = "infeas", None
    if min(rem) >= 0:
        if indices:
            flow = opt_flow.Flow(campaign, indices, rem, costs, slack)
            plan, state = opt_flow.integral(flow, nodes)
            if plan is not None:
                updated = optimizer._repair(campaign, plan, costs, fixed)
        else:
            state, updated = "fixed", sorted(fixed)
    stats.setdefault("polish", []).append((len(indices), state, slack < exact))
    return updated, slack, state


def _result(campaign, rows, costs, name):
    score = campaign.score(rows)
    if score > costs.ceiling:
        raise ArithmeticError("Price certificate below feasible score")
    return dict(rows=rows, score=score, ceiling=costs.ceiling,
                status="BOUND_MET" if score == costs.ceiling else "FEASIBLE",
                strategy=name, proof=costs.proof)


def _large_fraction(campaign, plan):
    choices = campaign.choices
    mixed = [(choices[j].reserve, j, v) for j, v in plan[0].items()
             if choices[j].channel and 1e-7 < v < 1 - 1e-7]
    if not mixed:
        return None
    reserve, selected, fraction = max(mixed)
    if reserve > 6 * max(1, median(q.reserve for q in choices)):
        return selected, fraction


def _restrict(campaign, column, required):
    """Either remove one remote column, or pay for it and remove its client."""
    child = copy(campaign)
    option = campaign.choices[column]
    child.limits = campaign.limits.copy()
    if required:
        child.limits[0] -= option.reserve
        child.limits[option.channel + 1] -= 1
    child.choices = [q for j, q in enumerate(campaign.choices)
                     if j != column and (not required or q.client != option.client)
                     and q.reserve <= child.limits[0] and child.limits[1 + q.channel]]
    return child


def _candidate(c, trace, *, full=False, hub=True, weight_limit=4096, polish=True,
               branch=3, cutoff=None):
    trace["columns"] = len(c.choices)
    if not c.choices:
        return _result(c, [], prices(c), "empty")
    if hub:
        menus = blocks.group_menus(c)
        if menus:
            compressed = blocks.aggregate(c, menus, trace)
            if compressed is not None:
                grouped, cost, state = compressed
                return _result(c, grouped, cost, "menu_mip_" + state)
    result = relaxation.relax(c, trace, full=full)
    if result is None:
        raise RuntimeError("LP unavailable")
    dual, plan = result
    costs = prices(c, dual)
    trace["ceiling"] = costs.ceiling
    if cutoff is not None and costs.ceiling <= cutoff:
        return _result(c, [], costs, "cut")
    rows, score, name = [], c.base, "empty"

    def retain(candidate, source):
        nonlocal rows, score, name
        if candidate is not None:
            ordered = optimizer._stabilize(c, candidate)
            value = c.score(ordered)
            if value > score:
                rows, score, name = ordered, value, source

    positive = {j: x for j, x in plan[0].items() if x > 1e-7}
    retain(optimizer._repair(c, (positive, plan[1]), costs), "lp")
    trace["lp_score"] = score
    if score >= costs.ceiling:
        return _result(c, rows, costs, name)
    pivot = _large_fraction(c, plan) if branch else None
    if pivot is not None:
        j, fraction = pivot
        q = c.choices[j]
        trace["branches"] = []
        trace["split"] = q.offer
        for required in (fraction >= .5, fraction < .5):
            branch_stats = {"required": required}
            child = _restrict(c, j, required)
            part = _candidate(child, branch_stats, full=full, hub=hub,
                              weight_limit=weight_limit, polish=polish, branch=branch - 1,
                              cutoff=max(score, cutoff if cutoff is not None else score)
                              - (q.reward if required else 0))
            augmented = part["rows"] + ([[q.offer, None]] if required else [])
            suffix = part["strategy"]
            retain(sorted(augmented), suffix if suffix.startswith("tree_") else "tree_" + suffix)
            branch_stats["offset"] = q.reward if required else 0
            if "split" not in branch_stats:
                branch_stats["leaf"] = dict(proof=part["proof"], upper=part["ceiling"])
            trace["branches"].append(branch_stats)
        return _result(c, rows, costs, name)
    calls, changed = blocks.call_anchor(c, costs, plan, trace)
    trace["calls"] = len(calls)
    if weight_limit:
        local = blocks.remote_prices(c, costs, calls, trace) if changed else costs
        retain(digital.complete(c, local, calls, score, trace, budget=weight_limit), "split")
    trace["split_score"] = score
    trace["open_calls"] = _open_calls(c, costs, rows)
    unresolved = (trace["open_calls"] or not trace.get("exhausted") or
                  [r for r in rows if r[1] is not None] != calls)
    if polish and weight_limit and trace["open_calls"]:
        proposed, checked = patterns.inspect(c, costs, rows, calls, trace.get("exhausted"), trace)
        retain(proposed, "patterns")
        unresolved = not checked
    if polish and unresolved:
        for count, nodes in ((42, 16), (150, 32)):
            if score == costs.ceiling:
                break
            proposed, slack, state = _polish(c, costs, rows, count, nodes, trace)
            retain(proposed, "joint")
            if costs.bound - D * (score + 1) <= slack:
                break
    staff = trace.get("staff", "skip")
    finish = "_".join(p[1] for p in trace.get("polish", [])) or "skip"
    return _result(c, rows, costs, name + "__staff_" + staff + "_mip_" + finish)


def run(problem, *, stats=None, **options):
    """Keep diagnostic counters outside the versioned solution payload."""
    trace = {} if stats is None else stats
    if trace is problem:
        raise ValueError("The statistics object must be distinct from the problem")
    trace.clear()
    if not 0 <= options.get("branch", 3) <= 3 or not 0 <= options.get("weight_limit", 4096) <= 65_536:
        raise ValueError("Development options outside supported limits")
    try:
        campaign = Campaign(problem)
        result = _candidate(campaign, trace, **options)
        if result["score"] == result["ceiling"]:
            return result
        # A low-ranked standalone job may still fit the leftover budget even
        # when all higher-ranked moves are unaffordable. Scan all clients once.
        rem, seen = optimizer._residual(campaign, result["rows"])
        order = [j for j, item in enumerate(campaign.choices)
                 if item.client not in seen and rem[1 + item.channel] and item.reserve <= rem[0]]
        if order:
            order.sort(key=lambda j: -campaign.choices[j].reward)
            p = result["proof"]
            costs = Prices(campaign, [p["budget"], *p["capacity"], *p["staff"]])
            top = optimizer._pack(campaign, order, costs, fixed=result["rows"])
            top = optimizer._stabilize(campaign, top)
            if campaign.score(top) > result["score"]:
                trace["before_fill"] = result["score"]
                result = _result(campaign, top, costs, "fill")
        return result
    except (ArithmeticError, MemoryError, RuntimeError, ValueError) as exc:
        trace["fallback"] = type(exc).__name__
        result = optimizer.solve(problem)
        result["strategy"] = "v0_" + result["strategy"]
        return result


def _tree(trace, offset=0):
    if "split" not in trace:
        return dict(proof=trace["leaf"]["proof"], upper=trace["leaf"]["upper"] + offset)
    children = {b["required"]: _tree(b, offset + b["offset"]) for b in trace["branches"]}
    return dict(split=trace["split"], take=children[True], skip=children[False])


def witness(result, trace):
    """Optional branch proof, stored separately from the dispatch contract."""
    if "split" in trace and "fallback" not in trace:
        return _tree(trace)
    return dict(proof=result["proof"], upper=result["ceiling"])


def solve(problem):
    """Accept a validated problem. Use no future observations and write no files."""
    return run(problem)
