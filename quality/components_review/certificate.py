"""Solver-free verification of secondary integer bounds for small mixed campaigns."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations, product
import json
from math import lcm

from .oracle import capacities, ledger, menus, need, payoff, usage

SCALE = 10**9
MAX_LP = 512
MAX_DEPTH = 80


def stamp(value):
    raw = json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    return sha256(raw.encode()).hexdigest()


def patterns(worker):
    """Find a valid weighted slot count from all possible skill/load patterns."""
    minutes = worker["minutes"]
    lengths = [12 + 4 * k for k in worker["skills"]]
    lengths = [d for d in lengths if d <= minutes]
    counts = {d: minutes // d for d in lengths}
    multiple = lcm(*counts.values())
    weights = {d: multiple // cnt for d, cnt in counts.items()}
    capacity = max(
        sum(weights[d] * z for d, z in zip(lengths, pattern, strict=True))
        for pattern in product(*(range(cnt + 1) for cnt in counts.values()))
        if sum(d * z for d, z in zip(lengths, pattern, strict=True)) <= minutes
    )
    return capacity, weights


@dataclass(frozen=True)
class System:
    capacity: tuple
    options: tuple
    client: tuple
    pair: tuple
    reward: tuple
    requirements: tuple


def individual_cuts(p, pairs):
    """Cardinality constraints specific to the two shift templates in mixed().

    One short job can be lucky in a fractional blend of different worker-day
    patterns. Write constraints for each named job and for each named pair.
    The time assumptions are checked before adding any inequality.
    """
    for worker, staff in enumerate(p["staff"]):
        durations = {
            k: p["offers"][a[0]]["minutes"]
            for k, a in enumerate(pairs)
            if a is not None and a[1] == worker
        }
        short = [k for k, d in durations.items() if d == 12]
        lengthy = [k for k, d in durations.items() if d > 12]
        if not short or not lengthy:
            continue
        if staff["minutes"] == 29 and set(durations.values()) == {12, 20}:
            # A 20-minute call excludes every 12-minute call in a 29-minute day.
            for k in short:
                yield 1, dict.fromkeys([k, *lengthy], 1)
        if staff["minutes"] == 37 and set(durations.values()) == {12, 16}:
            # A 16-minute call allows at most one additional 12-minute call.
            for k in lengthy:
                yield 3, {**dict.fromkeys(short, 1), k: 2}
            # Three jobs can all be selected only if all three are short.
            for j, k in combinations(short, 2):
                yield 2, dict.fromkeys([j, k, *lengthy], 1)


def matrix(p):
    """One column per feasible client action, including one explicit skip."""
    cuts = [patterns(worker) for worker in p["staff"]]
    cap = (*capacities(p), *(c for c, _ in cuts))
    options, clients, pairs, benefits, weights = [], [], [], [], []
    for i, group in enumerate(menus(p)):
        menu = []
        for a in group:
            extra = [0] * len(cuts)
            if a is not None and a[1] is not None:
                j, worker = a
                extra[worker] = cuts[worker][1][p["offers"][j]["minutes"]]
            menu.append(len(benefits))
            benefits.append(payoff(p, i, a))
            weights.append((*usage(p, a), *extra))
            pairs.append(a)
            clients.append(i)
        options.append(tuple(menu))
    indiv = list(individual_cuts(p, pairs))
    cap = (*cap, *(rhs for rhs, _ in indiv))
    weights = [(*w, *(col.get(k, 0) for _, col in indiv)) for k, w in enumerate(weights)]
    return System(
        cap, tuple(options), tuple(clients), tuple(pairs), tuple(benefits), tuple(weights)
    )


def split(model, domain, k):
    need(type(k) is int and 0 <= k < len(model.pair) and model.pair[k] is not None, "Invalid split")
    i = model.client[k]
    need(k in domain[i] and len(domain[i]) > 1, "Empty or redundant split")
    other = tuple(a for a in domain[i] if a != k)
    return (domain[:i] + ((k,),) + domain[i + 1 :], domain[:i] + (other,) + domain[i + 1 :])


def exceeding(model, domain):
    """Every unfixed menu may skip, but committed calls alone can exceed a quota."""
    used = [0] * len(model.capacity)
    for group in domain:
        if len(group) == 1:
            for h, need_h in enumerate(model.requirements[group[0]]):
                used[h] += need_h
    return any(a > b for a, b in zip(used, model.capacity, strict=True))


def upper(model, domain, prices):
    need(
        type(prices) is list
        and len(prices) == len(model.capacity)
        and all(type(q) is int and 0 <= q <= 10**22 for q in prices),
        "Invalid prices",
    )
    positive = [(i, q) for i, q in enumerate(prices) if q]

    def reduced(k):
        return SCALE * model.reward[k] - sum(model.requirements[k][i] * q for i, q in positive)

    total = sum(model.capacity[i] * q for i, q in positive)
    for menu in domain:
        total += max(reduced(k) for k in menu)
    return total // SCALE


def verify(p, record):
    need(
        type(record) is dict and set(record) == {"problem", "rows", "score", "upper", "tree"},
        "Unknown evidence schema",
    )
    need(record["problem"] == stamp(p), "Unexpected input")
    for key in ("score", "upper"):
        need(type(record[key]) is int, "Bound or score must be integer")
    need(ledger(p, record["rows"]) == record["score"], "Wrong primal")
    bound, count = tree_bound(matrix(p), record["tree"])
    need(bound == record["upper"] and bound >= record["score"], "Incorrect secondary bound")
    return dict(score=record["score"], upper=bound, exact=record["score"] == bound, nodes=count)


def tree_bound(model, tree):
    count = 0

    def visit(node, domain, depth):
        nonlocal count
        count += 1
        need(count <= 2 * MAX_LP + 1 and depth <= MAX_DEPTH, "Too many tree nodes")
        need(type(node) is dict, "Invalid node")
        if not node:
            need(exceeding(model, domain), "False infeasibility")
            return None
        if set(node) == {"prices"}:
            return upper(model, domain, node["prices"])
        need(set(node) == {"k", "include", "exclude"}, "Missing or ambiguous branch")
        left, right = split(model, domain, node["k"])
        a = visit(node["include"], left, depth + 1)
        b = visit(node["exclude"], right, depth + 1)
        return max((v for v in (a, b) if v is not None), default=None)

    bound = visit(tree, model.options, 0)
    need(bound is not None, "Missing feasible root")
    return bound, count
