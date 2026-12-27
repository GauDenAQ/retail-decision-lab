"""Integer-only reduction on a valid dispatch snapshot, with explicit omission."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import lcm
from typing import NamedTuple

from .limits import MAX_DOMAINS, Stop


class Action(NamedTuple):
    pair: tuple | None
    value: int
    use: tuple


@dataclass
class System:
    caps: tuple
    groups: tuple
    options: list
    owner: list
    fixed: tuple
    constant: int


def need(test, message):
    if not test:
        raise ValueError(message)


def dot(use, prices):
    return sum(amount * prices[k] for k, amount in use)


def filter_actions(p, original, proof, upper, floor, meter):
    """Stream at most one client's full menu. Never build the dense pair matrix."""
    staff, offers = p["staff"], p["offers"]
    previous = {offers[j]["client"]: (j, a) for j, a in p["prior"]}
    initial = {offers[j]["client"]: (j, a) for j, a in original["rows"]}
    blocked = set(p["blocked"])
    cancel, replace, move = p["penalties"]
    pool = {(r, k): [] for r in range(4) for k in range(3)}
    for w, person in enumerate(staff):
        for k in person["skills"]:
            if person["minutes"] >= 12 + 4 * k:
                pool[person["region"], k].append(w)
    caps = [p["budget"], *p["capacity"], *(s["minutes"] for s in staff)]
    price = [proof["budget"], *proof["capacity"], *proof["staff"]]
    unit = 10**6
    raw = sum(h * q for h, q in zip(caps, price, strict=True))
    by_client = [[] for _ in range(p["n"])]
    for j, o in enumerate(offers):
        if p["capacity"][o["channel"]] and o["reserve"] <= caps[0]:
            by_client[o["client"]].append(j)
    temporary = (upper - floor) * unit - 1
    groups = []
    for i, ids in enumerate(by_client):
        if i % 256 == 0:
            meter.tick()
        if i in blocked:
            continue
        old = previous.get(i)
        skip = 0 if old is None else -cancel
        menu = [Action(None, skip, ())]
        for j in ids:
            o = offers[j]
            c, b = o["channel"], o["reserve"]
            for w in pool[o["region"], o["product"]] if c == 0 else (None,):
                value = o["gain"]
                if old and old != (j, w):
                    value -= move if old[0] == j else replace
                # Omitting a non-improving action never consumes more resources.
                if value <= skip:
                    continue
                use = (() if not b else ((0, b),)) + ((1 + c, 1),)
                if w is not None:
                    use += ((4 + w, o["minutes"]),)
                menu.append(Action((j, w), value, use))
        margins = [unit * a.value - dot(a.use, price) for a in menu]
        top = max(margins)
        raw += top
        kept = [(top - m, a) for a, m in zip(menu, margins, strict=True) if top - m <= temporary]
        if meter.expanded + len(kept) > meter.limits.actions:
            raise Stop("actions")
        meter.expanded += len(kept)
        # Stable preference only within a tie after resource projection.
        kept.sort(key=lambda z: z[1].pair != initial.get(i))
        groups.append(kept)
    need(raw // unit == upper, "Independent first price audit disagrees")
    gap = raw - unit * (floor + 1)
    return [[a for loss, a in m if loss <= gap] for m in groups], caps


def slot_bound(minutes, skills):
    """A redundant integer knapsack inequality may cut fractional worker loads."""
    lengths = [12 + 4 * k for k in skills if 12 + 4 * k <= minutes]
    counts = [minutes // d for d in lengths]
    multiple = lcm(*counts)
    weights = {d: multiple // k for d, k in zip(lengths, counts, strict=True)}
    capacity = max(
        sum(weights[d] * n for d, n in zip(lengths, z, strict=True))
        for z in product(*(range(k + 1) for k in counts))
        if sum(d * n for d, n in zip(lengths, z, strict=True)) <= minutes
    )
    return capacity, weights


def reduce(p, original, priced, floor, meter):
    """Return None if no strictly better schedule can survive the reduction."""
    groups, caps = filter_actions(p, original, priced["proof"], priced["ceiling"], floor, meter)
    active = set(range(len(caps)))
    fixed, constant, scans = [], 0, 0
    while True:
        meter.tick()
        scans += sum(map(len, groups))
        if scans > MAX_DOMAINS:
            raise Stop("propagation")
        large = [0] * len(caps)
        for menu in groups:
            high = {}
            for action in menu:
                for k, v in action.use:
                    high[k] = max(v, high.get(k, 0))
            for k, v in high.items():
                large[k] += v
        active = {k for k in active if large[k] > caps[k]}
        fresh = []
        for menu in groups:
            distinct = {}
            for action in menu:
                key = tuple((k, v) for k, v in action.use if k in active)
                if any(v > caps[k] for k, v in key):
                    continue
                if key not in distinct or distinct[key].value < action.value:
                    distinct[key] = Action(action.pair, action.value, key)
            if not distinct:
                return None
            if len(distinct) == 1:
                chosen = next(iter(distinct.values()))
                constant += chosen.value
                if chosen.pair is not None:
                    fixed.append(chosen.pair)
                for k, v in chosen.use:
                    caps[k] -= v
            else:
                fresh.append(list(distinct.values()))
        if len(fresh) == len(groups):
            # Binary menus with a zero-usage alternative. At most k clients
            # can use each identical nonzero footprint. By exchanging the
            # two endpoints we may retain only the top k positive lifts.
            classes = {}
            for idx, menu in enumerate(fresh):
                if len(menu) != 2:
                    continue
                free, paid = sorted(menu, key=lambda a: len(a.use))
                if not free.use and paid.use:
                    classes.setdefault(paid.use, []).append((free.value - paid.value, idx, free))
            again = False
            for use, entries in classes.items():
                count = min(caps[k] // v for k, v in use)
                for j, (loss, idx, free) in enumerate(sorted(entries)):
                    if j >= count or loss >= 0:
                        fresh[idx] = [free]
                        again = True
            if not again:
                groups = fresh
                break
        groups = fresh
    axes = sorted(active)
    limits = [caps[k] for k in axes]
    remap = {k: j for j, k in enumerate(axes)}
    cuts = {}
    for k in axes:
        if k >= 4:
            bound, weights = slot_bound(caps[k], p["staff"][k - 4]["skills"])
            cuts[k] = len(limits), weights
            limits.append(bound)
    domains, columns, owner = [], [], []
    for i, menu in enumerate(groups):
        domains.append(tuple(range(len(columns), len(columns) + len(menu))))
        for pair, value, resources in menu:
            use = [(remap[k], v) for k, v in resources]
            for k, v in resources:
                if k in cuts:
                    h, w = cuts[k]
                    use.append((h, w[v]))
            columns.append(Action(pair, value, tuple(use)))
            owner.append(i)
    if len(limits) > 8:
        _lift(limits, columns, remap)
    return System(tuple(limits), tuple(domains), columns, owner, tuple(fixed), constant)


def _lift(limits, columns, remap):
    """General local covers for indivisible calls. Skip costly expansions."""
    workers = {h: [] for k, h in remap.items() if k >= 4}
    for idx, option in enumerate(columns):
        for h, demand in option.use:
            if h in workers:
                workers[h].append((demand, idx))
    cuts, entries = 0, 0
    for h, calls in workers.items():
        if len(calls) > 64 or len({d for d, _ in calls}) <= 1:
            continue
        cap = limits[h]
        shortest = min(d for d, _ in calls)
        short = [k for d, k in calls if d == shortest]
        long = [(d, k) for d, k in calls if d > shortest]
        size = cap // shortest
        # Even one longer call plus t named shortest calls cannot fit.
        t = (cap - min(d for d, _ in long)) // shortest + 1
        rows = []
        if 1 <= t <= 2 and t <= len(short):
            rows.extend((t, [(k, 1) for k in names] + [(k, 1) for _, k in long])
                        for names in combinations(short, t))
        # A specific longer call leaves at most floor((cap-d)/shortest)
        # shortest calls. Use a larger coefficient on that single column.
        for d, k in long:
            weight = size - (cap - d) // shortest
            if weight > 1 and weight + len(short) > size:
                rows.append((size, [(k, weight), *((j, 1) for j in short)]))
        for rhs, terms in rows:
            if cuts == 768 or entries + len(terms) > 30_000:
                return
            h_new = len(limits)
            limits.append(rhs)
            for k, demand in terms:
                old = columns[k]
                columns[k] = Action(old.pair, old.value, old.use + ((h_new, demand),))
            cuts += 1
            entries += len(terms)


def branch(m, domains, k, include):
    need(type(k) is int and 0 <= k < len(m.options), "Invalid branch key")
    i = m.owner[k]
    options = domains[i]
    need(k in options and len(options) >= 2, "Empty or redundant split")
    replacement = (k,) if include else tuple(j for j in options if j != k)
    return domains[:i] + (replacement,) + domains[i + 1:]


def mandatory_excess(m, domains):
    # Omitting lower bounds on free menus only weakens this obstruction.
    rem = list(m.caps)
    for menu in domains:
        if len(menu) == 1:
            for k, amount in m.options[menu[0]].use:
                rem[k] -= amount
    return min(rem, default=0) < 0
