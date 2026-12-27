"""Plans depend only on the P12 planning table. No seed, scenario or outcome channel."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import product
from math import ceil, isfinite, sqrt
from statistics import NormalDist

import lab  # noqa: F401
import numpy as np
from scipy.special import ndtr
from projects.P12 import model as legacy

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ALPHA = .05
BUDGET = 950
HORIZON = 90
BLOCK = 20
LIMIT = 28
NEW = ("fixed", "peek", "bonf", "adjacent", "guard")
OLD = ("v1_equal", "v1_neyman", "v1_interim", "v1_opt")
NAMES = NEW + OLD
NORMAL = NormalDist()


@dataclass(frozen=True)
class Arm:
    pairs: int
    days: int
    looks: tuple[int, ...]  # cumulative block numbers even for independent tests
    upper: tuple[float, ...]
    lower: float
    fresh: bool


@dataclass(frozen=True)
class Plan:
    arms: tuple[Arm, ...]
    committed: int


def validate(data, budget):
    if type(budget) is not int or not 0 <= budget <= 5000:
        raise ValueError("budget")
    for key in ("capacity", "traffic", "unit_cost", "day_cost"):
        if len(data[key]) != 3 or any(type(x) is not int or x < 0 for x in data[key]):
            raise ValueError(key)
    if any(2*c > a for c, a in zip(data["capacity"], data["traffic"])):
        raise ValueError("capacity")
    for key in ("sd", "effect"):
        if len(data[key]) != 3 or any(type(x) not in (int, float) or not isfinite(x)
                                      for x in data[key]):
            raise ValueError(key)
    if min(data["sd"]) <= 0:
        raise ValueError("sd")


def cost(data, g, n, days):
    return data["unit_cost"][g]*n + data["day_cost"][g]*days


def allocate(data, budget=BUDGET):
    """Exact variance ranking using fractions, day-rounded costs and three nonempty strata."""
    validate(data, budget)
    menus = []
    for g, cap in enumerate(data["capacity"]):
        if not cap:
            return (0, 0, 0)
        weight = 2*(data["traffic"][g]*Fraction(data["sd"][g]))**2
        menus.append([(n, cost(data, g, n, ceil(n/cap)), weight/n)
                      for n in range(BLOCK, 241, BLOCK) if n <= cap*LIMIT])
    best = None
    for triple in product(*menus):
        price = sum(item[1] for item in triple)
        if price <= budget:
            key = (sum(item[2] for item in triple), price, tuple(item[0] for item in triple))
            if best is None or key < best:
                best = key
    return best[2] if best else (0, 0, 0)


def variance(data, plan):
    """Variance for a hypothetical complete fixed-size sample, not after selection."""
    if any(not a.pairs for a in plan.arms):
        return None
    total = sum(data["traffic"])
    return sum(2*(data["traffic"][g]*data["sd"][g]/total)**2/a.pairs
               for g, a in enumerate(plan.arms))


def crossing_bound(current, previous, rho):
    """Left-endpoint upper Riemann sum against the exact N(0,1) measure, including tail."""
    if previous is None:
        return float(ndtr(-current))
    if not 0 < rho < 1:
        raise ValueError("correlation")
    y = current + np.arange(513)/128
    mass = -np.diff(ndtr(-y), append=0.)
    conditional = ndtr((previous-rho*y)/sqrt(1-rho*rho))
    return float(mass @ conditional)


@lru_cache(maxsize=12)
def thresholds(blocks):
    if type(blocks) is not int or not 1 <= blocks <= 12:
        raise ValueError("blocks")
    length = min(4, blocks)
    grid = tuple(ceil(j*blocks/length) for j in range(1, length+1))
    bonf, safe = [], []
    prev = 0
    for k in grid:
        spend = ALPHA/3 * (k*k-prev*prev)/(blocks*blocks)
        bonf.append(NORMAL.inv_cdf(1-spend))
        rho = sqrt(prev/k)
        prior = safe[-1] if prev else None
        lo, hi = 0., 9.
        target = spend*(1-1e-8)
        for _ in range(50):
            mid = (lo+hi)/2
            if crossing_bound(mid, prior, rho) <= target:
                hi = mid
            else:
                lo = mid
        if crossing_bound(hi, prior, rho) > target:
            raise ArithmeticError("inadequate boundary")
        safe.append(hi)
        prev = k
    return grid, tuple(bonf), tuple(safe)


def arm(name, n, days, looks=None):
    if n == 0:
        return Arm(0, 0, (), (), 0., name in OLD)
    blocks = n//BLOCK
    if name in OLD:
        threshold = NORMAL.inv_cdf(1-ALPHA/(3*looks))
        return Arm(n, days, tuple(range(blocks//looks, blocks+1, blocks//looks)),
                   (threshold,)*looks, -threshold, True)
    grid, bonf, safe = thresholds(blocks)
    flat = NORMAL.inv_cdf(1-ALPHA/3)
    if name == "fixed":
        grid = (blocks,)
    h = dict(fixed=(flat,), peek=(flat,)*len(grid), bonf=bonf, adjacent=safe,
             guard=tuple(1.5*x for x in safe))[name]
    return Arm(n, days, grid, h, -1.5, False)


def plans(data, budget=BUDGET):
    pairs = allocate(data, budget)
    days = tuple(ceil(n/c) if n else 0 for n, c in zip(pairs, data["capacity"]))
    price = sum(cost(data, g, pairs[g], days[g]) for g in range(3))
    result = {k: Plan(tuple(arm(k, n, d) for n, d in zip(pairs, days)), price) for k in NEW}
    for k, fn in zip(OLD, (legacy.baseline, legacy.neyman, legacy.interim, legacy.solve)):
        saved = fn(data, {"budget_k": budget})
        result[k] = Plan(tuple(arm(k, r["pairs"], r["days"], r["looks"]) for r in saved["rows"]),
                         saved["committed"])
    return result

