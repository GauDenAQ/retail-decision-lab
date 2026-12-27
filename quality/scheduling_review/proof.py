"""Independent reviewer RDL-82. Only standard Python. Inputs satisfy dispatch/CONTRACT.md.
This module never reads planner state. It accepts a feasible incumbent, plus prices
and optionally a partition and a summary to cross-check. It neither calls the
production auditor nor reproduces the solver's half-list merge.
"""

from __future__ import annotations

import re

UNIT = 1_000_000
ZERO = (0, 0, 0, 0)


def require(valid, error):
    if not valid:
        raise ValueError(error)


def _shape(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), "shape " + fields)


def _ledger(p, result):
    _shape(result, "rows score ceiling proof status strategy")
    require(type(result["rows"]) is list, "list")
    require(type(result["strategy"]) is str and
            re.fullmatch("[a-z0-9_]{1,48}", result["strategy"]), "strategy")
    score, upper = result["score"], result["ceiling"]
    require(type(score) is int and type(upper) is int and score <= upper, "integer score or ceiling")
    require(result["status"] == ("FEASIBLE" if score < upper else "BOUND_MET"), "status")
    left = list(p["capacity"])
    mins = [s["minutes"] for s in p["staff"]]
    reserve = p["budget"]
    seen = {}
    banned = set(p["blocked"])
    prev, gain = -1, 0
    for row in result["rows"]:
        require(type(row) is list and len(row) == 2, "row")
        j, a = row
        require(type(j) is int and prev < j < len(p["offers"]), "offer order")
        o = p["offers"][j]
        i, c = o["client"], o["channel"]
        require(i not in seen and i not in banned, "contact")
        if c == 0:
            require(type(a) is int and 0 <= a < len(mins), "worker")
            s = p["staff"][a]
            require(s["region"] == o["region"] and o["product"] in s["skills"], "qualification")
            mins[a] -= o["minutes"]
        else:
            require(a is None, "unnecessary worker")
        left[c] -= 1
        reserve -= o["reserve"]
        gain += o["gain"]
        seen[i], prev = row, j
    require(min([*left, *mins, reserve]) >= 0, "allowance")
    old = {}
    for j, a in p["prior"]:
        i = p["offers"][j]["client"]
        if i not in banned:
            old[i] = j, a
            if seen.get(i) != [j, a]:
                k = 0 if i not in seen else 1 if seen[i][0] != j else 2
                gain -= p["penalties"][k]
    require(score == gain, "ledger")
    return old, banned


def _prices(proof, size):
    _shape(proof, "capacity staff budget")
    channels, persons = proof["capacity"], proof["staff"]
    require(type(channels) is list and len(channels) == 3, "channel price count")
    require(type(persons) is list and len(persons) == size, "worker price count")
    cost = proof["budget"], *channels
    require(all(type(x) is int and 0 <= x <= 10**18 for x in (*cost, *persons)), "price")
    return cost, persons


def _dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def _workload(o):
    return (o["reserve"], *(int(o["channel"] == c) for c in range(3)))


def _subtract(left, used):
    return tuple(a - b for a, b in zip(left, used, strict=True))


def _leaf(p, price, old, banned, forced, ignored, limits):
    """Reconstruct this branch from root actions; assign a direct omission cost."""
    funds, labor = _prices(price, len(p["staff"]))
    lose, switch, move = p["penalties"]
    baseline = -lose * len(old.keys() - forced.keys())
    for i, j in forced.items():
        baseline += p["offers"][j]["gain"]
        if i in old and old[i][0] != j:
            baseline -= switch
    value = UNIT * baseline + _dot(labor, [s["minutes"] for s in p["staff"]])
    groups = {}
    for j, o in enumerate(p["offers"]):
        i = o["client"]
        if i in banned or i in forced or j in ignored:
            continue
        c = o["channel"]
        if o["reserve"] > limits[0] or limits[1 + c] == 0:
            continue
        reward = o["gain"]
        if i in old:
            reward += lose
            if j != old[i][0]:
                reward -= switch
        if c:
            worth = UNIT * reward
        else:
            worth = 0
            for a, person in enumerate(p["staff"]):
                if (person["minutes"] >= o["minutes"] and person["region"] == o["region"]
                        and o["product"] in person["skills"]):
                    fee = move if i in old and j == old[i][0] and a != old[i][1] else 0
                    worth = max(worth, UNIT * (reward - fee) - labor[a] * o["minutes"])
        if worth > 0:
            used = _workload(o)
            groups.setdefault(i, [(ZERO, 0, 0)]).append((used, worth, worth - _dot(used, funds)))
    menus = [(max(reduced for _, _, reduced in g), g) for g in groups.values()]
    total = value + _dot(limits, funds) + sum(top for top, _ in menus)
    return total, value, menus


def _close(total, value, menus, limits, target, cap):
    """One-pass dynamic programming on 4 exact capacities.

    Same resource tuple => larger workforce-adjusted profit dominates. The sum of
    reduced losses of any prefix must not exceed the total surplus over target.
    """
    surplus = total - target
    if surplus < 0:
        return "price", 0
    free = []
    for top, options in menus:
        keep = [(used, w, top - margin) for used, w, margin in options if top - margin <= surplus]
        if len(keep) == 1:
            used, w, _ = keep[0]
            limits = _subtract(limits, used)
            value += w
        else:
            free.append(keep)
    if min(limits) < 0:
        return "forced", 0
    best = {ZERO: (value, 0)}
    transitions = 0
    free.sort(key=lambda m: -sorted(loss for _, _, loss in m)[1])
    for menu in free:
        newer = {}
        for spent, (reward, gap) in best.items():
            for used, amount, loss in menu:
                transitions += 1
                if transitions > cap or len(newer) > 80_000:
                    return "cutoff", transitions
                if loss + gap > surplus:
                    continue
                key = (spent[0]+used[0], spent[1]+used[1], spent[2]+used[2], spent[3]+used[3])
                if any(x > y for x, y in zip(key, limits, strict=True)):
                    continue
                if key not in newer or newer[key][0] < amount + reward:
                    newer[key] = (amount + reward, gap + loss)
        best = newer
        if not best:
            break
    return ("open" if any(r >= target for r, _ in best.values()) else "closed"), transitions


def _check_report(report, leaves, score, split):
    """Compare claimed arithmetic. Telemetry is checked by deterministic replay."""
    _shape(report, "leaves proved states split_ceiling secondary_ceiling")
    require(type(report["proved"]) is bool and type(report["states"]) is int
            and report["states"] >= 0, "telemetry")
    require(type(report["leaves"]) is list and len(report["leaves"]) == len(leaves), "leaves")
    require(type(report["split_ceiling"]) is int and report["split_ceiling"] == split, "split bound")
    best = []
    for given, observed in zip(report["leaves"], leaves, strict=True):
        _shape(given, "reason upper")
        require(type(given["upper"]) is int and given["upper"] == observed["upper"], "leaf")
        reason = given["reason"]
        if reason == "price":
            require(observed["dp"] == "price", "unverified price")
        elif reason == "forced":
            require(observed["dp"] == "forced", "unverified forcing")
        elif reason == "enumerated":
            require(observed["dp"] == "closed", "unverified enumeration")
        else:
            require(reason in ("open", "state_limit", "width_limit", "pair_limit"), "reason")
            require(observed["dp"] not in ("price", "forced"), "unexplained open leaf")
            if reason == "open":
                require(observed["dp"] in ("open", "cutoff"), "unverified opening")
        best.append(min(score, given["upper"]) if reason in ("forced", "enumerated") else given["upper"])
    expected = min(split, max(best))
    require(type(report["secondary_ceiling"]) is int and report["secondary_ceiling"] == expected
            and report["proved"] == (expected == score), "secondary")


def review(p, result, tree=None, report=None, *, cap=750_000):
    """Rebuild the root and all leaf bounds from a validated contract input."""
    require(type(cap) is int and cap > 0, "dp limit")
    old, banned = _ledger(p, result)
    score = result["score"]
    root = dict(proof=result["proof"], upper=result["ceiling"])
    limits = (p["budget"], *p["capacity"])
    root_model = _leaf(p, root["proof"], old, banned, {}, set(), limits)
    require(root_model[0] // UNIT == root["upper"], "contract bound")
    leaves = []

    def descend(node, fixed, excluded, residual, level):
        require(type(node) is dict and level <= 3, "invalid branch")
        if "split" not in node:
            _shape(node, "proof upper")
            model = root_model if node is root else _leaf(
                p, node["proof"], old, banned, fixed, excluded, residual)
            total, value, menus = model
            require(type(node["upper"]) is int and node["upper"] == total // UNIT, "leaf bound")
            dp, steps = _close(total, value, menus, residual, UNIT * (score + 1), cap)
            leaves.append(dict(upper=node["upper"], dp=dp, transitions=steps))
            return
        _shape(node, "split skip take")
        j = node["split"]
        require(type(j) is int and 0 <= j < len(p["offers"]) and j not in excluded, "offer id")
        o = p["offers"][j]
        i = o["client"]
        after = _subtract(residual, _workload(o))
        require(i not in banned and i not in fixed and o["channel"] != 0 and min(after) >= 0,
                "illegal split")
        descend(node["take"], {**fixed, i: j}, excluded, after, level + 1)
        descend(node["skip"], fixed, excluded | {j}, residual, level + 1)

    descend(tree if tree is not None else root, {}, set(), limits, 0)
    split = min(root["upper"], max(q["upper"] for q in leaves))
    upper = min(split, max(score if q["dp"] in ("forced", "closed") else q["upper"] for q in leaves))
    require(upper >= score, "contradictory upper")
    if report is not None:
        _check_report(report, leaves, score, split)
    return dict(leaves=leaves, split=split, upper=upper, proved=upper == score)

