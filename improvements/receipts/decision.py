"""Decision layer. Labels are available to fit() only."""
from collections import Counter, defaultdict
from typing import NamedTuple
import numpy as np
from scipy.optimize import linear_sum_assignment

from .stream import Batch, Event, batches

METHODS = ("ref", "near", "cost", "single", "forced")


class Pick(NamedTuple):
    order: int
    pay: int
    reason: str
    risk_ppm: int = -1


def eligible(o, p):
    return (p.kind == "pay" and o.kind == "order" and o.shop == p.shop
            and o.currency == p.currency and o.amount == p.amount
            and 0 <= p.at-o.at <= 15)


def partition(batch):
    """Reserve consistent, explicit references. Quarantine conflicts."""
    tagged = defaultdict(list)
    unknown = []
    for p in batch.credits:
        if p.ref:
            tagged[p.ref].append(p)
        elif p.kind == "pay":
            unknown.append(p)
        else:
            return None
    anchors, free = [], []
    for o in batch.orders:
        parts = tagged.pop(o.id, [])
        if not parts:
            free.append(o)
        elif len(parts) == 1 and eligible(o, parts[0]):
            anchors.append(Pick(o.id, parts[0].id, "ref", 0))
        elif (len(parts) == 2 and sum(x.amount for x in parts) == o.amount and
              all(x.kind == "part" and x.shop == o.shop and x.currency == o.currency
                  and 0 <= x.at-o.at <= 15 for x in parts)):
            anchors.append(Pick(o.id, 0, "split"))
        else:
            return None
    if tagged:
        return None
    return anchors, free, unknown


def features(orders, pays):
    edges = {(i, j): p.at-o.at for i, o in enumerate(orders)
             for j, p in enumerate(pays) if eligible(o, p)}
    left = Counter(i for i, j in edges)
    right = Counter(j for i, j in edges)
    return {ij: (lag//4, int(orders[ij[0]].amount > 50000),
                 min(left[ij[0]], 2), min(right[ij[1]], 2))
            for ij, lag in edges.items()}


def fit(weeks):
    counts, errors = Counter(), Counter()
    for events, labels in weeks:
        for batch in batches(events):
            if not batch.orders:
                continue
            _, orders, pays = partition(batch)
            if not orders:
                continue
            for (i, j), cell in features(orders, pays).items():
                counts[cell] += 1
                errors[cell] += int(labels[pays[j].id] != orders[i].id)
    return {k: round((errors[k]+1)*1_000_000/(n+2)) for k, n in counts.items()}


def objective(n, m, risks, excluded=None):
    # Minimise micro-minutes. Every row also has its own manual alternative.
    matrix = np.full((n, m+n), 10**12, dtype=np.int64)
    for (i, j), ppm in risks.items():
        if (i, j) != excluded:
            matrix[i, j] = 250000 + 20*ppm
    for i in range(n):
        matrix[i, m+i] = 2000000
    rows, cols = linear_sum_assignment(matrix)
    return int(matrix[rows, cols].sum()), {(int(i), int(j)) for i, j in zip(rows, cols) if j < m}


def economical(n, m, risks, margin):
    if n == m == 1:
        return {(0, 0)} if 1750000-20*risks.get((0, 0), 1000000) > margin else set()
    val, best = objective(n, m, risks)
    return {edge for edge in best if objective(n, m, risks, edge)[0]-val > margin}


def nearest(orders, pays):
    def unique(distances):
        if not distances:
            return None
        value = min(x for x, _ in distances)
        hits = [j for x, j in distances if x == value]
        return hits[0] if len(hits) == 1 else None
    a, b = defaultdict(list), defaultdict(list)
    for i, o in enumerate(orders):
        for j, p in enumerate(pays):
            if eligible(o, p):
                a[i].append((p.at-o.at, j))
                b[j].append((p.at-o.at, i))
    return {(i, j) for i, d in a.items() if (j := unique(d)) is not None and unique(b[j]) == i}


def forced(orders: list[Event], pays: list[Event]):
    """Sorted single-key complete batches with a common 0..15 interval only."""
    if len(orders) != len(pays) or not orders:
        return set()
    if len({(x.shop, x.currency, x.amount) for x in orders+pays}) != 1:
        return set()
    for seq in (orders, pays):
        if any(a.at > b.at for a, b in zip(seq, seq[1:])):
            raise ValueError("sort first")
    if not all(eligible(o, p) for o, p in zip(orders, pays)):
        return set()
    movable = set()
    for i in range(1, len(orders)):
        if eligible(orders[i-1], pays[i]) and eligible(orders[i], pays[i-1]):
            movable.update((i-1, i))
    return {(i, i) for i in range(len(orders)) if i not in movable}


def propose(batch: Batch, model, margin, *, complete=False):
    """complete is an explicit simulation contract, off by default."""
    if any(x.seen > batch.at for x in batch.orders+batch.credits):
        raise ValueError("future observation")
    if not batch.orders:
        p, = batch.credits
        if p.kind != "refund":
            raise ValueError("unassigned credit")
        return {name: [Pick(p.id, 0, "refund")] for name in METHODS}
    parts = partition(batch)
    if not parts:
        return {name: [Pick(o.id, 0, "conflict") for o in batch.orders] for name in METHODS}
    anchors, os, ps = parts
    if not os:
        return dict.fromkeys(METHODS, anchors)
    if not complete or batch.at < max(x.at for x in batch.orders)+60:
        return {name: anchors+[Pick(o.id, 0, "unverified") for o in os] for name in METHODS}
    feats = features(os, ps)
    risks = {ij: model.get(k, 500000) for ij, k in feats.items()}
    left, right = (Counter(edge[i] for edge in feats) for i in (0, 1))
    choices = {
        "ref": set(),
        "near": nearest(os, ps),
        "cost": economical(len(os), len(ps), risks, margin),
        "single": {ij for ij in feats if left[ij[0]] == right[ij[1]] == 1},
        "forced": forced(os, ps),
    }
    out = {}
    for name, pairs in choices.items():
        picks = dict(pairs)
        out[name] = anchors + [
            Pick(o.id, ps[picks[i]].id, name, risks[i, picks[i]] if name == "cost" else -1)
            if i in picks else Pick(o.id, 0, "review") for i, o in enumerate(os)]
    return out
