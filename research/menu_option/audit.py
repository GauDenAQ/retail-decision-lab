"""Alternative calculations for RDL-52. No imports from the planner or evaluator.

Rebuild payoffs from the independent P02 book. Normalize binomial probabilities
in extended precision where supported, using direct powers and combinations.
All checks raise even when Python assertions are disabled.
"""

from __future__ import annotations

from math import comb, fsum, isfinite

import numpy as np

from pilots.pricing.design import population, digest
from quality.menu import oracle

SIZES = (0, 16, 48, 144)
SCENES = ("base", "shift", "reversal")
METHODS = ("none", "nominal", "immediate", "option", "trial16", "trial48", "trial144",
           "screen48", "blind48")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def close(actual, expected, label, tol=1e-6):
    require(type(actual) in (float, int) and isfinite(actual) and abs(actual - expected) <= tol, label)


def check_market(seed, batch):
    require(type(seed) is int and 4601 <= seed <= 4630, "Out-of-scope seed")
    x, _ = population(seed)
    require(batch.known.fingerprint == digest(x), "Bad features")
    require(len(batch.outcomes) == 3, "Incomplete outcome list")
    future = oracle.make_future(seed, 1000)
    for j, surface in enumerate((batch.known.nominal, *batch.outcomes)):
        book = (oracle.Book(x, oracle.CASES[SCENES[j-1]], future)
                if j else oracle.Book(x, oracle.BASE))
        expected = np.r_[0., book.surface()]
        require(np.allclose(surface.values, expected, rtol=0, atol=1e-6), "P02 menu mismatch")
        b = book.detail(676)
        close(surface.paid, (b["new_customers"] - b["waived"])/1000, "P02 trial share", 1e-12)


def check_training(fold, target, pool, support):
    restricted = range(4601, 4619) if fold == "split" else [
        s for s in range(4601, 4631) if abs((s - 4601)//6 - (target - 4601)//6) > 0
    ]
    require(fold in ("split", "oof") and target not in restricted, "Training overlap")
    current = pool[target].known.nominal
    require(len(support.weight) == 3 * len(restricted), "Wrong prior size")
    i = 0
    for j in restricted:
        old = pool[j].known.nominal
        for past in pool[j].outcomes:
            z = current.paid * past.paid * (1 - old.paid)
            q = z / (z + (1-current.paid)*(1-past.paid)*old.paid)
            close(float(support.prob[i]), q, "Residual probability", 1e-12)
            close(float(support.weight[i]), 1 / len(support.weight), "Training weight", 1e-12)
            diff = support.values[i] - current.values - past.values + old.values
            require(np.max(np.abs(diff)) <= 1e-6, "Mismatched residual vector")
            i += 1


def check_path(seed, draws):
    require(type(seed) is int and 4601 <= seed <= 4630, "Out-of-scope path seed")
    stream = np.random.SeedSequence(seed, spawn_key=(4,))
    expected = np.random.Generator(np.random.PCG64(stream)).random(144)
    require(np.array_equal(draws, expected), "Wrong random stream for pilot")


def likelihood(m, probability):
    p = np.atleast_1d(np.asarray(probability, dtype=np.longdouble))
    k = np.arange(m+1)
    combinations = np.asarray([comb(m, int(a)) for a in k], dtype=np.longdouble)
    law = combinations[:, None] * p**k[:, None] * (1 - p)**(m - k[:, None])
    require(np.max(np.abs(law.sum(axis=0) - 1)) < 1e-12, "Mass does not sum to one")
    return law


def _table(rule, m, n):
    require(type(rule.m) is int and rule.m == m and type(rule.actions) is tuple
            and len(rule.actions) == m + 1, "Incomplete rule")
    require(all(type(a) is int and 0 <= a < n for a in rule.actions), "Illegal menu")


def _first(row):
    return int(np.flatnonzero(row >= np.max(row) - 1e-9)[0])


def check_plan(prior, nominal, policy, terms):
    require(policy.terms == terms, "Wrong terms")
    require(set(policy.rules) == set(METHODS), "Missing or extra method")
    require(set(policy.expected) == set(SIZES), "Missing or extra size")
    v, q = prior.values, prior.prob
    full_info = fsum(w * max(row) for w, row in zip(prior.weight, v))
    close(policy.full_info, full_info, "Bad EVPI bound")
    rules = policy.rules
    n = len(nominal)
    _table(rules["none"], 0, n)
    _table(rules["nominal"], 0, n)
    require(rules["none"].actions == (0,), "Nonzero abstention")
    require(rules["nominal"].actions == (int(np.round(nominal[1:], 6).argmax())+1,),
            "Incorrect mandatory menu")
    signal = (1 - terms.error)*q + terms.error*(1 - q)
    pay = {}
    last = 0
    for m in SIZES:
        r = rules[f"trial{m}"] if m else rules["immediate"]
        _table(r, m, n)
        joint = likelihood(m, signal) * prior.weight
        mass = joint.sum(axis=1)
        post = joint / np.where(mass[:, None] > 0, mass[:, None], 1)
        table = post.astype(float) @ v
        for k, row in enumerate(table):
            a = r.actions[k]
            require(row.max() - row[a] <= 1e-6 and _first(row) == a, "Suboptimal action or tie")
        gross = fsum(mass * table.max(axis=1))
        close(policy.expected[m], gross, "Incorrect gross forecast")
        require(last - 1e-6 <= gross <= full_info + 1e-6, "Information bounds failed")
        last = gross
        pay[m] = (gross - terms.months * gross / 12 - terms.hold - terms.setup - terms.unit*m
                  if m else gross)
        if m == 48:
            now = rules["immediate"].actions[0]
            for name in ("screen48", "blind48"):
                _table(rules[name], 48, n)
            require(rules["blind48"].actions == (now,) * 49, "Blind reacts to pilot")
            restricted = tuple(now if x > 1e-9 else 0 for x in table[:, now])
            require(rules["screen48"].actions == restricted, "Incorrect launch screen")
    chosen = next(m for m in SIZES if pay[m] >= max(pay.values()) - 1e-9)
    ref = rules[f"trial{chosen}"] if chosen else rules["immediate"]
    _table(rules["option"], chosen, n)
    require(rules["option"].actions == ref.actions, "Incorrect option policy")


def check_scores(policy, states, condition, path, rows):
    """Audit phase two directly from count probabilities, never call score or plan."""
    data = {(r["scene"], r["method"]): r for r in rows}
    require(len(rows) == len(data) == 3*(len(METHODS)+1), "Incomplete scorecard")
    t = policy.terms
    require(condition.terms == t, "Costs mismatched")
    for j, scene in enumerate(SCENES):
        gain = states[j].values
        raw = states[3-j if condition.swap and j != 0 else j].paid
        p = raw + condition.actual_error * (1 - 2*raw)
        ceiling = float(max(gain))
        for method in (*METHODS, "perfect"):
            require((scene, method) in data, "Method or scene missing")
            r = data[scene, method]
            if method == "perfect":
                m, indexes = 0, (int(np.argmax(gain)),)
            else:
                rule = policy.rules[method]
                m, indexes = rule.m, rule.actions
            require(type(m) is int and m in SIZES and len(indexes) == m + 1
                    and all(type(x) is int and 0 <= x < len(gain) for x in indexes),
                    "Illegal actions")
            fee = t.hold + t.unit*m + t.setup if m else 0.
            gross = gain[list(indexes)]
            delay = t.months * gross / 12 if m else np.zeros(1)
            net = gross - fee - delay
            require(net.max() <= ceiling + 1e-6, "Clairvoyance bound")
            mass = likelihood(m, p).ravel()
            draw = sum(float(u) < p for u in path[:m])
            for key, x in dict(m=m, observed=draw, menu=indexes[draw]-1).items():
                require(type(r[key]) is int and r[key] == x, key)
            for key, x in dict(p=p, fee=fee, path=net[draw]).items():
                close(r[key], x, key, 1e-12 if key == "p" else 1e-6)
            chosen = np.array(indexes) > 0
            for key, vector in dict(
                gross=gross, delay=delay, score=net, open=chosen, loss_open=gross < 0,
                loss_net=net < 0, missed=(~chosen) & (ceiling > 0), gap=ceiling-net,
            ).items():
                tol = 1e-12 if vector.dtype.kind == "b" else 1e-6
                close(r[key], fsum(mass * vector), key, tol)
