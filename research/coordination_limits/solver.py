"""Price a disjunction, solve reduced cores, reserve whole call envelopes when possible."""

from collections import defaultdict
from math import isfinite
from time import perf_counter
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from retail_lab.integrated import _summary, check
from studies.coordination.solver import _formulate, _decode, bound_from_prices

RADIUS = .10
NODES = (16, 128)
BIG = 40.0
TOL = 1e-7
ZERO = {"prices": [0.] * 4, "slots": []}


class StopClock(Exception):
    """Do not rely on an incumbent from a partially timed computation."""


def _left(deadline):
    delay = deadline - perf_counter()
    if delay <= 0:
        raise StopClock
    return delay


def _relax(model, bounds, deadline):
    c, A, b, _, _, _, service = model
    res = linprog(c, A_ub=A, b_ub=b, bounds=bounds, method="highs",
                  options={"threads": 1, "time_limit": _left(deadline)})
    if res.status == 1:
        raise StopClock
    if res.status == 2:
        return None, ZERO
    if res.status != 0:
        raise RuntimeError(res.message)
    p = np.maximum(0., -res.ineqlin.marginals)
    prices = dict(prices=p[:4].tolist(),
                  slots=[[r, k, float(p[j])] for (r, k), j in service.items() if p[j] > 0])
    return res.x, prices


def _weight(a, proof, rates):
    budget, *channels = proof["prices"]
    k = a["channel"]
    price = rates.get((a["region"], a["product"]), 0.) if k == 0 else 0.
    return a["value"] - budget*a["cost"] - channels[k] - price


def branch_upper(d, proof, split, forced):
    """The residual of a required action can be negative, unlike an optional one."""
    banned = set(split)
    if forced is None:
        other = [a for j, a in enumerate(d["offers"]) if j not in banned]
        extra = 0.
    else:
        target = d["offers"][forced]
        other = [a for a in d["offers"] if a["id"] != target["id"]]
        rates = {(r, k): v for r, k, v in proof["slots"]}
        extra = _weight(target, proof, rates)
    return bound_from_prices({**d, "offers": other}, proof) + extra


def _partition(d, index, x):
    # Use only the observed LP solution, not the dataset label or any future outcome.
    offers = d["offers"]
    fractional = [j for h, j in enumerate(index)
                  if TOL < x[h] < 1-TOL and offers[j]["cost"] >= BIG]
    if not fractional:
        return []
    pivot = max(fractional, key=lambda j: (offers[j]["cost"], -j))
    return [j for j in index if offers[j]["id"] == offers[pivot]["id"]
            and offers[j]["cost"] >= BIG]


def _bounds(d, model, split, forced):
    c, _, _, index = model[:4]
    limits = np.zeros((len(c), 2))
    limits[:, 1] = np.inf
    for pos, j in enumerate(index):
        if forced is None:
            if j in split:
                limits[pos, 1] = 0
        elif d["offers"][j]["id"] == d["offers"][forced]["id"]:
            limits[pos, :] = int(j == forced)
    return limits


def _screen(d, index, limits, prices, width):
    result = limits.copy()
    rates = {(r, k): v for r, k, v in prices["slots"]}
    options = defaultdict(list)
    for h, j in enumerate(index):
        if result[h, 0] == result[h, 1]:
            continue
        offer = d["offers"][j]
        options[offer["id"]].append((h, _weight(offer, prices, rates)))
    for choices in options.values():
        top = max(0., max(v for _, v in choices))
        kept = []
        for h, v in choices:
            if top - v > width:
                result[h, 1] = 0
            else:
                kept.append(h)
        if top > width and len(kept) == 1:
            result[kept[0], :] = 1
    return result


def _reserve(d, index, bounds):
    """If successful, every subset of active calls can use this fixed assignment."""
    staff, offers = d["staff"], d["offers"]
    jobs = [j for i, j in enumerate(index) if bounds[i, 1] and offers[j]["channel"] == 0]
    balance = [w["minutes"] for w in staff]
    workers = {}
    for j in sorted(jobs, key=lambda j: (-offers[j]["minutes"], j)):
        a = offers[j]
        options = [s for s, w in enumerate(staff)
                   if a["region"] == w["region"] and a["product"] in w["skills"]
                   and balance[s] >= a["minutes"]]
        if not options:
            return None
        s = min(options, key=lambda s: (len(staff[s]["skills"]), balance[s], s))
        workers[j] = s
        balance[s] -= a["minutes"]
    return workers


def _integer(d, model, limits, width, prices, nodes, deadline):
    obj, A, b, index, groups, slots, service = model
    reserve = _reserve(d, index, limits)
    # Every unit of unused priced capacity consumes part of the same loss budget.
    lower = np.full(len(b), -np.inf)
    for i, price in enumerate(prices["prices"]):
        if price > 0:
            lower[i] = max(0., b[i] - (width + 1e-7) / price)
            if i:
                lower[i] = np.ceil(lower[i])
    n = len(index)
    if reserve is not None:
        # Drop service rows and staff-pattern variables only with a complete packing.
        active = np.flatnonzero(limits[:n, 1] > 0)
        keep = np.ones(len(b), dtype=bool)
        keep[4:4+len(service)] = False
        A = A[keep, :][:, active]
        obj, b, limits, lower = obj[active], b[keep], limits[active], lower[keep]
        if not len(active) and np.any(lower > 0):
            return None, {"width": width, "nodes": 0, "status": "infeasible",
                          "packed": True, "cap": nodes}
        if not len(active):
            return _summary(d, []), {"width": width, "nodes": 0, "status": "optimal",
                                     "packed": True, "cap": nodes}
    result = milp(obj, integrality=1, bounds=Bounds(limits[:, 0], limits[:, 1]),
                  constraints=LinearConstraint(A, lower, b),
                  options={"threads": 1, "node_limit": nodes, "time_limit": _left(deadline),
                           "mip_abs_gap": 0., "mip_rel_gap": 0.,
                           "primal_feasibility_tolerance": 1e-9,
                           "mip_feasibility_tolerance": 1e-9})
    text = result.message.lower()
    if "time limit" in text:
        raise StopClock
    if result.status == 0 and result.x is not None:
        code = "optimal"
    elif result.status == 2:
        code = "infeasible"
    elif result.status in (1, 4) and ("limit" in text or "iteration" in text):
        code = "node_limit"
    else:
        raise RuntimeError(result.message)
    log = dict(width=width, cap=nodes, nodes=getattr(result, "mip_node_count", None),
               status=code, packed=reserve is not None)
    if result.x is None:
        return None, log
    if reserve is None:
        plan = _decode(d, result.x, index, groups, slots)
    else:
        if not np.isfinite(result.x).all() or np.max(np.abs(result.x-np.rint(result.x))) > 1e-6:
            raise ValueError("Fractional assignment")
        rows = []
        for h in active[result.x > .5]:
            j = index[h]
            a = d["offers"][j]
            rows.append(dict(id=a["id"], offer=j, staff=reserve.get(j),
                             value=a["value"], fee=a["fee"]))
        plan = _summary(d, rows)
    if check(d, plan):
        raise ValueError("Invalid plan")
    return plan, log


def solve(data, backup=None, *, seconds=5., caps=NODES):
    if (not isfinite(seconds) or not 0 <= seconds <= 5 or len(caps) != 2
            or any(type(v) is not int or v < 1 for v in caps)):
        raise ValueError("Invalid cutoff")
    deadline = perf_counter() + seconds
    if backup is None:
        backup = _summary(data, [])
    if check(data, backup):
        raise ValueError("Infeasible fallback")
    best = backup
    root = ZERO
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
            model = _formulate(data)
            if model is None:
                return backup, dict(root=root, split=[], branches=[], reason="empty",
                                    upper=bound_from_prices(data, root))
            index = model[3]
            x, root = _relax(model, (0, None), deadline)
            if x is None:
                raise ValueError("Infeasible relaxation despite empty plan")
            split = _partition(data, index, x)
            leaves = []
            for forced in [None, *split]:
                limits = _bounds(data, model, split, forced)
                feasible, price = _relax(model, limits, deadline) if split else (x, root)
                ceiling = branch_upper(data, price, split, forced)
                entry = dict(forced=forced, price=price, upper=ceiling, passes=[],
                             status="open" if feasible is not None else "infeasible_lp")
                leaves.append(entry)
            for leaf in sorted(leaves, key=lambda branch: -branch["upper"]):
                if leaf["status"] == "infeasible_lp":
                    continue
                if leaf["upper"] <= best["net"] + TOL:
                    leaf["status"] = "price_pruned"
                    continue
                limits = _bounds(data, model, split, leaf["forced"])
                for k, cap in enumerate(caps):
                    gap = max(0., leaf["upper"] - best["net"]) + 1e-6
                    width = min(gap, RADIUS) if k == 0 else gap
                    bounds = _screen(data, index, limits, leaf["price"], width)
                    trial, status = _integer(data, model, bounds, width, leaf["price"], cap, deadline)
                    leaf["passes"].append(status)
                    if trial is not None:
                        if trial["net"] > leaf["upper"] + 1e-6:
                            raise ArithmeticError("Price bound broken")
                        if trial["net"] > best["net"] + 1e-9:
                            best = trial
                    if (status["status"] != "node_limit"
                            and leaf["upper"] - best["net"] + TOL <= width):
                        leaf["status"] = "covered"
                        break
            _left(deadline)
            ceiling = min(bound_from_prices(data, root), max(v["upper"] for v in leaves))
            reason = "node_limit" if any(v["status"] == "open" for v in leaves) else "solved"
            return best, dict(root=root, split=split, branches=leaves, reason=reason, upper=ceiling)
    except StopClock:
        return backup, dict(root=root, split=[], branches=[], reason="safety_stop",
                            upper=bound_from_prices(data, root))

