"""Price-guided exact integer search by joining two lists of partial choices.

Uses the locked program coefficients. The LP supplies a feasible bound only.
Neither integer solutions nor optimality flags from a MILP solver enter the search.
"""

from dataclasses import dataclass
import warnings

import numpy as np
from scipy.optimize import linprog

from pilots.deposits import planner as old, population as p

# Sizing for <=12 groups of <=9 offers + omission. No timeout fallback.
BATCH = 16384
PAIR_LIMIT = 120_000_000
GUARD = 1e-7


@dataclass(frozen=True)
class Prices:
    mix: np.ndarray
    reserve: np.ndarray
    quota: np.ndarray
    upper: float
    loss: np.ndarray

    def certificate(self):
        return dict(
            mixture=self.mix.tolist(),
            quota_prices=self.quota.tolist(),
            resource_prices=self.reserve.tolist(),
            upper=self.upper,
        )


def prices(prog):
    """Direct envelope LP. Reprice *every* option, including dominated ones."""
    n = len(prog.labels)
    k, h = prog.price.shape
    group = np.array([g for g, _, _ in prog.labels], np.int64)
    scale = np.maximum(1, prog.limits)
    H = prog.use / scale[:, None]
    # [a: curve probabilities, u: capacities, v: excess, t: group envelopes].
    objective = np.r_[np.zeros(k), np.ones(4), prog.quota, np.ones(12)]
    A = np.zeros((n + h, len(objective)))
    A[:n, :k] = prog.raw.T
    A[:n, k : k + 4] = -H.T
    A[:n, k + 4 : k + 4 + h] = -prog.volume.T
    A[np.arange(n), k + 4 + h + group] = -1
    A[n:, :k] = -prog.price.T
    A[n:, k + 4 : k + 4 + h] = np.eye(h)
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="Unrecognized options detected: .*threads.*"
        )
        result = linprog(
            objective,
            A,
            np.zeros(n + h),
            A_eq=np.r_[np.ones(k), np.zeros(len(objective) - k)][None, :],
            b_eq=[1.0],
            method="highs-ds",
            options={
                "threads": 1,
                "presolve": False,
                "primal_feasibility_tolerance": 1e-9,
                "dual_feasibility_tolerance": 1e-9,
            },
        )
    if not result.success or result.x is None or not np.all(np.isfinite(result.x)):
        raise ArithmeticError("Price LP failed")
    x = np.maximum(0, result.x)
    if not x[:k].sum() > 0:
        raise ArithmeticError("Bad mixture")
    mix = x[:k] / x[:k].sum()
    u = x[k : k + 4]
    v = np.minimum(x[k + 4 : k + 4 + h], mix @ prog.price)
    # The LP objective itself is never used as a certificate.
    marks = mix @ prog.raw - u @ H - v @ prog.volume
    best = np.zeros(12)
    np.maximum.at(best, group, marks)
    upper = old.envelope(prog, mix, v, u)
    if not np.isfinite(upper) or upper < 0:
        raise ArithmeticError("Non-finite or negative envelope")
    # Omission for group g has index n+g and mark zero.
    return Prices(mix, u, v, upper, np.r_[best[group] - marks, best])


@dataclass(frozen=True)
class Half:
    rows: np.ndarray
    cost: np.ndarray
    loss: np.ndarray


def half(groups, use, loss, limits, radius):
    """Every prefix is nonnegative in both capacity use and reduced loss."""
    rows = np.empty((1, 0), np.int16)
    cost = np.zeros((1, 4), np.int64)
    gap = np.zeros(1)
    for options in groups:
        left, right = np.nonzero(gap[:, None] + loss[options] <= radius)
        appended = options[right]
        total = cost[left] + use[appended]
        keep = np.all(total <= limits, axis=1)
        left = left[keep]
        appended = appended[keep]
        rows = np.column_stack((rows[left], appended))
        cost = total[keep]
        gap = gap[left] + loss[appended]
    order = np.argsort(gap, kind="stable")
    return Half(rows[order], cost[order], gap[order])


def join(prog, tariff, groups, radius, stats):
    """Join by loss band, compute exact integer reserves, then settle full objectives."""
    n = len(prog.labels)
    use = np.vstack([prog.use.T, np.zeros((12, 4), np.int64)])
    a = half(groups[::2], use, tariff.loss, prog.limits, radius)
    b = half(groups[1::2], use, tariff.loss, prog.limits, radius)
    # For each left row, the eligible partners form a prefix of the right list.
    count = np.searchsorted(b.loss, radius - a.loss, side="right")
    offsets = np.r_[0, np.cumsum(count, dtype=np.int64)]
    total = int(offsets[-1])
    stats["pairs"] += total
    if stats["pairs"] > PAIR_LIMIT:
        raise ArithmeticError("Integer search incomplete, refusing to return a plan")
    price = tariff.reserve / np.maximum(1, prog.limits)
    # Evaluate only surviving pairs. Padding accounts for skipped groups.
    raw = np.pad(prog.raw.T, ((0, 12), (0, 0)))
    load = np.pad(prog.volume.T, ((0, 12), (0, 0)))
    best = 0.0
    winner = []
    for start in range(0, total, BATCH):
        slots = np.arange(start, min(total, start + BATCH), dtype=np.int64)
        left = np.searchsorted(offsets, slots, side="right") - 1
        right = slots - offsets[left]
        spare = prog.limits - a.cost[left] - b.cost[right]
        ok = np.all(spare >= 0, axis=1)
        # Charge only the mandatory remaining slack in the relaxed envelope.
        ok &= a.loss[left] + b.loss[right] + spare @ price <= radius
        if not np.any(ok):
            continue
        plans = np.hstack([a.rows[left[ok]], b.rows[right[ok]]])
        stats["priced"] += len(plans)
        excess = np.maximum(0, load[plans].sum(axis=1) - prog.quota)
        income = raw[plans].sum(axis=1) - excess @ prog.price.T
        values = income.min(axis=1)
        i = int(np.argmax(values))
        if values[i] > best:
            winner = sorted(int(j) for j in plans[i] if j < n)
            best = float(values[i])
    if not prog.feasible(winner) or abs(best - prog.score(winner)) > GUARD:
        raise ArithmeticError("Joined plan does not reconcile")
    return winner


def solve(prog):
    tariff = prices(prog)
    n = len(prog.labels)
    pool = {}
    for j, (g, t, b) in enumerate(prog.labels):
        pool.setdefault(g, [n + g]).append(j)
    groups = [np.array(o, np.int16) for o in pool.values()]
    # Threshold doubles until the best fully priced choice dominates all unvisited pairs.
    width = max(GUARD, tariff.upper / 256)
    winner = []
    stats = dict(bands=0, pairs=0, priced=0)
    while True:
        gap = tariff.upper - prog.score(winner)
        radius = min(width, gap) + 2 * GUARD
        stats["bands"] += 1
        current = join(prog, tariff, groups, radius, stats)
        if prog.score(current) > prog.score(winner):
            winner = current
        distance = tariff.upper - prog.score(winner)
        if distance < -GUARD:
            raise ArithmeticError("Integer objective exceeds envelope")
        if distance + GUARD <= radius:
            break
        width *= 2
    return winner, tariff.certificate(), stats


def choose(q):
    nominal = old.build(q, curves=False, common=False)
    robust = old.build(q)
    plans = {m: old.emit(nominal, old.greedy(nominal, m)) for m in p.POLICIES[:4]}
    for name, prog in (("reference", nominal), ("candidate", robust)):
        selected, cert, _ = solve(prog)
        plans[name] = old.emit(prog, selected, cert)
    return plans
