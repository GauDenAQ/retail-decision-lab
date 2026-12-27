"""Exact target filtering and resource projection for the six open cases.

All selected alternatives are explicit. The filter only removes choices that
cannot belong to any schedule strictly improving the submitted incumbent.
"""

from dataclasses import dataclass
from typing import NamedTuple

from ..certificate import System, patterns
from ..oracle import capacities, need

D = 10**6


class Option(NamedTuple):
    pair: tuple | None
    benefit: int
    use: tuple


@dataclass
class Reduced:
    model: System
    fixed: tuple
    constant: int
    retained: int
    active: tuple


def filtered(p, x):
    proof = x["proof"]
    price = [proof["budget"], *proof["capacity"], *proof["staff"]]
    offered = p["offers"]
    old = {offered[j]["client"]: (j, a) for j, a in p["prior"]}
    lost = set(p["blocked"])
    cancel, rebook, move = p["penalties"]
    groups = [
        [Option(None, -cancel if i in old and i not in lost else 0, ())] for i in range(p["n"])
    ]
    team = {(r, k): [] for r in range(4) for k in range(3)}
    for a, w in enumerate(p["staff"]):
        for k in w["skills"]:
            if 12 + 4 * k <= w["minutes"]:
                team[w["region"], k].append(a)
    for j, o in enumerate(offered):
        i, c, k, r, b = (o[t] for t in ("client", "channel", "product", "region", "reserve"))
        if i in lost or not p["capacity"][c] or b > p["budget"]:
            continue
        for a in team[r, k] if c == 0 else [None]:
            gain = o["gain"]
            if i in old and old[i] != (j, a):
                gain -= move if old[i][0] == j else rebook
            needs = [(c + 1, 1)]
            if b:
                needs.append((0, b))
            if a is not None:
                needs.append((4 + a, 12 + 4 * k))
            groups[i].append(Option((j, a), gain, tuple(needs)))
    reduced = [
        [D * z.benefit - sum(price[k] * v for k, v in z.use) for z in menu] for menu in groups
    ]
    high = [max(values) for values in reduced]
    raw = sum(high) + sum(limit * q for limit, q in zip(capacities(p), price, strict=True))
    need(raw // D == x["ceiling"], "Dual envelope")
    margin = raw - (x["score"] + 1) * D
    return [
        [z for z, net in zip(menu, values, strict=True) if best - net <= margin]
        for menu, values, best in zip(groups, reduced, high, strict=True)
    ]


def reduce(p, x):
    groups = filtered(p, x)
    retained = sum(map(len, groups))
    caps = list(capacities(p))
    remaining = set(range(len(caps)))
    fixed = []
    score = 0
    while True:
        # Reduce only on the retained coordinates. Once a limit is loose under
        # every joint assignment, it stays loose for any subset of this domain.
        large = [0] * len(caps)
        for group in groups:
            high = {}
            for z in group:
                for k, v in z.use:
                    high[k] = max(v, high.get(k, 0))
            for k, v in high.items():
                large[k] += v
        remaining = {k for k in remaining if large[k] > caps[k]}
        fresh = []
        for group in groups:
            by_use = {}
            for z in group:
                use = tuple((k, v) for k, v in z.use if k in remaining)
                if any(v > caps[k] for k, v in use):
                    continue
                if use not in by_use or z.benefit > by_use[use].benefit:
                    by_use[use] = Option(z.pair, z.benefit, use)
            if not by_use:
                return None
            if len(by_use) == 1:
                chosen = next(iter(by_use.values()))
                for k, v in chosen.use:
                    caps[k] -= v
                if chosen.pair is not None:
                    fixed.append(chosen.pair)
                score += chosen.benefit
            else:
                fresh.append(list(by_use.values()))
        if len(fresh) == len(groups):
            groups = fresh
            break
        groups = fresh
    keys = tuple(sorted(remaining))
    seats = {k: patterns(dict(p["staff"][k - 4], minutes=caps[k])) for k in keys if k >= 4}
    limits = tuple(caps[k] for k in keys) + tuple(maximum for maximum, _ in seats.values())
    options, clients, pairs, rewards, loads = [], [], [], [], []
    for i, group in enumerate(groups):
        options.append(tuple(range(len(pairs), len(pairs) + len(group))))
        for z in group:
            clients.append(i)
            pairs.append(z.pair)
            rewards.append(z.benefit)
            used = dict(z.use)
            schedule = tuple(used.get(k, 0) for k in keys)
            quotas = tuple(w[used[k]] if k in used else 0 for k, (_, w) in seats.items())
            loads.append(schedule + quotas)
    system = System(
        limits, tuple(options), tuple(clients), tuple(pairs), tuple(rewards), tuple(loads)
    )
    return Reduced(system, tuple(fixed), score, retained, keys)
