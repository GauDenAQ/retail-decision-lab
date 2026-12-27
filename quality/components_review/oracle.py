"""Tiny exact oracle from the dispatch contract, independent of all project imports.

Enumerate actual customer actions including skipping a contact. No grouping of
equal menus, no compressed capacities and no pruning based on prices.
"""

from itertools import product


def need(ok, message):
    if not ok:
        raise ValueError(message)


def menus(p):
    """Expand every worker explicitly and retain nonpositive alternatives."""
    result = [[None] for _ in range(p["n"])]
    for j, o in enumerate(p["offers"]):
        i, k, c = (o[q] for q in ("client", "product", "channel"))
        if i in p["blocked"] or o["reserve"] > p["budget"] or not p["capacity"][c]:
            continue
        if c:
            result[i].append((j, None))
            continue
        for a, worker in enumerate(p["staff"]):
            if (
                k in worker["skills"]
                and o["region"] == worker["region"]
                and worker["minutes"] >= (12, 16, 20)[k]
            ):
                result[i].append((j, a))
    return result


def payoff(p, i, action):
    if i in p["blocked"]:
        return 0
    penalty = p["penalties"]
    earlier = next(((j, a) for j, a in p["prior"] if p["offers"][j]["client"] == i), None)
    if action is None:
        return -penalty[0] if earlier is not None else 0
    j, a = action
    price = p["offers"][j]["gain"]
    if earlier is None or earlier == action:
        return price
    return price - penalty[2 if j == earlier[0] else 1]


def usage(p, action):
    values = [0] * (4 + len(p["staff"]))
    if action is not None:
        j, a = action
        o = p["offers"][j]
        values[0] = o["reserve"]
        values[1 + o["channel"]] = 1
        if a is not None:
            values[4 + a] = (12, 16, 20)[o["product"]]
    return tuple(values)


def capacities(p):
    return (p["budget"], *p["capacity"], *(u["minutes"] for u in p["staff"]))


def exact(p):
    """Exhaust the Cartesian product including all ties on tiny synthetic cases."""
    need(1 <= p["n"] <= 8, "Use at most eight clients")
    options = [
        [(a, usage(p, a), payoff(p, i, a)) for a in group] for i, group in enumerate(menus(p))
    ]
    cap = capacities(p)
    best = winner = None
    for chosen in product(*options):
        if any(sum(choice[1][j] for choice in chosen) > limit for j, limit in enumerate(cap)):
            continue
        score = sum(choice[2] for choice in chosen)
        if best is None or score > best:
            best = score
            winner = sorted(list(choice[0]) for choice in chosen if choice[0] is not None)
    return winner, best


def ledger(p, rows):
    """Check client identity and simultaneous usage against original capacities."""
    clients = {}
    order = -1
    options = menus(p)
    used = [0] * len(capacities(p))
    need(type(rows) is list, "rows")
    for row in rows:
        need(type(row) is list and len(row) == 2, "pair")
        j, a = row
        need(type(j) is int and order < j < len(p["offers"]), "offer index or order")
        need(a is None or type(a) is int, "worker index")
        i = p["offers"][j]["client"]
        need(i not in clients and (j, a) in options[i], "duplicate client or ineligible action")
        clients[i] = (j, a)
        used = [x + y for x, y in zip(used, usage(p, (j, a)), strict=True)]
        order = j
    need(all(v <= b for v, b in zip(used, capacities(p), strict=True)), "capacity")
    return sum(payoff(p, i, clients.get(i)) for i in range(p["n"]))


def ceiling(p, proof):
    """Maximize full per-client net payoff directly with one final floor."""
    need(type(proof) is dict and set(proof) == {"budget", "capacity", "staff"}, "proof fields")
    need(type(proof["capacity"]) is list and len(proof["capacity"]) == 3, "channel prices")
    need(type(proof["staff"]) is list and len(proof["staff"]) == len(p["staff"]), "worker prices")
    price = (proof["budget"], *proof["capacity"], *proof["staff"])
    need(all(type(r) is int and 0 <= r <= 10**18 for r in price), "proof range")

    def value(vector):
        return sum(a * b for a, b in zip(price, vector, strict=True))

    total = value(capacities(p))
    for i, group in enumerate(menus(p)):
        total += max(payoff(p, i, a) * 1_000_000 - value(usage(p, a)) for a in group)
    return total // 1_000_000


def zero(p):
    return dict(budget=0, capacity=[0] * 3, staff=[0] * len(p["staff"]))


def result(p, rows=None, proof=None):
    rows = [] if rows is None else rows
    proof = zero(p) if proof is None else proof
    score = ledger(p, rows)
    top = ceiling(p, proof)
    need(score <= top, "broken oracle bound")
    return dict(
        rows=rows,
        score=score,
        ceiling=top,
        proof=proof,
        status="BOUND_MET" if score == top else "FEASIBLE",
        strategy="oracle",
    )


def inspect(p, x):
    check = result(p, x["rows"], x["proof"])
    for key in ("score", "ceiling", "status"):
        need(type(x[key]) is type(check[key]) and x[key] == check[key], key)
    return x["score"]


def digital_exact(p):
    """Independent dense budget recursion, for one digital action per person."""
    need(p["n"] == len(p["offers"]) and p["capacity"][1] == p["n"], "not simple digital")
    need(not p["blocked"] and not p["prior"] and p["budget"] <= 50000, "unexpected profile")
    scores = [0] * (p["budget"] + 1)
    for i, o in enumerate(p["offers"]):
        need(o["client"] == i and o["channel"] == 1, "expected a single SMS")
        cost = o["reserve"]
        for b in range(p["budget"], cost - 1, -1):
            scores[b] = max(scores[b], scores[b - cost] + o["gain"])
    return scores[-1]
