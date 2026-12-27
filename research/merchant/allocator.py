"""Planning methods. No access to a generator, seed, score path or scenario name."""

from __future__ import annotations

import numpy as np

from . import BUDGET, COST, METHODS, OPTIONS, UNIT_K

EPS = 1e-9


def receipts(credit, debit):
    """Money received through other banks and matches of two multisets with two slots."""
    # For a given receipt, count how many equal credits have appeared through this
    # slot. Match only if at least that many equal debits appear in the prior day.
    total = ((credit // 16) * 50).sum(axis=-1)
    a, b = credit[..., 0], credit[..., 1]
    left = (debit == a[..., None]).any(axis=-1)
    right = (debit == b[..., None]).sum(axis=-1) > (a == b)
    matched = ((a//16)*left + (b//16)*right) * 50
    return total, matched


def _season(x, days):
    d, r = days[None, :], x.region[:, None]
    return 1 + .16*np.sin(2*np.pi*(d+3*r)/30) + .09*np.cos(2*np.pi*(d+r)/7) + .12*(d % 30 <= 3)


def _divide(amount, active):
    return np.divide(amount, active, out=np.zeros(len(active)), where=active > 0)


def project(x):
    total, link = receipts(x.credit, x.debit)
    s = _season(x, np.arange(-90, 1)) * x.on
    received = s[:, 1:].sum(axis=1)
    sent = s[:, :-1].sum(axis=1)
    ext = total.sum(axis=1)
    matched = link.sum(axis=1)
    adjusted = np.minimum(ext, matched/x.coverage)
    blank = np.zeros_like(received)
    return {
        "gross": (_divide(ext+x.internal.sum(axis=1), received), blank),
        "bank": (_divide(ext, received), blank),
        "reference": (_divide(ext-matched, received), _divide(matched, sent)),
        "covered": (_divide(((total-link)*x.covered).sum(axis=1), (s[:, 1:]*x.covered).sum(axis=1)),
                    _divide(matched, (s[:, :-1]*x.covered).sum(axis=1))),
        "candidate": (_divide(ext-adjusted, received), _divide(adjusted, sent)),
    }


def price(x):
    """One unit of daily sale contributes to the remaining days up to day 90."""
    days = np.arange(1, 91)
    s = _season(x, days)
    keep = .66+.05*x.segment[:, None]
    life = (1-keep**(91-days)) / (1-keep)
    base = .07 + .4*x.digital + .15*x.activity
    sale, gap = np.zeros((2, len(base), 7))
    for j, (kind, days_on) in enumerate(OPTIONS[1:], 1):
        rate = (.17+.16*x.digital if kind == 1 else .19+.28*x.activity+.12*x.segment)
        lift = (1-base) * (1-np.exp(-rate*days_on/15))
        floor = (.22+.115*x.segment+.07*(kind-1))[:, None]
        q = (floor + (1-floor)*np.exp(-np.maximum(days-days_on, 0)/18))*lift[:, None]*s
        sale[:, j] = (q*(.0015+life*.04/365)).sum(axis=1)
        gap[:, j] = q[:, :-1].sum(axis=1)*.04/365
    return {name: cash[:, None]*sale - amount[:, None]*gap - UNIT_K*np.array(COST)
            for name, (cash, amount) in project(x).items()}


def exact(value, allowed, budget):
    """Multiple-choice knapsack. Also permits tiny matrices with a prefix of the menu."""
    matrix = np.asarray(value)
    n = len(allowed)
    if (type(budget) is not int or not 0 <= budget <= 6*n or np.asarray(allowed).dtype.kind != "b"
            or np.shape(allowed) != (n,) or matrix.ndim != 2 or matrix.shape[0] != n
            or not 1 <= matrix.shape[1] <= len(COST) or not np.isfinite(matrix).all()
            or (matrix[:, 0] != 0).any()):
        raise ValueError("Invalid optimization problem")
    record = np.zeros((n,budget+1), dtype=np.uint8)
    best = np.zeros(budget+1)
    for h in np.flatnonzero(allowed):
        proposal = best.copy()
        for a in range(1, matrix.shape[1]):
            c = COST[a]
            if c > budget or matrix[h,a] <= EPS:
                continue
            option = best[:-c] + matrix[h,a]
            use = option > proposal[c:] + EPS
            proposal[c:][use] = option[use]
            record[h, c:][use] = a
        best = proposal
    out = []
    b = budget
    for h in reversed(range(n)):
        a = int(record[h, b])
        out.append(a)
        b -= COST[a]
    return tuple(reversed(out)), float(best[-1])


def greedy(value, allowed, budget):
    unspent = budget
    out = np.zeros(len(allowed), dtype=int)
    scores = (value[:, 1:]/np.array(COST[1:])).ravel()
    for j in np.argsort(-scores, kind="stable"):
        h, a = divmod(j, 6)
        a += 1
        if scores[j] <= EPS or not unspent:
            break
        if allowed[h] and not out[h] and COST[a] <= unspent:
            out[h] = a
            unspent -= COST[a]
    return tuple(out.tolist())


def plan(x):
    eligible = x.consent & (x.recent < 2)
    offer = np.zeros(len(eligible), dtype=int)
    offer[np.flatnonzero(eligible)[:BUDGET]] = 1
    estimates = price(x)
    rules = {"none": (0,)*len(eligible), "uniform": tuple(offer.tolist())}
    for k, matrix in estimates.items():
        rules[k] = exact(matrix, eligible, BUDGET)[0]
    rules["greedy"] = greedy(estimates["candidate"], eligible, BUDGET)
    if tuple(rules) != METHODS:
        raise RuntimeError("Incomplete policy set")
    return rules
