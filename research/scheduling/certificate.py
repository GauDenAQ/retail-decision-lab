"""Independent optional verifier. No optimizer imports, numerical solvers or mutation."""

from __future__ import annotations

from bisect import bisect_right

from dispatch.audit import audit

D = 1_000_000


def _prices(problem, p):
    if type(p) is not dict or p.keys() != {"budget", "capacity", "staff"}:
        raise ValueError("Malformed leaf prices")
    for field, count in (("capacity", 3), ("staff", len(problem["staff"]))):
        if type(p[field]) is not list or len(p[field]) != count:
            raise ValueError("Wrong resource count")
    values = [p["budget"], *p["capacity"], *p["staff"]]
    if any(type(v) is not int or not 0 <= v <= 10**18 for v in values):
        raise ValueError("Invalid resource price")
    return values


def _reduced(problem, active, caps, spent, old, price):
    """Relax staff minutes into prices. Keep budget and channel quotas explicit."""
    skip = (0, 0, 0, 0, 0, 0)
    total = D * spent + sum(u * v for u, v in zip(caps, price[:4]))
    total += sum(s["minutes"] * rate for s, rate in zip(problem["staff"], price[4:]))
    menus = {}
    cancel, change, move = problem["penalties"]
    for j in active:
        o = problem["offers"][j]
        c, i, b = o["channel"], o["client"], o["reserve"]
        if b > caps[0] or not caps[1 + c]:
            continue
        gain = o["gain"]
        if i in old:
            gain += cancel - (change if old[i][0] != j else 0)
        if not c:
            previous = old.get(i)
            trials = [D * (gain - (move if previous and previous[0] == j
                                    and previous[1] != a else 0)) - price[4 + a] * o["minutes"]
                      for a, s in enumerate(problem["staff"])
                      if o["product"] in s["skills"] and s["region"] == o["region"]
                      and s["minutes"] >= o["minutes"]]
            if not trials:
                continue
            worth = max(trials)
        else:
            worth = D * gain
        if worth <= 0:
            continue
        margin = worth - price[0] * b - price[1 + c]
        menus.setdefault(i, [skip]).append(
            (margin, b, int(c == 0), int(c == 1), int(c == 2), worth)
        )
    losses = []
    for options in menus.values():
        maximum = max(item[0] for item in options)
        total += maximum
        losses.append([(maximum - d, b, x, y, z, w) for d, b, x, y, z, w in options])
    return total, losses


def _enumerate(menus, gap, cap, limit):
    """Full multiple-choice expansion, with no heap or solver control flow."""
    rows = [(0, 0, 0, 0, 0, 0)]
    for options in menus:
        expanded = []
        for d, b, x, y, z, w in rows:
            for h, f, a, s, t, g in options:
                if d + h <= gap and b + f <= cap[0] and x + a <= cap[1] and y + s <= cap[2] and z + t <= cap[3]:
                    expanded.append((d + h, b + f, x + a, y + s, z + t, w + g))
                    if len(expanded) > limit:
                        return None
        rows = expanded
    return rows


def _exclude(total, losses, caps, price, target, limit, diagnostics):
    """Can a workforce-relaxed plan reach target? False positives mean no proof."""
    gap = total - D * target
    if gap < 0:
        return "price"
    work = []
    rem = list(caps)
    for options in losses:
        keep = sorted(item for item in options if item[0] <= gap)
        if len(keep) == 1:
            for k in range(4):
                rem[k] -= keep[0][1 + k]
        else:
            work.append(keep)
    if min(rem) < 0:
        return "forced"
    if len(work) > 400:
        return "width_limit"
    work.sort(key=lambda menu: -menu[1][0])
    left = _enumerate(work[::2], gap, rem, limit)
    right = _enumerate(work[1::2], gap, rem, limit)
    if left is None or right is None:
        return "state_limit"
    diagnostics["states"] += len(left) + len(right)
    # Fixed singletons always have zero loss. Their consumption is in rem.
    groups = {}
    for d, b, x, y, z, w in right:
        groups.setdefault((x, y, z), []).append((b, w))
    lookup = {}
    for key, items in groups.items():
        funds, best = [], []
        for b, w in sorted(items):
            if not best or w > best[-1]:
                funds.append(b)
                best.append(w)
        lookup[key] = funds, best
    # The sum of the maxima over free clients is exactly the value of the
    # zero-loss choices minus their channel and money charges.
    constant = total - sum(p * c for p, c in zip(price[:4], rem))
    for menu in work:
        _, b, x, y, z, w = menu[0]
        constant -= w - price[0]*b - price[1]*x - price[2]*y - price[3]*z
    probes = 0
    for loss, b, x, y, z, w in left:
        for (a, s, t), (funds, best) in lookup.items():
            probes += 1
            if probes > limit * 25:
                return "pair_limit"
            if x + a <= rem[1] and y + s <= rem[2] and z + t <= rem[3]:
                idx = bisect_right(funds, rem[0] - b) - 1
                if idx >= 0 and constant + w + best[idx] >= D * target:
                    return "open"
    return "enumerated"


def verify(problem, result, tree=None, *, limit=16_384):
    """Validate every split and leaf. The result's contract status remains unchanged."""
    audit(problem, result)
    if type(limit) is not int or not 1 <= limit <= 100_000:
        raise ValueError("Bad verification limit")
    if tree is None:
        tree = dict(proof=result["proof"], upper=result["ceiling"])
    offers = problem["offers"]
    blocked = set(problem["blocked"])
    old = {offers[j]["client"]: (j, a) for j, a in problem["prior"]
           if offers[j]["client"] not in blocked}
    cancel, change, _ = problem["penalties"]
    cap = [problem["budget"], *problem["capacity"]]
    unblocked = [j for j, o in enumerate(offers) if o["client"] not in blocked]
    report = dict(states=0, leaves=[])

    def visit(node, active, residual, base, depth):
        if type(node) is not dict or depth > 3:
            raise ValueError("Malformed branch")
        if node.keys() == {"proof", "upper"}:
            price = _prices(problem, node["proof"])
            total, losses = _reduced(problem, active, residual, base, old, price)
            if type(node["upper"]) is not int or total // D != node["upper"]:
                raise ValueError("Leaf ceiling differs from its prices")
            reason = _exclude(total, losses, residual, price, result["score"] + 1, limit, report)
            report["leaves"].append(dict(upper=total // D, reason=reason))
            if reason in {"forced", "enumerated"}:
                return result["score"]
            return total // D
        if node.keys() != {"split", "take", "skip"}:
            raise ValueError("Malformed partition")
        j = node["split"]
        if type(j) is not int or j not in active:
            raise ValueError("Illegal branch offer")
        o = offers[j]
        i, c = o["client"], o["channel"]
        if not c or o["reserve"] > residual[0] or not residual[c + 1]:
            raise ValueError("Only an available digital offer can be split")
        funds = residual.copy()
        funds[0] -= o["reserve"]
        funds[1 + c] -= 1
        reward = o["gain"]
        if i in old:
            reward += cancel - (change if old[i][0] != j else 0)
        take = visit(node["take"], [k for k in active if offers[k]["client"] != i],
                     funds, base + reward, depth + 1)
        skip = visit(node["skip"], [k for k in active if k != j], residual, base, depth + 1)
        return max(take, skip)

    upper = visit(tree, unblocked, cap, -cancel * len(old), 0)
    report["split_ceiling"] = min(result["ceiling"], max(v["upper"] for v in report["leaves"]))
    report["secondary_ceiling"] = min(result["ceiling"], upper)
    report["proved"] = report["secondary_ceiling"] == result["score"]
    if report["secondary_ceiling"] < result["score"]:
        raise ArithmeticError("Supplementary bound below feasible score")
    return report
