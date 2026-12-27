"""Ex ante policy only. All monetary quantities in thousand VND."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from math import isfinite
import warnings

import numpy as np
from scipy.optimize import linprog, OptimizeWarning
from scipy.sparse import coo_matrix, hstack, vstack, eye, kron, csr_matrix

COMMON = ((.84, .06), (.94, .24), (1.04, .40), (1.14, .24), (1.24, .06))
PRIVATE = ((.6, .2), (1., .6), (1.4, .2))
HOLD = .02
PENALTY = 1.
TOL = 1e-7


@dataclass
class Plan:
    picks: list[int]
    status: str
    value: float
    prices: list[float] | None
    bound: float | None
    fractional: int
    floor_value: float
    repaired_value: float


def _distribution(nodes):
    a, p = np.array(nodes, dtype=float).T
    if (not a.size or not np.isfinite([a, p]).all() or a.min() < 0 or p.min() <= 0
            or abs(p.sum() - 1) > 1e-12):
        raise ValueError("invalid scenario grid")
    return a, p


class Portfolio:
    """A deterministic equivalent with one common action vector and recourse per state."""

    def __init__(self, data: dict, common=COMMON, private=PRIVATE):
        a, self.prob = _distribution(common)
        b, w = _distribution(private)
        offers = data["offers"]
        self.m = m = len(offers)
        self.s = len(a)
        self.limits = np.array([data["capital_cap"], data["loss_cap"], data["reviews"],
                                *([data["region_cap"]] * 4)], dtype=float)
        if (not np.isfinite(self.limits).all() or self.limits.min() < 0
                or type(data["reviews"]) is not int):
            raise ValueError("invalid limits")
        seen = set()
        regions = {}
        for o in offers:
            i, act, r = o["id"], o["action"], o["region"]
            if (type(i) is not int or i < 0 or type(r) is not int or r not in range(4)
                    or regions.setdefault(i, r) != r or (i, act) in seen
                    or act not in ("review", "low", "high")):
                raise ValueError("invalid identity")
            seen.add((i, act))
            k, el, net = o["capital"], o["loss"], o["net"]
            if not all(map(isfinite, (k, el, net))) or min(k, el) < 0:
                raise ValueError("invalid amount")
            if act == "review":
                if k or el:
                    raise ValueError("review consumes capital")
            elif not (0 < o["u"] <= 1 and 0 < o["q"] <= 1):
                raise ValueError("invalid utilization")
        _, self.ids = np.unique([o["id"] for o in offers], return_inverse=True)
        self.n = len(regions)
        self.r = np.array([o["region"] for o in offers], dtype=int)
        self.net = np.array([o["net"] for o in offers], dtype=float)
        k = np.array([o["capital"] for o in offers], dtype=float)
        self.gain = self.net + HOLD * k
        mask = self.r == np.arange(4)[:, None]
        self.resources = np.vstack([k, [o["loss"] for o in offers],
                                    [o["action"] == "review" for o in offers], mask * k])
        u = np.array([o.get("u", 0.) for o in offers], dtype=float)
        q = np.array([o.get("q", 0.) for o in offers], dtype=float)
        # Recover K_s from K using the ratio of the two EAD fractions.
        means = sum(p * np.minimum(1., u * a[:, None] * z) for z, p in zip(b, w))
        self.cost = k * (.31 + .69 * means * q) / (.31 + .69 * u * q)
        self.mask = mask
        self.groups = coo_matrix((np.ones(m), (self.ids, np.arange(m))),
                                 shape=(self.n, m)).tocsr()

    def score(self, picks) -> float:
        js = np.asarray(picks, dtype=int)
        used = self.resources[:, js].sum(axis=1)
        if (np.any(used > self.limits + TOL)
                or len(np.unique(self.ids[js])) != len(js)):
            return -np.inf
        regional = self.cost[:, js] @ self.mask[:, js].T
        return float(self.gain[js].sum() - HOLD * self.limits[0] - self._charge(regional))

    def _charge(self, regional):
        total = regional.sum(axis=-1) - self.limits[0]
        local = np.maximum(0., regional - self.limits[3:]).sum(axis=-1)
        return PENALTY * (np.maximum(total, local) @ self.prob)

    def _lp(self, seconds):
        # In each state use y=(t,z0,...,z3). K_s - t <= C, K_sr - zr <= R,
        # sum(zr) <= t. Nonnegative recourse variables, only t is priced.
        ns = 5 * self.s
        load = np.vstack([np.vstack([k, self.mask * k]) for k in self.cost])
        top = hstack([vstack([self.groups, csr_matrix(self.resources)]),
                      csr_matrix((self.n + 7, ns))])
        mid = hstack([csr_matrix(load), -eye(ns)])
        bottom = hstack([csr_matrix((self.s, self.m)),
                         kron(eye(self.s), [[-1., 1., 1., 1., 1.]])])
        rhs = np.r_[np.ones(self.n), self.limits,
                    np.tile(self.limits[[0, 3, 4, 5, 6]], self.s), np.zeros(self.s)]
        obj = np.zeros(self.m + ns)
        obj[:self.m] = -self.gain
        obj[self.m::5] = PENALTY * self.prob
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=OptimizeWarning,
                                    message="Unrecognized options detected.*threads")
            return linprog(obj, A_ub=vstack([top, mid, bottom], format="csc"), b_ub=rhs,
                           bounds=(0, None), method="highs-ds",
                           options={"threads": 1, "time_limit": seconds})

    def certificate(self, prices):
        """Weak dual upper bound, eliminating one nonnegative price per customer."""
        hard, soft = prices[:7], prices[7:].reshape(self.s, 5)
        reduced = self.gain - hard @ self.resources
        reduced -= ((soft[:, :1] + soft[:, 1:][:, self.r]) * self.cost).sum(axis=0)
        best = np.zeros(self.n)
        np.maximum.at(best, self.ids, reduced)
        bound = (hard @ self.limits + soft.sum(axis=0) @ self.limits[[0, 3, 4, 5, 6]]
                 + best.sum() - HOLD * self.limits[0])
        return float(bound), reduced - best[self.ids]

    def _repair(self, x, regret):
        # Enumerate only the nonintegral support around the LP vertex.
        core = np.flatnonzero(x >= 1 - 1e-8).tolist()
        if not isfinite(self.score(core)):
            core = []
        floor_value = self.score(core)
        frac = np.flatnonzero((x > 1e-8) & (x < 1 - 1e-8))
        groups = {}
        for j in frac.tolist():
            groups.setdefault(self.ids[j], [None]).append(j)
        best, value = core.copy(), floor_value
        if len(frac) <= 12:
            for bundle in product(*groups.values()):
                js = core + [j for j in bundle if j is not None]
                trial = self.score(js)
                if trial > value + 1e-10:
                    best, value = js, trial
        # Check cheap alternatives near the vertex. Every addition pays its actual
        # marginal scenario penalty. No implicit requirement to fill the budget.
        used = self.resources[:, best].sum(axis=1)
        free = ~np.isin(self.ids, self.ids[best])
        possible = np.flatnonzero(free & (self.gain > 0)
                                  & (self.resources <= (self.limits - used + TOL)[:, None]).all(0))
        order = np.lexsort((possible, -self.gain[possible], -regret[possible], -x[possible]))
        for j in possible[order[:64]].tolist():
            trial = self.score(best + [j])
            if trial > value + 1e-10:
                best.append(j)
                value = trial
        return sorted(best), len(frac), floor_value, value

    def solve(self, alternatives=(), seconds: float = 1.) -> Plan:
        """Return a feasible integer decision and a checkable LP upper bound."""
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("invalid time limit")
        options = [[], *alternatives]
        best = max(options, key=self.score)
        if not self.m:
            return Plan([], "OPTIMAL", self.score([]), [0.] * (7 + 5*self.s),
                        self.score([]), 0, self.score([]), self.score([]))
        result = self._lp(seconds) if seconds else None
        if result is None or result.status == 1:
            return Plan(best, "TIME_LIMIT_FEASIBLE", self.score(best), None, None,
                        0, self.score([]), self.score([]))
        if result.status != 0:
            raise RuntimeError(f"HiGHS {result.status}: {result.message}")
        prices = np.maximum(0., -result.ineqlin.marginals[self.n:-self.s])
        # Normalize tiny dual tolerances into the feasible cone.
        soft = prices[7:].reshape(self.s, 5)
        soft[:, 0] = np.minimum(soft[:, 0], PENALTY * self.prob)
        soft[:, 1:] = np.minimum(soft[:, 1:], (PENALTY*self.prob - soft[:, 0])[:, None])
        bound, regret = self.certificate(prices)
        if abs(bound + result.fun + HOLD * self.limits[0]) > 1e-5 * max(1., abs(bound)):
            raise ArithmeticError("dual discrepancy")
        js, count, floor_value, repaired = self._repair(result.x[:self.m], regret)
        selected = max([js, best], key=self.score)
        return Plan(selected, "FEASIBLE", self.score(selected), prices.tolist(),
                    bound, count, floor_value, repaired)
