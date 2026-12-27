"""Both robust support functions in the same units and on the same menu."""
from dataclasses import dataclass
import warnings

import numpy as np
from scipy import sparse as sp
from scipy.optimize import linprog, OptimizeWarning
from scipy.special import roots_hermitenorm

from .. import GROUPS, STARTS
from ..dates import levels, p, require, target
from ..objective import ROBUST, nodes
from pilots.deposits import planner


@dataclass(frozen=True)
class Model:
    labels: tuple  # ordered triples (group, term, premium)
    use: np.ndarray  # integer resource usage
    caps: np.ndarray
    X: np.ndarray  # exposure as a fraction of demand, row by state
    W: np.ndarray  # reward for full utilization by curve and state
    price: np.ndarray  # fixed cost, including the idle charge for full principal

    def columns(self, rows):
        keys = tuple((row["group"], row["months"], row["bp"]) for row in rows)
        require(all(type(v) is int for row in keys for v in row), "Key type")
        js = tuple(self.labels.index(row) for row in keys)
        self.score(js)
        return js

    def score(self, js):
        require(all(type(k) is int and 0 <= k < len(self.labels) for k in js), "Column")
        gs = [self.labels[k][0] for k in js]
        require(gs == sorted(set(gs)), "Group collision or order")
        require(np.all(self.use[:, list(js)].sum(axis=1) <= self.caps), "Resource cap")
        covered = np.minimum(self.X[:, list(js)].sum(axis=1), 1)
        return float((self.W @ covered).min() - self.price[list(js)].sum())

    def rows(self, js):
        self.score(js)
        return [dict(zip(("group", "months", "bp"), self.labels[j])) for j in js]


def build(q, due):
    old = planner.build(q)
    price = old.price[0] @ old.volume - old.raw[0]
    require(np.allclose(old.price @ old.volume - old.raw, price, atol=1e-7, rtol=0),
            "Curve-dependent costs")
    common = old.labels, old.use, old.limits
    bucket = Model(*common, old.volume / old.quota[:, None], old.price * old.quota, price)
    needs = target(int(q.cents.sum()) / p.CENT, STARTS)
    z, w = roots_hermitenorm(5)
    w /= w.sum()
    prior = nodes(q.p0, z)[:-1]
    net = (q.cents - np.minimum(q.balance, p.TRANSFER*q.cents)) / p.CENT
    arrays, rates = [], []
    for t, term in enumerate(p.TERMS):
        days = q.days[:, t]
        left = STARTS[t]
        right = left + p.STANDARD_DAYS[t]
        # Identical consecutive days are counted by their exact length.
        dividers = np.unique(np.clip(np.r_[left, right, due, due+days], left, right))
        edges = dividers[:-1]
        duration = np.diff(dividers)
        need = float(needs[t, left])
        block = np.zeros((len(z), len(edges), len(old.labels)))
        for b in p.BP:
            prob = q.p0 - (1-q.p0) * np.expm1(-b*p.FIT[t]*q.elasticity)
            mass = (nodes(prob, z)[:-1] - prior)*net
            for j, (group, months, bp) in enumerate(old.labels):
                if (months, bp) != (term, b):
                    continue
                pick = q.group == group
                d = due[pick]
                available = levels(mass[:, pick], d, d+days[pick])
                block[:, :, j] = available[:, edges] / need
                require(np.allclose(available.sum(axis=1)/p.DEN, old.volume[t::3, j],
                                    atol=1e-7, rtol=0), "Full exposure")
        arrays.append(block.reshape(-1, len(old.labels)))
        weight = (w[:, None] * duration).ravel() * need / p.DEN
        rates.append((ROBUST[:, t, None] + p.IDLE_BP) * weight)
    dated = Model(*common, np.vstack(arrays), np.hstack(rates), price)
    for model in (bucket, dated):
        require(all(np.isfinite(x).all() and np.all(x>=0)
                    for x in (model.use, model.X, model.W, model.price))
                and np.all(model.caps > 0), "Nonnegative data")
    return bucket, dated


def relaxation(m):
    """Supporting prices only. The LP's success flag never proves integer optimality."""
    h, n = m.X.shape
    curves = len(m.W)
    g = np.array([key[0] for key in m.labels])
    rows = np.vstack((g == np.arange(GROUPS)[:, None], m.use/m.caps[:, None]))
    # x = group choice, z = matched fraction, y = robust gross credit before prices.
    A = sp.bmat([[sp.csr_matrix(rows), None, None],
                 [-sp.csr_matrix(m.X), sp.eye(h), None],
                 [None, -sp.csr_matrix(m.W), sp.csr_matrix(np.ones((curves, 1)))]],
                format="csr")
    b = np.r_[np.ones(len(rows)), np.zeros(h+curves)]
    c = np.r_[m.price, np.zeros(h), -1.]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*",
                                category=OptimizeWarning)
        lp = linprog(c, A, b, bounds=[(0, None)]*n + [(0, 1)]*h + [(0, None)],
                     method="highs-ds",
                     options={"threads":1, "presolve":False,
                              "dual_feasibility_tolerance":1e-9,
                              "primal_feasibility_tolerance":1e-9})
    require(lp.success, "LP could not supply prices")
    y = np.maximum(0., -lp.ineqlin.marginals)
    mix = y[-curves:]
    require(mix.sum()>0, "LP mixture")
    mix /= mix.sum()
    unit = mix @ m.W
    theta = np.minimum(unit, y[len(rows):-curves])
    fraction = np.divide(theta,unit,out=np.zeros_like(theta),where=unit>0)
    cert = dict(mix=mix.tolist(), charges=y[GROUPS:len(rows)].tolist(),
                fraction=fraction.tolist())
    return cert, float(-lp.fun)

