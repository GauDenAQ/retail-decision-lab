"""Stress test only. Optional orders, every in-scope payment genuine."""
from itertools import permutations
from random import Random
import json
from .stream import NOTICE


def core(orders, payments, *, verified_scope=False):
    """Map payment ranks to order ranks. Caller supplies one homogeneous key.
    Use only after closing the window and excluding split/refund/conflict records.
    """
    if not verified_scope:
        return {}
    if any(a > b for seq in (orders, payments) for a, b in zip(seq, seq[1:])):
        raise ValueError("expected chronological order")
    earliest, latest = [], [0]*len(payments)
    j = 0
    for t in payments:
        while j < len(orders) and orders[j]+15 < t:
            j += 1
        if j == len(orders) or orders[j] > t:
            return {}
        earliest.append(j)
        j += 1
    j = len(orders)-1
    for i in reversed(range(len(payments))):
        t = payments[i]
        while j >= 0 and orders[j] > t:
            j -= 1
        if j < 0 or orders[j]+15 < t:
            return {}
        latest[i] = j
        j -= 1
    chosen = {}
    for i, j in enumerate(earliest):
        if latest[i] != j:
            continue
        # A fixed rank can still participate in a crossing.
        if i and orders[j] <= payments[i-1] and payments[i] <= orders[latest[i-1]]+15:
            continue
        if (i+1 < len(payments) and orders[earliest[i+1]] <= payments[i]
                and payments[i+1] <= orders[j]+15):
            continue
        chosen[i] = j
    return chosen


def peel(os, ps, repeat):
    """A payment with one remaining order is forced if all payments are genuine."""
    active = {i: {j for j, t in enumerate(os) if t <= p <= t+15} for i, p in enumerate(ps)}
    pairs = {}
    while active:
        hits = {i: next(iter(s)) for i, s in active.items() if len(s) == 1}
        if not hits:
            break
        pairs.update(hits)
        if not repeat:
            break
        active = {i: s-set(hits.values()) for i, s in active.items() if i not in hits}
    return pairs


def oracle(os, ps):
    feasible = [{(i, j) for i, j in enumerate(a)}
                for a in permutations(range(len(os)), len(ps))
                if all(os[j] <= ps[i] <= os[j]+15 for i, j in enumerate(a))]
    return dict(set.intersection(*feasible)) if feasible else {}


def stress():
    """Non-inferential mechanism test, not additional weeks in study A."""
    out = {}
    for span in (15, 45, 180):
        r = Random(288100+span)
        totals = dict(batches=0, underpaid=0, orders=0, payments=0,
                      closed_only=0, direct=0, peeling=0, sorted_core=0,
                      rank_only=0, rank_wrong=0, counterexample=None)
        for _ in range(10000):
            os = sorted(r.randrange(span) for _ in range(r.randint(2, 18)))
            obs = [(t+r.randrange(16), r.random(), j)
                   for j, t in enumerate(os) if r.random() < .8]
            obs.sort()
            ps = [p for p, _, _ in obs]
            truth = {i: j for i, (_, _, j) in enumerate(obs)}
            totals["batches"] += 1
            totals["orders"] += len(os)
            totals["payments"] += len(ps)
            totals["underpaid"] += int(len(ps) < len(os))
            fixed = core(os, ps, verified_scope=True)
            one = peel(os, ps, False)
            many = peel(os, ps, True)
            if not one.items() <= many.items() <= fixed.items() <= truth.items():
                raise ValueError("wrong forced pair")
            if len(ps) == len(os):
                totals["closed_only"] += len(fixed)
                totals["rank_only"] += len(ps)
                totals["rank_wrong"] += sum(i != j for i, j in truth.items())
            totals["direct"] += len(one)
            totals["peeling"] += len(many)
            totals["sorted_core"] += len(fixed)
            if len(many) < len(fixed) and totals["counterexample"] is None:
                totals["counterexample"] = [os, ps, sorted(many.items()), sorted(fixed.items())]
        out[str(span)] = totals
    return {"notice": NOTICE, "groups": out}


if __name__ == "__main__":
    print(json.dumps(stress(), ensure_ascii=False, indent=2))
