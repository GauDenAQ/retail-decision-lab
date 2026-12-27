"""Ex ante robust allocation. The policy receives only the published offer ledger and limits."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import isfinite
import warnings

import numpy as np
from scipy.optimize import OptimizeWarning, linprog
from scipy.sparse import csr_matrix, vstack

TOL = 1e-7
HOLD = .02
MAX_PACKS = 4096


@dataclass
class Solution:
    picks: list[int]
    status: str
    value: float
    upper: float | None
    prices: list[float] | None
    floor_value: float
    packs: int


def capital_states(data, shock=.16):
    """Return a 4 x m matrix of upper exposures and one of extra exposures."""
    if not isfinite(shock) or not 0 <= shock <= 1:
        raise ValueError("invalid shock")
    offers = data["offers"]
    region = np.array([o["region"] for o in offers], dtype=int)
    u = np.array([0. if o["action"] == "review" else o["u"] for o in offers])
    q = np.array([0. if o["action"] == "review" else o["q"] for o in offers])
    k = np.array([o["capital"] for o in offers])
    by_region = (np.arange(4)[:, None] == region) * k / (.31 + .69 * q * u)
    common = by_region * (.31 + .69 * q * np.minimum(1., (1 + shock) * u))
    upper = by_region * (.31 + .69 * q * np.minimum(1., (1 + 2*shock) * u))
    return common, upper - common


class Robust:
    def __init__(self, data, shock=.16, budget=1):
        if type(budget) is not int or not 0 <= budget <= 4:
            raise ValueError("invalid region budget")
        offers = data["offers"]
        c, r, limit, reviews = [data[k] for k in ("capital_cap", "region_cap", "loss_cap", "reviews")]
        if type(reviews) is not int or any(not isfinite(z) or z < 0 for z in (c, r, limit, reviews)):
            raise ValueError("limits")
        seen, regions = set(), {}
        for o in offers:
            i, a, area = o["id"], o["action"], o["region"]
            if (type(i) is not int or i < 0 or type(area) is not int or area not in range(4)
                    or (i, a) in seen or regions.setdefault(i, area) != area
                    or a not in ("low", "high", "review")):
                raise ValueError("offer identity")
            seen.add((i, a))
            if (not all(isfinite(o[k]) for k in ("net", "capital", "loss"))
                    or min(o["capital"], o["loss"]) < 0):
                raise ValueError("offer amounts")
            if a == "review":
                if o["capital"] or o["loss"]:
                    raise ValueError("review cannot draw capital")
            elif not (0 < o["q"] <= 1 and 0 < o["u"] <= 1):
                raise ValueError("utilization")
        self.m = len(offers)
        self.n = len(regions)
        self.ids = np.unique([o["id"] for o in offers], return_inverse=True)[1]
        self.offset = HOLD*c
        self.gain = np.array([o["net"] + HOLD*o["capital"] for o in offers])
        self.common, self.extra = capital_states(data, shock)
        # A nonnegative shock attains its maximum on a subset of exactly budget regions.
        global_rows = [self.common.sum(axis=0) + self.extra[list(group)].sum(axis=0)
                       for group in combinations(range(4), budget)]
        local_rows = self.common + self.extra if budget else self.common
        self.A = np.vstack([*global_rows, local_rows, [o["loss"] for o in offers],
                            [o["action"] == "review" for o in offers]])
        self.b = np.array([c]*len(global_rows) + [r]*4 + [limit, reviews], dtype=float)
        self.density = self.gain / np.maximum(1., self.A.max(axis=0))

    def value(self, picks):
        js = np.asarray(picks, dtype=int)
        if (np.any(js < 0) or np.any(js >= self.m)
                or len(np.unique(self.ids[js])) != len(js)
                or np.any(self.A[:, js].sum(axis=1) > self.b + TOL)):
            return -np.inf
        return float(self.gain[js].sum() - self.offset)

    def _complete(self, chosen, order):
        picked = list(chosen)
        ids = set(self.ids[picked])
        slack = self.b - self.A[:, picked].sum(axis=1)
        for j in order:
            i = self.ids[j]
            if i in ids or self.gain[j] <= 0 or np.any(self.A[:, j] > slack + TOL):
                continue
            ids.add(i)
            picked.append(int(j))
            slack -= self.A[:, j]
        return sorted(picked)

    def _dual(self, prices):
        margins = self.gain - prices @ self.A
        rents = np.zeros(self.n)
        np.maximum.at(rents, self.ids, margins)
        upper = float(prices @ self.b + rents.sum() - self.offset)
        return upper, rents, margins

    def _neighborhood(self, x, core, rents, margins):
        # Re-open whole profiles, including both currently active and inactive options.
        # Order by fractional status, then opportunity cost of changing the LP choice.
        live = {}
        fraction = set(self.ids[(x > 1e-8) & (x < 1 - 1e-8)].tolist())
        for j in np.flatnonzero(self.gain > 0).tolist():
            live.setdefault(self.ids[j], []).append(j)
        assigned = {self.ids[j]: j for j in core}

        def priority(i):
            best_alt = max([0.] + [margins[j] for j in live[i] if j != assigned.get(i)])
            regret = rents[i] - best_alt if i in assigned else -max(margins[j] for j in live[i])
            return i not in fraction, regret, i

        count, opened, groups = 1, set(), []
        for i in sorted(live, key=priority):
            if count*(1+len(live[i])) > MAX_PACKS:
                continue
            groups.append([-1, *live[i]])
            opened.add(i)
            count *= 1+len(live[i])
            if count * 2 > MAX_PACKS:
                break
        if not groups:
            return core, 1
        stay = [j for j in core if self.ids[j] not in opened]
        slack = self.b - self.A[:, stay].sum(axis=1)
        packs = np.array(list(product(*groups)), dtype=int)
        gains = np.append(self.gain, 0.)[packs].sum(axis=1)
        for row, cap in zip(self.A, slack):
            too_large = np.append(row, 0.)[packs].sum(axis=1) > cap + TOL
            gains[too_large] = -np.inf
        choice = packs[np.argmax(gains)]
        return sorted(stay + choice[choice >= 0].tolist()), count

    def solve(self, seconds=1.):
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("invalid time limit")
        if not self.m:
            return Solution([], "OPTIMAL", -self.offset, -self.offset,
                            [0.] * len(self.b), -self.offset, 1)
        indices = np.arange(self.m)
        greedy = self._complete([], np.lexsort((indices, -self.density)))
        answer = None
        if seconds:
            group = csr_matrix((np.ones(self.m), (self.ids, indices)), shape=(self.n, self.m))
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=OptimizeWarning,
                                        message="Unrecognized options detected.*threads")
                answer = linprog(-self.gain, A_ub=vstack([group, csr_matrix(self.A)], format="csc"),
                                 b_ub=np.r_[np.ones(self.n), self.b], method="highs-ds",
                                 options={"threads": 1, "time_limit": seconds})
        if answer is None or answer.status == 1:
            return Solution(greedy, "TIME_LIMIT_FEASIBLE", self.value(greedy), None, None,
                            -self.offset, 0)
        if answer.status != 0:
            raise RuntimeError(f"robust LP returned {answer.status}")
        prices = np.maximum(0., -answer.ineqlin.marginals[self.n:])
        bound, rents, margins = self._dual(prices)
        if abs(bound + self.offset + answer.fun) > 1e-7*max(1., abs(bound)):
            raise ArithmeticError("robust dual mismatch")
        core = np.flatnonzero(answer.x >= 1-1e-8).tolist()
        if not isfinite(self.value(core)):
            core = []
        repaired, count = self._neighborhood(answer.x, core, rents, margins)
        order = np.lexsort((indices, -self.density, -margins))
        best = max([core, greedy, self._complete(core, order), self._complete(repaired, order)],
                   key=self.value)
        return Solution(best, "FEASIBLE", self.value(best), bound, prices.tolist(),
                        self.value(core), count)
