"""Finite horizon planning with a common latent regime, observations and one-cycle carry."""

from itertools import product
from typing import NamedTuple

import numpy as np

from projects.P06 import model

from .ledger import prepare, transact
from .spec import (EMIT, FIXED, H, HISTORIES, OFF, PRIOR, TRANS, Noise,
                   from_rows, menu)

REPS = 2


class Table(NamedTuple):
    # odd[z,a] and even[previous_z, previous_a, z, a] in VND.
    odd: np.ndarray
    even: np.ndarray


def anchors(data):
    return {key: from_rows(func(data, {})["rows"]) for key, func in
            (("baseline", model.baseline), ("reference", model.best_flat), ("v1", model.solve))}


def ranks(n, offset=0):
    """Deterministic radical inverses; the planner does not receive a simulation seed."""
    primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    values = []
    for p in primes:
        x = np.arange(1+offset, n+1+offset)
        col, place = np.zeros(n), 1.
        while x.any():
            place /= p
            col += (x % p)*place
            x //= p
        values.append(np.floor(col*10000).astype(np.int64))
    return Noise(800+values[0]//25, 700+values[1]*600//10000, values[2],
                 np.stack(values[3:]))


def forecast(data, rules):
    n, size = len(data["base"]), len(rules)
    public = {k: np.tile(data[k], REPS) for k in ("base", "wallet", "interest")}
    m = n*REPS
    zero = np.zeros(m, dtype=bool)
    first, second = ranks(m), ranks(m, m)
    # Persistent individual component in both periods, cancellations at separate dates.
    second = Noise(second.demand, first.interest, second.round_bp, second.cancellations)
    prev = np.empty((3, size, m), dtype=np.int64)
    odd = np.empty((3, size))
    no_debt = np.empty_like(prev)
    diff = np.empty_like(prev)
    for z in range(3):
        before, after = prepare(public, z, first), prepare(public, z, second)
        for a, rule in enumerate(rules):
            payment, shift = transact(before, rule, zero, True)
            prev[z, a] = shift
            odd[z, a] = payment.sum()/REPS
            regular = transact(after, rule, zero, False)[0]
            repaid = transact(after, rule, ~zero, False)[0]
            no_debt[z, a] = regular
            diff[z, a] = repaid-regular
    # For each profile the incoming bill is binary. The two conditional values
    # therefore suffice to value every ordered pair of rules and market states.
    cross = prev.reshape(-1, m) @ diff.reshape(-1, m).T
    even = (cross.reshape(3, size, 3, size) + no_debt.sum(axis=2)[None, None, :, :])/REPS
    return Table(odd, even)


def optimize(table, costs, budget, *, allowed=None, observe=True, horizon=4,
             prior=PRIOR, transition=TRANS, emission=EMIT):
    """Solve the finite belief tree exactly for the supplied expected-profit tables."""
    costs = np.asarray(costs)
    size = len(costs)
    if (horizon not in (2, 4) or type(budget) is not int or not 0 <= budget <= 500
            or not size or costs.dtype.kind not in "iu" or costs[0] != 0 or np.any(costs < 0)
            or table.odd.shape != (len(prior), size)
            or table.even.shape != (len(prior), size, len(prior), size)
            or not np.isfinite(table.odd).all() or not np.isfinite(table.even).all()):
        raise ValueError("Bad DP dimensions, costs or tables")
    mask = np.ones(size, dtype=bool) if allowed is None else np.asarray(allowed, dtype=bool)
    if mask.shape != (size,) or not mask[0]:
        raise ValueError("No off action")
    emit = emission if observe else np.ones((len(prior), 1))
    after = np.arange(budget+1)[None, :] - costs[:, None]
    eligible = (after >= 0) & mask[:, None]
    safe = np.maximum(after, 0)
    choice = {}

    def children(p):
        for s in range(emit.shape[1]):
            raw = p*emit[:, s]
            mass = float(raw.sum())
            if mass <= 0:
                raise ValueError("Zero probability history")
            yield str(s), mass, raw/mass

    def start(prefix, p):
        immediate = p @ table.odd
        future = np.zeros((size, budget+1))
        for s, prob, q in children(p):
            future += prob*finish(prefix+s, q)
        values = immediate[:, None] + np.take_along_axis(future, safe, axis=1)
        values[~eligible] = -np.inf
        choice[prefix] = np.argmax(values, axis=0)
        return np.max(values, axis=0)

    def finish(prefix, q):
        joint = q[:, None]*transition
        immediate = np.einsum("ij,iajb->ab", joint, table.even)
        rest = np.zeros(budget+1)
        if len(prefix)+1 < horizon:
            for s, prob, posterior in children(q @ transition):
                rest += prob*start(prefix+s, posterior @ transition)
        values = immediate[:, :, None] + rest[safe][None, :, :]
        values[:, ~eligible] = -np.inf
        choice[prefix] = np.argmax(values, axis=1)
        return np.max(values, axis=1)

    optimum = float(start("", prior)[budget])
    tree = {}
    for t in range(horizon):
        for codes in product(range(emission.shape[1]), repeat=t):
            history = "".join(map(str, codes))
            remaining = budget-sum(int(costs[tree[history[:j]]]) for j in range(t))
            solution = choice[history if observe else "0"*t]
            tree[history] = int(solution[tree[history[:-1]], remaining] if t % 2
                                else solution[remaining])
    return optimum, tree


def fixed_trees(rules, selected):
    index = {a: j for j, a in enumerate(rules)}
    fixed = dict(none=OFF, threshold=FIXED, **selected)
    result = {name: {h: index[a] for h in HISTORIES} for name, a in fixed.items()}
    result["simple"] = {h: index[selected["reference"]] if not h or h[-1] == "0" else 0
                        for h in HISTORIES}
    return result


def design(d):
    selected = anchors(d)
    rules = menu(selected)
    trees = fixed_trees(rules, selected)
    reward = forecast(d, rules)
    reserve = H*d["budget"]//len(d["id"])//1000
    costs = [a.cap//1000 for a in rules]
    for key in ("static", "flat_dp", "candidate"):
        allowed = [key != "flat_dp" or not r.threshold for r in rules]
        _, trees[key] = optimize(reward, costs, reserve, allowed=allowed, observe=key != "static")
    return selected, rules, trees

