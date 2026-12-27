"""Compare two preordered, finite families. This module never sees a study seed."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from pilots.reserves.robust import Robust, TOL

ALPHA, DELTA = .05, .025
CAL, EVAL = 1024, 2048
IDS = ("scalar", "conditional")


def expected_use(a, d):
    """E[min(1, a clip(exp(d-s²/2+sZ), .3, 2))]."""
    s = .27
    mu = d - s*s/2
    a = np.asarray(a, float)
    if (a < 0).any() or not np.isfinite(a).all() or not math.isfinite(d):
        raise ValueError("invalid utilization")
    cut = np.clip(1 / np.where(a == 0, .5, a), .3, 2.)
    lo, hi = (np.log(.3)-mu)/s, (np.log(cut)-mu)/s
    value = (.3*a*ndtr(lo) + a*np.exp(d)*(ndtr(hi-s)-ndtr(lo-s))
             + a*cut*ndtr(-hi))
    return np.where(.3*a >= 1, 1., value)


@dataclass(frozen=True)
class Plan:
    key: str
    picks: tuple[int, ...]
    value: float
    gap: float


def solve_grid(data):
    """Common LP/repair engine and objective. Reuse the planner with new resource rows."""
    model = Robust(data)
    offers = data["offers"]
    reg = np.array([o["region"] for o in offers])
    mask = np.arange(4)[:, None] == reg
    u = np.array([o.get("u", 0.) for o in offers])
    q = np.array([o.get("q", 0.) for o in offers])
    k = np.array([o["capital"] for o in offers])
    scale = k / (.31 + .69*q*u)
    nominal = mask * k
    c, r = data["capital_cap"], data["region_cap"]
    fixed = model.A[-2:].copy()

    def solve(key, common, upper):
        # Explicit nominal rows also hold when the conditional mean is below forecast.
        model.A = np.vstack([common.sum(axis=0) + upper - common, upper,
                             k, nominal, fixed])
        model.b = np.array([c]*4 + [r]*4 + [c] + [r]*4 + [data["loss_cap"], data["reviews"]])
        model.density = model.gain / np.maximum(1., model.A.max(axis=0))
        result = model.solve(seconds=4.)
        if result.status != "FEASIBLE" or result.upper is None or result.prices is None:
            raise RuntimeError("missing planner certificate")
        js = result.picks
        prices = np.array(result.prices)
        rents = np.zeros(model.n)
        for i, x in zip(model.ids, model.gain - prices @ model.A):
            rents[i] = max(rents[i], x)
        bound = prices @ model.b + rents.sum() - .02*c
        if (not np.isfinite([result.value, result.upper, bound]).all() or (prices < 0).any()
                or abs(bound-result.upper) > TOL or result.value > bound+TOL
                or len({offers[j]["id"] for j in js}) != len(js)
                or (model.A[:, js].sum(axis=1) > model.b + TOL).any()):
            raise ArithmeticError("invalid plan or bound")
        return Plan(key, tuple(js), result.value, float(bound-result.value))

    full = mask * (scale*(.31 + .69*q))
    fallback = solve("saturation", full, full)
    paths = {key: [] for key in IDS}
    for i in range(21):
        b, d = (36-i)/200, (30-i)/100
        scalar = nominal / (1-b)
        paths["scalar"].append(solve(f"b={b:.3f}", scalar, scalar))
        cold, hot = (mask * (scale*(.31 + .69*q*expected_use(u*f, d))) for f in (1.20, 1.45))
        paths["conditional"].append(solve(f"d={d:.2f}", cold, hot))
    return fallback, paths


def cutoff(n, alpha=ALPHA, delta=DELTA):
    """Largest certified event count. At equality reject the unsafe null."""
    if type(n) is not int or n <= 0 or not (0 < alpha < 1 and 0 < delta < 1):
        raise ValueError("invalid binomial parameters")
    j = int(binom.ppf(delta, n, alpha))
    return j if binom.cdf(j, n, alpha) <= delta else j-1


def prefix(counts, n=CAL, alpha=ALPHA, delta=DELTA):
    limit = cutoff(n, alpha, delta)
    for j, value in enumerate(counts):
        if type(value) is not int or not 0 <= value <= n:
            raise ValueError("invalid event count")
        if value > limit:
            return j
    return len(counts)


def loss_matrix(data, picks, demand):
    """M x 4 shortfalls, one column per possible hot region on the SAME draw."""
    rows = [data["offers"][j] for j in picks if data["offers"][j]["action"] != "review"]
    if not rows:
        return np.zeros((len(demand), 4))
    ids = np.array([o["id"] for o in rows])
    area = np.array([o["region"] for o in rows])
    delta = np.array([o["limit"] - data["profiles"][o["id"]]["old"] for o in rows])
    u = np.array([o["u"] for o in rows])
    q = np.array([o["q"] for o in rows])
    y = demand[:, ids] * u

    def capital(factor):
        k = .12*delta*(.31 + .69*q*np.minimum(1., y*factor))
        return np.column_stack([k[:, area == r].sum(axis=1) for r in range(4)])

    cold, hot = capital(1.20), capital(1.45)
    overall = cold.sum(axis=1, keepdims=True) + (hot-cold) - data["capital_cap"]
    excess = np.maximum(cold-data["region_cap"], 0.)
    local = excess.sum(axis=1, keepdims=True) - excess + np.maximum(hot-data["region_cap"], 0.)
    return np.maximum(overall, local)


def choose(data, fallback, paths, calibration):
    if calibration.shape != (CAL, len(data["profiles"])) or not np.isfinite(calibration).all():
        raise ValueError("invalid simulated shocks")
    selected, traces = {}, {}
    for name in IDS:
        passed, counts = [], []
        limit = cutoff(CAL)
        for item in paths[name]:
            e = loss_matrix(data, item.picks, calibration)
            count = int((e.max(axis=1) > TOL).sum())
            counts.append(count)
            if count > limit:
                break
            passed.append(item)
        best = max([*passed, fallback], key=lambda p: p.value)
        selected[name] = best.picks
        traces[name] = dict(selected=best.key, bound_gap=best.gap, counts=counts, passed=len(passed))
    return selected, traces
