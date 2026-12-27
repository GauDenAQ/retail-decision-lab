"""Independent integer checks for a rescheduled 30-day campaign.

No selection routine, simulator, third-party package or other dispatch module
is used here. The caller keeps ownership of both JSON objects.
"""

from __future__ import annotations

import re


_SCALE = 1_000_000
_PRICE_LIMIT = 10**18
_DURATION = (12, 16, 20)
_STRATEGY = re.compile(r"[a-z0-9_]{1,48}")
_INPUT = frozenset("n budget capacity staff offers prior blocked penalties".split())
_PERSON = frozenset(("region", "skills", "minutes"))
_OFFER = frozenset("client product region channel minutes gain reserve".split())
_OUTPUT = frozenset("rows score ceiling status strategy proof".split())
_PROOF = frozenset(("budget", "capacity", "staff"))


def _fields(record, names, context):
    if (
        type(record) is not dict
        or len(record) != len(names)
        or any(type(k) is not str for k in record)
        or record.keys() != names
    ):
        raise ValueError(context + " fields")


def _array(values, minimum, maximum, context):
    if type(values) is not list or not minimum <= len(values) <= maximum:
        raise ValueError(context + " list or length")


def _integer(value, lower, upper, context):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(context + " integer or range")


def _vector(numbers, count, largest, context):
    _array(numbers, count, count, context)
    for x in numbers:
        _integer(x, 0, largest, context)


def _ordered(indices, upper, context):
    last = -1
    for i in indices:
        _integer(i, last + 1, upper, context)
        last = i


def _schedule(problem, rows, *, historical):
    """A historical worker may now be unavailable or out of minutes."""
    label = "prior" if historical else "rows"
    _array(rows, 0, problem["n"], label)
    offers = problem["offers"]
    staff = problem["staff"]
    channel = [0, 0, 0]
    allocated = [0] * len(staff)
    blocked = set(problem["blocked"])
    by_client = {}
    spent = 0
    prev = -1
    for pair in rows:
        _array(pair, 2, 2, label)
        j, a = pair
        _integer(j, prev + 1, len(offers) - 1, label + " offer order")
        prev = j
        offer = offers[j]
        i, c = offer["client"], offer["channel"]
        if i in by_client:
            raise ValueError(label + " repeated client")
        if not historical and i in blocked:
            raise ValueError("blocked contact")
        if c == 0:
            _integer(a, 0, len(staff) - 1, label + " worker")
            person = staff[a]
            if person["region"] != offer["region"] or offer["product"] not in person["skills"]:
                raise ValueError(label + " worker qualification")
            allocated[a] += offer["minutes"]
            if not historical and allocated[a] > person["minutes"]:
                raise ValueError("minutes exhausted")
        elif a is not None:
            raise ValueError(label + " worker on remote channel")
        by_client[i] = (j, a)
        channel[c] += 1
        spent += offer["reserve"]
        if not historical:
            if spent > problem["budget"]:
                raise ValueError("budget exhausted")
            if channel[c] > problem["capacity"][c]:
                raise ValueError("channel exhausted")
    return by_client


def _input(problem):
    _fields(problem, _INPUT, "problem")
    n = problem["n"]
    _integer(n, 1, 10000, "n")
    _integer(problem["budget"], 0, 10**11, "budget")
    _vector(problem["capacity"], 3, n, "capacity")
    _vector(problem["penalties"], 3, 10**6, "penalties")
    _array(problem["blocked"], 0, n, "blocked")
    _ordered(problem["blocked"], n - 1, "blocked order")
    _array(problem["staff"], 0, 120, "staff")
    for p in problem["staff"]:
        _fields(p, _PERSON, "worker")
        _integer(p["region"], 0, 3, "worker region")
        _integer(p["minutes"], 0, 60, "worker minutes")
        _array(p["skills"], 1, 3, "skills")
        _ordered(p["skills"], 2, "skills order")
    _array(problem["offers"], 0, 9 * n, "offers")
    regions = [None] * n
    seen = [0] * n
    for o in problem["offers"]:
        _fields(o, _OFFER, "offer")
        i, k, region, c = o["client"], o["product"], o["region"], o["channel"]
        _integer(i, 0, n - 1, "client")
        _integer(k, 0, 2, "product")
        _integer(region, 0, 3, "offer region")
        _integer(c, 0, 2, "channel")
        if regions[i] is not None and regions[i] != region:
            raise ValueError("inconsistent client region")
        regions[i] = region
        if k == 2 and c != 0:
            raise ValueError("review must be a call")
        mask = 1 << (3 * k + c)
        if seen[i] & mask:
            raise ValueError("duplicate client product channel")
        seen[i] |= mask
        need = _DURATION[k] if not c else 0
        _integer(o["minutes"], need, need, "offer minutes")
        _integer(o["gain"], -(10**9), 10**9, "gain")
        _integer(o["reserve"], 0, 10**9, "reserve")
    return _schedule(problem, problem["prior"], historical=True)


def validate(problem) -> None:
    """Validate the complete input or raise ValueError without echoing data."""
    _input(problem)


def _score(problem, current):
    # Read the original ledger, one event at most per unblocked prior client.
    offers = problem["offers"]
    excluded = set(problem["blocked"])
    lost, replaced, moved = problem["penalties"]
    value = sum(offers[j]["gain"] for j, _ in current.values())
    for j, a in problem["prior"]:
        i = offers[j]["client"]
        if i in excluded:
            continue
        if i not in current:
            value -= lost
        elif current[i][0] != j:
            value -= replaced
        elif current[i][1] != a:
            value -= moved
    return value


def _ceiling(problem, old, prices):
    _fields(prices, _PROOF, "proof")
    funds, units, minutes = prices["budget"], prices["capacity"], prices["staff"]
    staff = problem["staff"]
    _integer(funds, 0, _PRICE_LIMIT, "budget price")
    _vector(units, 3, _PRICE_LIMIT, "channel price")
    _vector(minutes, len(staff), _PRICE_LIMIT, "staff price")
    total = funds * problem["budget"]
    total += sum(price * cap for price, cap in zip(units, problem["capacity"], strict=True))
    total += sum(price * s["minutes"] for price, s in zip(minutes, staff, strict=True))

    # For a given region and product, the cheapest qualified worker maximizes
    # the reduced profit whenever there is no special price for staying put.
    cheapest = {}
    for person, price in zip(staff, minutes, strict=True):
        for k in person["skills"]:
            if person["minutes"] >= _DURATION[k]:
                key = person["region"], k
                if key not in cheapest or price < cheapest[key]:
                    cheapest[key] = price

    lost, replaced, moved = problem["penalties"]
    excluded = set(problem["blocked"])
    total -= _SCALE * lost * sum(i not in excluded for i in old)
    gain = [0] * problem["n"]
    for j, o in enumerate(problem["offers"]):
        i, c = o["client"], o["channel"]
        if i in excluded or not problem["capacity"][c] or o["reserve"] > problem["budget"]:
            continue
        profit = _SCALE * o["gain"] - funds * o["reserve"] - units[c]
        keep = False
        if i in old:
            keep = old[i][0] == j
            profit += _SCALE * (lost if keep else lost - replaced)
        if c == 0:
            key = o["region"], o["product"]
            if key not in cheapest:
                continue
            m = o["minutes"]
            cost = cheapest[key] * m
            if keep:
                incumbent = old[i][1]
                # If the cheapest worker *is* the incumbent, this first term
                # is weakly dominated by the explicit no-switch term below.
                cost += _SCALE * moved
                if staff[incumbent]["minutes"] >= m:
                    cost = min(cost, minutes[incumbent] * m)
            profit -= cost
        if profit > gain[i]:
            gain[i] = profit
    return (total + sum(gain)) // _SCALE


def audit(problem, result) -> None:
    """Verify feasibility, objective, resource prices, integer bound and label."""
    old = _input(problem)
    _fields(result, _OUTPUT, "result")
    if type(result["strategy"]) is not str or not _STRATEGY.fullmatch(result["strategy"]):
        raise ValueError("strategy")
    if type(result["score"]) is not int or type(result["ceiling"]) is not int:
        raise ValueError("integer score and ceiling required")
    current = _schedule(problem, result["rows"], historical=False)
    net = _score(problem, current)
    if net != result["score"]:
        raise ValueError("score")
    upper = _ceiling(problem, old, result["proof"])
    if upper != result["ceiling"] or upper < net:
        raise ValueError("ceiling")
    status = "BOUND_MET" if net == upper else "FEASIBLE"
    if type(result["status"]) is not str or result["status"] != status:
        raise ValueError("status")


def oracle(problem) -> int:
    """Exponential tiny-instance reference, independent of the price calculation."""
    validate(problem)
    offers = problem["offers"]
    staff = problem["staff"]
    banned = set(problem["blocked"])
    previous = {offers[j]["client"]: (j, a) for j, a in problem["prior"]}
    lose, switch, move = problem["penalties"]

    # Build alternatives directly, including the actual score of omission.
    options = {}
    for j, o in enumerate(offers):
        i = o["client"]
        if i in banned:
            continue
        choices = options.setdefault(i, [])
        c = o["channel"]
        if not problem["capacity"][c] or o["reserve"] > problem["budget"]:
            continue
        workers = range(len(staff)) if c == 0 else (None,)
        for a in workers:
            if a is not None:
                p = staff[a]
                if (
                    o["product"] not in p["skills"]
                    or p["region"] != o["region"]
                    or p["minutes"] < o["minutes"]
                ):
                    continue
            value = o["gain"]
            if i in previous:
                if previous[i][0] != j:
                    value -= switch
                elif previous[i][1] != a:
                    value -= move
            choices.append((value, c, a, o["minutes"], o["reserve"]))

    base = 0
    groups = []
    for i, choices in options.items():
        skip = -lose if i in previous else 0
        # Any action no better than omission consumes only nonnegative resources.
        better = [q for q in choices if q[0] > skip]
        if better:
            better.sort(key=lambda q: -q[0])
            groups.append((i, skip, better))
        else:
            base += skip
    groups.sort(key=lambda group: len(group[2]))
    limit = [0] * (len(groups) + 1)
    last = [-1] * len(staff)
    for t in reversed(range(len(groups))):
        i, _, choices = groups[t]
        limit[t] = limit[t + 1] + choices[0][0]
        if i in previous:
            a = previous[i][1]
            if a is not None:
                last[a] = max(last[a], t)

    left = [s["minutes"] for s in staff]
    channel = problem["capacity"].copy()
    best = base + sum(skip for _, skip, _ in groups)

    def visit(t, cash, value):
        nonlocal best
        if value + limit[t] <= best:
            return
        if t == len(groups):
            best = value
            return
        _, skip, choices = groups[t]
        identical = set()
        for score, k, a, m, b in choices:
            if cash < b or not channel[k]:
                continue
            if a is not None:
                if left[a] < m:
                    continue
                if last[a] < t:
                    # No later assignment can distinguish equivalent workers
                    # by a prior identity. Only skill, region and minutes matter.
                    sig = (score, k, m, b, staff[a]["region"], tuple(staff[a]["skills"]), left[a])
                    if sig in identical:
                        continue
                    identical.add(sig)
                left[a] -= m
            channel[k] -= 1
            visit(t + 1, cash - b, value + score)
            channel[k] += 1
            if a is not None:
                left[a] += m
        visit(t + 1, cash, value + skip)

    visit(0, problem["budget"], base)
    return best
