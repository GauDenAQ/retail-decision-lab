"""Integer model with counts of service patterns rather than person–offer edges."""

from collections import defaultdict
from itertools import product
from math import fsum, isfinite
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_matrix

from retail_lab.integrated import check, _summary

DURATION = (12, 16, 20)


def patterns(minutes, skills):
    """Unused slots are legal, so retaining only maximal patterns is lossless."""
    if (
        type(minutes) is not int
        or not 0 <= minutes <= 240
        or any(type(k) is not int or k not in (0, 1, 2) for k in skills)
    ):
        raise ValueError("Unsupported service window or skill")
    if not skills:
        return []
    axes = [range(minutes // t + 1) if k in skills else (0,) for k, t in enumerate(DURATION)]
    smallest = min(DURATION[s] for s in skills)
    return [
        p
        for p in product(*axes)
        if 0 <= minutes - sum(a * b for a, b in zip(p, DURATION)) < smallest and any(p)
    ]


def _formulate(d):
    if (
        not isfinite(d["budget"])
        or d["budget"] < 0
        or len(d["capacities"]) != 3
        or any(type(k) is not int or k < 0 for k in d["capacities"])
    ):
        raise ValueError("Campaign limits")
    groups = defaultdict(list)
    for j, worker in enumerate(d["staff"]):
        g = (worker["region"], worker["minutes"], tuple(sorted(set(worker["skills"]))))
        groups[g].append(j)
    tasks = set()
    for a in d["offers"]:
        k, ch = a["product"], a["channel"]
        if type(k) is not int or k not in (0, 1, 2) or type(ch) is not int or ch not in (0, 1, 2):
            raise ValueError("Unknown service or channel")
        if a["minutes"] != (DURATION[k] if ch == 0 else 0):
            raise ValueError("Unexpected duration")
        if ch == 0:
            tasks.add((a["region"], k))
    # First the global budget, then three channels, then service slots per region/skill.
    limits = [d["budget"], *d["capacities"]]
    service = {task: 4 + k for k, task in enumerate(sorted(tasks))}
    limits.extend([0] * len(tasks))
    clients = {}
    index, coefficients, values = [], [], []
    for j, a in enumerate(d["offers"]):
        i, ch = a["id"], a["channel"]
        if (
            type(i) is not int
            or not 0 <= i < d["n"]
            or not isfinite(a["value"])
            or not isfinite(a["cost"])
            or a["cost"] < 0
        ):
            raise ValueError("Invalid offer")
        if not (
            a["value"] > 0
            and d["consent"][i]
            and d["recent"][i] < 2
            and not a["reason"]
            and ch in a["allowed"]
            and 0 <= a["day"] < a["expires"] <= 30
        ):
            continue
        if i not in clients:
            clients[i] = len(limits)
            limits.append(1)
        col = len(index)
        index.append(j)
        values.append(a["value"])
        coefficients.extend([(0, col, a["cost"]), (1 + ch, col, 1), (clients[i], col, 1)])
        if ch == 0:
            coefficients.append((service[a["region"], a["product"]], col, 1))
    slots = []
    for group, workers in sorted(groups.items()):
        region, minutes, skills = group
        window = len(limits)
        limits.append(len(workers))
        for pattern in patterns(minutes, skills):
            if not any(v and (region, k) in service for k, v in enumerate(pattern)):
                continue
            col = len(values)
            slots.append((group, pattern))
            values.append(0.0)
            coefficients.append((window, col, 1))
            for k, v in enumerate(pattern):
                if v and (region, k) in service:
                    coefficients.append((service[region, k], col, -v))
    if not index:
        return None
    r, c, data = zip(*coefficients)
    matrix = coo_matrix((data, (r, c)), shape=(len(limits), len(values))).tocsc()
    return -np.asarray(values), matrix, np.asarray(limits), index, groups, slots, service


def _decode(d, x, index, groups, slots):
    if not np.isfinite(x).all() or np.max(np.abs(x - np.rint(x))) > 1e-6:
        raise ValueError("Expected integral incumbent")
    counts = np.rint(x).astype(int)
    if np.min(counts) < 0 or np.max(counts[: len(index)]) > 1:
        raise ValueError("Invalid counts")
    available = {k: list(reversed(ws)) for k, ws in groups.items()}
    remaining = defaultdict(list)
    for amount, (g, pat) in zip(counts[len(index) :], slots, strict=True):
        for _ in range(amount):
            worker = available[g].pop()
            for k, qty in enumerate(pat):
                remaining[g[0], k].extend([worker] * qty)
    rows = []
    for pos in np.flatnonzero(counts[: len(index)]):
        j = index[pos]
        a = d["offers"][j]
        staff = remaining[a["region"], a["product"]].pop() if a["channel"] == 0 else None
        rows.append(dict(offer=j, id=a["id"], staff=staff, value=a["value"], fee=a["fee"]))
    return _summary(d, rows)


def _core_bounds(d, index, prices, slots, width, col_count):
    """Exclude only choices with a local dual loss exceeding the allowed global loss."""
    marginals = {(region, skill): rate for region, skill, rate in slots}
    reduced = defaultdict(list)
    for pos, edge in enumerate(index):
        o = d["offers"][edge]
        k = o["channel"]
        staff_price = marginals.get((o["region"], o["product"]), 0.0) if k == 0 else 0.0
        weight = o["value"] - o["cost"] * prices[0] - prices[1 + k] - staff_price
        reduced[o["id"]].append((pos, weight))
    lower = np.zeros(col_count)
    upper = np.full(col_count, np.inf)
    fixed = 0
    for choices in reduced.values():
        best = max(0.0, max(w for pos, w in choices))
        remaining = []
        for pos, w in choices:
            if best - w > width:
                upper[pos] = 0.0
                fixed += 1
            else:
                remaining.append(pos)
        if best > width and len(remaining) == 1:
            lower[remaining[0]] = upper[remaining[0]] = 1.0
            fixed += 1
    return Bounds(lower, upper), fixed


def solve(d, backup=None, seconds=2.0, prescreen=True, radius=0.025):
    """Solve a small core, then reopen every edge that can still improve the incumbent."""
    if not isfinite(seconds) or seconds < 0 or not isfinite(radius) or radius < 0:
        raise ValueError("Time limit must be nonnegative")
    if backup is None:
        backup = _summary(d, [])
    if check(d, backup):
        raise ValueError("Infeasible fallback")
    model = _formulate(d)
    certificate = dict(
        prices=[0.0] * 4,
        slots=[],
        nodes=0,
        columns=0,
        reported_bound=None,
        reason="empty" if model is None else "disabled",
        fallback=True,
        passes=[],
    )
    if model is None or seconds == 0:
        return backup, certificate
    objective, A, b, index, groups, slots, service = model
    certificate["columns"] = len(objective)
    selected = backup
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        relaxed = linprog(
            objective,
            A_ub=A,
            b_ub=b,
            bounds=(0, None),
            method="highs",
            options={"threads": 1, "time_limit": seconds},
        )
        if relaxed.status not in (0, 1):
            raise RuntimeError(f"Unexpected LP termination {relaxed.status}")
        dual = (
            np.maximum(0, -relaxed.ineqlin.marginals) if relaxed.status == 0 else np.zeros(len(b))
        )
        certificate.update(
            prices=dual[:4].tolist(),
            slots=[[r, k, float(dual[j])] for (r, k), j in service.items() if dual[j] > 0],
        )
        ceiling = bound_from_prices(d, certificate)
        for tentative in (
            [True, False] if prescreen and len(index) > 80 and relaxed.status == 0 else [False]
        ):
            if prescreen:
                width = max(0.0, ceiling - selected["net"]) + 1e-6
                if tentative:
                    width = min(width, radius)
                bounds, fixed = _core_bounds(
                    d, index, certificate["prices"], certificate["slots"], width, len(objective)
                )
            else:
                bounds, fixed, width = Bounds(0, np.inf), 0, None
            opt = milp(
                objective,
                integrality=1,
                bounds=bounds,
                constraints=LinearConstraint(A, -np.inf, b),
                options={
                    "threads": 1,
                    "time_limit": seconds,
                    "mip_rel_gap": 0.0,
                    "mip_abs_gap": 0.0,
                    "primal_feasibility_tolerance": 1e-9,
                    "mip_feasibility_tolerance": 1e-9,
                },
            )
            certificate["nodes"] += int(getattr(opt, "mip_node_count", None) or 0)
            certificate["passes"].append(dict(width=width, fixed=fixed, exit=int(opt.status)))
            if opt.status == 2 and tentative:
                continue
            if opt.status not in (0, 1) or (opt.status == 0 and opt.x is None):
                raise RuntimeError(f"Unexpected integer solver status {opt.status}")
            if opt.x is not None:
                candidate = _decode(d, opt.x, index, groups, slots)
                if check(d, candidate):
                    raise ValueError("Invalid integer solution")
                if candidate["net"] >= selected["net"]:
                    selected = candidate
                    certificate["fallback"] = False
            # A restricted proof only covers the original feasible set if no excluded
            # edge can improve on this solution. Otherwise discard this local bound.
            if tentative and (ceiling - selected["net"] + 1e-7 > width or opt.status != 0):
                continue
            bound = getattr(opt, "mip_dual_bound", None)
            upper = -float(bound) if bound is not None and isfinite(bound) else None
            if upper is not None and selected["net"] > upper + 1e-6:
                raise ValueError("Inconsistent integer bound")
            certificate["reported_bound"] = upper
            certificate["reason"] = "solved" if opt.status == 0 else "limit"
            return selected, certificate
    raise RuntimeError("No final solve")


def bound_from_prices(d, certificate):
    """Lagrangian upper bound valid for any nonnegative price vector."""
    budget, *channels = certificate["prices"]
    rates = {(r, k): v for r, k, v in certificate["slots"]}
    if (
        len(channels) != 3
        or len(rates) != len(certificate["slots"])
        or any(not isfinite(p) or p < 0 for p in [budget, *channels, *rates.values()])
    ):
        raise ValueError("Invalid dual price")
    best = defaultdict(float)
    for a in d["offers"]:
        ch = a["channel"]
        price = rates.get((a["region"], a["product"]), 0.0) if ch == 0 else 0.0
        best[a["id"]] = max(best[a["id"]], a["value"] - channels[ch] - budget * a["cost"] - price)
    revenue = [
        d["budget"] * budget,
        *[n * p for n, p in zip(d["capacities"], channels)],
        *best.values(),
    ]
    for s in d["staff"]:
        rates_local = [rates.get((s["region"], k), 0.0) for k in range(3)]
        price = max(
            (
                fsum(q * p for q, p in zip(pattern, rates_local))
                for pattern in patterns(s["minutes"], s["skills"])
            ),
            default=0.0,
        )
        revenue.append(price)
    return fsum(revenue)
