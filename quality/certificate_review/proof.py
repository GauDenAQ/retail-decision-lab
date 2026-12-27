"""Independent integer proof. Explicit resource tuples and actual scores, no packed keys."""

from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict

from . import NOTICE, VERSION
from .contract import PUBLIC, check, integer, keys, same, stamp, vector
from .residual import compact

LOCAL = 10**9


def partial(groups, caps, slack, stats):
    """Enumerate half of the customers. Keep the highest actual scaled score per point."""
    states = {(0,) * len(caps): (0, 0)}
    for group in groups:
        nxt = {}
        for loss, use, val in group:
            for key, (profit, cost) in states.items():
                if cost + loss > slack:
                    continue
                x = tuple(a + b for a, b in zip(use, key))
                if any(a > b for a, b in zip(x, caps)):
                    continue
                y = val + profit
                if x not in nxt or y > nxt[x][0]:
                    check(len(nxt) < 650000 or x in nxt, "review state cap")
                    nxt[x] = y, cost + loss
        states = nxt
        stats["peak_states"] = max(stats.get("peak_states", 0), len(nxt))
    return states


def excludes(menus, caps, prices, offset, target, raw, stats):
    """Relax zero-price rows, then compare profits of the two sides on the original scale.

    Each menu maps a resource vector to the best customer profit on that vector. Ignore
    options that alone consume more than the entire dual slack. A remaining singleton
    is unavoidable if the target can be met. The other menus are split by loss rank.
    """
    slack = raw - target
    if slack < 0:
        return True
    terms = []
    remaining = list(caps)
    control = offset + sum(q * h for q, h in zip(prices, caps, strict=True))
    for menu in menus:
        margin = {u: v - sum(x*q for x, q in zip(u, prices, strict=True)) for u, v in menu.items()}
        high = max(margin.values())
        control += high
        live = sorted((high - m, u, menu[u]) for u, m in margin.items() if high - m <= slack)
        if len(live) > 1:
            terms.append(live)
        else:
            _, use, value = live[0]
            offset += value
            for j, x in enumerate(use):
                remaining[j] -= x
    check(control == raw, "price identity")
    if min(remaining, default=0) < 0:
        return True
    if not terms:
        return offset < target
    check(prices, "no priced resource")
    terms.sort(key=lambda group: group[1][0])
    left = partial(reversed(terms[::2]), remaining, slack, stats)
    right = partial(reversed(terms[1::2]), remaining, slack, stats)
    if len(left) > len(right):
        left, right = right, left
    # First axis is budget when present. All other capacities are kept separately.
    # No mixed-radix encoding, GCD rounding, enumeration of unused units or float arithmetic.
    buckets = defaultdict(list)
    for u, (profit, _) in left.items():
        buckets[u[1:]].append((u[0], profit))
    del left
    index = {}
    for suffix, points in buckets.items():
        items = sorted(points)
        keys, values = [], []
        for x, profit in items:
            if not values or profit > values[-1]:
                keys.append(x)
                values.append(profit)
        index[suffix] = keys, values
    del buckets
    compatible = {}
    checks = 0
    for u, (profit, _) in right.items():
        rest = u[1:]
        if rest not in compatible:
            compatible[rest] = [pair for key, pair in index.items()
                                if all(a+b <= c for a, b, c in zip(key, rest, remaining[1:]))]
        checks += len(compatible[rest])
        check(checks <= 12_000_000, "review pair cap")
        for keys, values in compatible[rest]:
            i = bisect_right(keys, remaining[0] - u[0]) - 1
            if i >= 0 and offset + profit + values[i] >= target:
                return False
    stats["queries"] = stats.get("queries", 0) + checks
    return True


def screen(book, q, score, stats):
    """Retain exact budget and channel caps. Charge worker prices and relax worker minutes."""
    def groups():
        for _, menu in book.menus():
            best = {}
            for _, _, gain, vector in menu:
                qty = [0] * 4
                value = gain * PUBLIC
                for k, use in vector:
                    if k < 4:
                        qty[k] = use
                    else:
                        value -= use * q[k]
                if not any(qty) or value > menu[0][2] * PUBLIC:
                    key = tuple(qty)
                    best[key] = max(value, best.get(key, value))
            yield best

    staff = sum(v * h for v, h in zip(q[4:], book.limits[4:], strict=True))
    return excludes(groups(), book.limits[:4], q[:4], staff, (score+1)*PUBLIC, book.root(q), stats)


def tree(m, node, domains, ceiling, floor, stats, depth=0):
    stats["nodes"] = stats.get("nodes", 0) + 1
    check(stats["nodes"] <= 127 and depth <= 24 and type(node) is dict, "tree limit")
    if "infeasible" in node:
        same(node, {"infeasible": True}, "infeasible format")
        used = [0] * len(m.caps)
        for menu in domains:
            if len(menu) == 1:
                for k, amount in m.resources[menu[0]].items():
                    used[k] += amount
        check(any(u > cap for u, cap in zip(used, m.caps)), "false infeasibility")
        return floor

    q = node.get("prices")
    vector(q, len(m.caps), 10**22)
    stats["local_prices"] = stats.get("local_prices", 0) + len(q)
    costs = [a * LOCAL - sum(q[k] * x for k, x in b.items()) for a, b in zip(m.values, m.resources)]
    public = m.offset * LOCAL + sum(v * cap for v, cap in zip(q, m.caps))
    raw = public + sum(max(costs[j] for j in menu) for menu in domains)
    bound = min(ceiling, raw // LOCAL)
    if "exclude_above" in node:
        keys(node, "prices exclude_above")
        goal = node["exclude_above"]
        integer(goal, floor, bound - 1)
        axes = [i for i, price in enumerate(q) if price]
        def project():
            for menu in domains:
                group = {}
                for j in menu:
                    x = tuple(m.resources[j].get(axis, 0) for axis in axes)
                    gain = m.values[j] * LOCAL
                    group[x] = max(group.get(x, gain), gain)
                yield group

        check(excludes(project(), [m.caps[i] for i in axes], [q[i] for i in axes],
                       m.offset * LOCAL, (goal + 1) * LOCAL, raw, stats), "unsupported exclusion")
        stats["projections"] = stats.get("projections", 0) + 1
        return goal
    if "key" in node:
        keys(node, "prices key yes no")
        col = node["key"]
        integer(col, 0, len(m.values)-1)
        owner, = [pos for pos, menu in enumerate(domains) if col in menu]
        menu = domains[owner]
        check(len(menu) > 1 and len({m.owner[j] for j in menu}) == 1, "redundant branch")
        hi = floor
        for name, branch in (("yes", [col]), ("no", [j for j in menu if j != col])):
            changed = domains.copy()
            changed[owner] = branch
            hi = max(hi, tree(m, node[name], changed, bound, floor, stats, depth+1))
        return hi
    keys(node, "prices")
    return max(floor, bound)


def dynamic(m):
    """Exact suffix-by-suffix values in residual capacity space, for archived DP proofs only."""
    states = {tuple(m.caps): m.offset}
    for choices in m.domains:
        following = {}
        for rest, value in states.items():
            for j in choices:
                x = list(rest)
                for k, amount in m.resources[j].items():
                    x[k] -= amount
                if min(x, default=0) < 0:
                    continue
                key = tuple(x)
                score = value + m.values[j]
                following[key] = max(following.get(key, score), score)
                check(len(following) <= 4096, "review DP cap")
        states = following
    return max(states.values(), default=None)


def validate(book, submitted, record, stats, allow_screen=False):
    keys(record, "version disclaimer original proposal problem_sha256 proof summary actions")
    check((record["version"], record["disclaimer"]) == (VERSION, NOTICE), "version")
    check(stamp(book.p) == record["problem_sha256"], "problem identity")
    same(submitted, record["original"], "different submission")
    initial = book.plan(submitted)
    lo = initial[0]["score"]
    proof = record["proof"]
    method = proof["method"]
    proposal = record["proposal"]
    if proposal is not None:
        check(type(proposal) is dict and proposal.get("strategy") == "offline", "proposal identity")
        chosen = book.plan(proposal)
        check(chosen[0]["score"] > lo, "non-improvement")
    else:
        chosen = initial
    if method == "screen" and allow_screen:
        keys(proof, "method")
        check(proposal is None and screen(book, initial[2], lo, stats), "unproved screen")
        upper = lo
    else:
        check(method in ("tree", "price", "dp", "forced"), "outside the audited methods")
        keys(proof, "method floor prices tree" if method == "tree" else "method floor prices")
        q = book.prices(proof["prices"])
        floor, best = proof["floor"], chosen[0]["score"]
        integer(floor, lo, best)
        ceiling = book.root(q) // PUBLIC
        check(best <= ceiling <= initial[1], "root bound")
        check(proposal is None or q == chosen[2], "proposal prices")
        if method == "price":
            upper = ceiling
        else:
            m = compact(book, initial[3], q, floor)
            if method == "forced":
                check(m is None or not m.domains, "not forced")
                upper = floor if m is None else max(floor, min(ceiling, m.offset))
            else:
                check(m is not None and m.domains, "empty residual")
                stats.update(group_count=len(m.domains), column_count=len(m.values), dimensions=len(m.caps),
                             slots=sum(k == "slot" for k, _ in m.axes),
                             named=sum(k == "cover" for k, _ in m.axes))
                if method == "dp":
                    optimum = dynamic(m)
                    upper = floor if optimum is None else max(floor, min(ceiling, optimum))
                else:
                    upper = tree(m, proof["tree"], m.domains, ceiling, floor, stats)
    summary, actions = book.report(initial, chosen, upper)
    same(record["actions"], actions, "changed action log")
    same(record["summary"], summary, "changed bound, status or score")
    return summary

