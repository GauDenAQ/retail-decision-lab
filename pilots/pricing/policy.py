"""Exhaustive, cached finite-grid pricing. No scenario or seed input to plan()."""

from __future__ import annotations

from itertools import product

import numpy as np

from projects.P02.market import Market, catalog, features
from .design import FIXED, NUM_MENUS, PLAN, PRECISION


def market(x, state, hidden=None):
    """Map a scenario onto v1 P02. Segment remains fixed after a balance shock."""
    balance = x["balance"] * state.balance
    sensitivity = np.asarray(state.beta)[x["segment"]]
    demand = state.demand
    if hidden is not None:
        balance *= hidden.balance
        sensitivity *= hidden.sensitivity
        demand = demand * hidden.demand
    m = Market(dict(x, balance=balance), {"usage": state.usage},
               demand=demand, sensitivity=sensitivity)
    mass = np.asarray(state.mass)[x["segment"]]
    return m, mass*(m.n/mass.sum())


def rows(index):
    a, r = divmod(index, 12*13)
    b, c = divmod(r, 13)
    g = catalog({})
    return [g[0][a], g[1][b]] + ([g[2][c-1]] if c else [])


def grid(m, mass):
    """Relative numerator: sum w_j*(profit_j-old) divided by the full mass.

    Each 13-row block varies only the optional third tier. The outside choices
    are neither discarded from the denominator nor duplicated per tier.
    """
    def prepare(variants):
        items = [m.offer(r) for r in variants]
        w = np.stack([it.weight for it in items])
        surplus = np.stack([it.profit - m.old for it in items])
        return w, w * surplus

    (wa, ga), (wb, gb), (wc, gc) = map(prepare, catalog({}))
    zeros = np.zeros((1, m.n))
    wc, gc = np.vstack((zeros, wc)), np.vstack((zeros, gc))
    rollout = m.rollout * m.n * np.array([2] + [3]*12)
    values = np.empty((12, 12, 13))
    for i, j in product(range(12), repeat=2):
        den = m.z0 + wa[i] + wb[j]
        gain = ga[i] + gb[j]
        values[i,j] = (((gain + gc) / (den + wc))*mass).sum(axis=1) - rollout
    return values.ravel()


def accessible(index):
    a, b = rows(index)[:2]
    return a["fee"] <= 25 and a["waiver"] <= 15000 and b["fee"] <= 65 and b["waiver"] <= 45000


def plan(data):
    x = features(data, {})
    surface = np.stack([grid(*market(x,w)) for w in PLAN])
    peaks = surface.max(axis=1)
    robust = (surface - peaks[:, None]).min(axis=0)
    # Codes 0,1,4,5 have fee no higher than the middle level and low waiver.
    safe = np.isin(np.arange(12), [0,1,4,5])
    mask = np.repeat((safe[:,None] & safe[None,:]).ravel(), 13)
    goals = {
        "reference": surface[0],
        "candidate": robust,
        "guard": np.where(mask, robust, -np.inf),
        "worst": surface.min(axis=0),
    }
    ids = {"baseline": FIXED}
    for name, goal in goals.items():
        ids[name] = int(np.argmax(np.round(goal, PRECISION)))
    menus = {name: rows(i) for name,i in ids.items()}
    certificate = dict(grid_size=NUM_MENUS, guarded_count=int(mask.sum()),
                       ceilings=peaks.tolist(), indices=ids,
                       values={name: surface[:,i].tolist() for name,i in ids.items()})
    return menus, certificate

