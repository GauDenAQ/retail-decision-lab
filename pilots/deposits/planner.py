"""Finite ambiguity in the curve distribution, conditional on a common normal factor."""

from dataclasses import dataclass
import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.special import ndtri, ndtr, roots_hermitenorm

from . import population as p


@dataclass(frozen=True)
class Program:
    labels: tuple
    use: np.ndarray  # (resources, choices), integer numerators
    limits: np.ndarray
    raw: np.ndarray  # (adversary curves, choices)
    volume: np.ndarray  # (factor nodes x maturities, choices)
    quota: np.ndarray
    price: np.ndarray  # (adversary curves, factor nodes x maturities)

    def score(self, columns):
        j = list(columns)
        extra = np.maximum(self.volume[:, j].sum(axis=1) - self.quota, 0.0)
        return float(np.min(self.raw[:, j].sum(axis=1) - self.price @ extra))

    def feasible(self, columns):
        j = list(columns)
        return len({self.labels[c][0] for c in j}) == len(j) and bool(
            np.all(self.use[:, j].sum(axis=1) <= self.limits)
        )


def build(q, *, curves=True, common=True, robust=p.ROBUST):
    """Construct every group option vector. No sampled future event enters the program."""
    if type(curves) is not bool or type(common) is not bool or not 0 <= robust <= 1:
        raise ValueError("Invalid pilot switches")
    if curves:
        mixtures = (1 - robust) * np.array(p.MASS)[None, :] + robust * np.eye(
            len(p.CURVES)
        )
        spreads = mixtures @ np.array(p.CURVES)
    else:
        spreads = np.array([p.CURVES[0]], float)
    if common:
        nodes, weights = roots_hermitenorm(5)
        weights /= weights.sum()

        def renew(prob):
            return ndtr(
                (ndtri(prob)[None, :] - math.sqrt(p.RHO) * nodes[:, None])
                / math.sqrt(1 - p.RHO)
            )
    else:
        weights = np.ones(1)

        def renew(prob):
            return prob[None, :]

    m = len(weights)
    prices = (weights[None, :, None] * (spreads[:, None, :] + p.IDLE_BP)).reshape(
        len(spreads), -1
    )
    group = np.unique(q.group)
    labels = tuple((int(g), t, b) for g in group for t in p.TERMS for b in p.BP)
    use = np.zeros((4, len(labels)), np.int64)
    volume = np.zeros((m * 3, len(labels)))
    raw = np.zeros((len(spreads), len(labels)))
    before = renew(q.p0)

    # Aggregate one option for every group in a single pass.
    def aggregate(matrix):
        return np.stack(
            [np.bincount(q.group, weights=row, minlength=12)[group] for row in matrix]
        )

    available = np.minimum(q.balance, p.TRANSFER * q.cents) / p.CENT
    external = q.cents / p.CENT - available
    count = np.bincount(q.group, minlength=12)[group]
    total = np.array([q.cents[q.group == g].sum() for g in group], dtype=np.int64)
    contacts = count * p.CALL_CENTS
    for t, fit in enumerate(p.FIT):
        principal_days = q.cents * q.days[:, t]
        days_total = np.array(
            [principal_days[q.group == g].sum() for g in group], dtype=np.int64
        )
        for j, bp in enumerate(p.BP):
            columns = slice(3 * t + j, None, 9)
            use[0, columns] = bp * days_total + contacts * p.DEN
            use[t + 1, columns] = 100 * total
            after = renew(q.p0 - (1 - q.p0) * np.expm1(-bp * fit * q.elasticity))
            diff = after - before
            net = aggregate(diff * (external * q.days[:, t] / p.DEN))
            volume[t::3, columns] = net
            cost = aggregate(
                diff * (available * q.days[:, t] * p.CHEAP_BP / p.DEN)
            ) + aggregate(after * (bp * principal_days / (p.CENT * p.DEN)))
            raw[:, columns] = (
                spreads[:, t, None] * (weights @ net)
                - (weights @ cost)
                - contacts / p.CENT
            )
    return Program(labels, use, q.limits, raw, volume, np.tile(q.quota, m), prices)


def greedy(prog, name):
    """Integer feasible first-pass comparators using *nominal* marginal income."""
    if name == "baseline":
        return []
    out = []
    groups = sorted(set(g for g, t, b in prog.labels))
    if name == "uniform":
        for j, (_, t, b) in enumerate(prog.labels):
            if (t, b) == (6, 10) and prog.feasible(out + [j]):
                out.append(j)
    elif name in ("balance", "marginal"):
        whole = prog.use[1:].sum(axis=0)
        order = sorted(groups, key=lambda g: (-int(whole[9 * groups.index(g)]), g))
        for g in order:
            base = prog.score(out)
            available = []
            for j, label in enumerate(prog.labels):
                if name == "balance" and label[0] != g:
                    continue
                if prog.feasible(out + [j]):
                    gain = prog.score(out + [j]) - base
                    if gain > 0:
                        priority = gain if name == "balance" else gain / prog.use[0, j]
                        available.append((priority, gain, -j))
            if available:
                out.append(-max(available)[2])
            elif name == "marginal":
                break
    else:
        raise ValueError("Unknown policy")
    return sorted(out)


def envelope(prog, mix, cap_prices, resource_prices):
    """Lagrange upper bound valid even when the reported prices are not optimal."""
    H = prog.use / np.maximum(1, prog.limits[:, None])
    marks = mix @ prog.raw - cap_prices @ prog.volume - resource_prices @ H
    by_group = np.zeros(12)
    for (g, t, b), mark in zip(prog.labels, marks):
        by_group[g] = max(by_group[g], mark)
    return float(by_group.sum() + cap_prices @ prog.quota + resource_prices.sum())


def optimize(prog):
    """Solve the finite MILP and derive a separate checkable upper bound from its LP."""
    n = len(prog.labels)
    h = len(prog.quota)
    regimes = len(prog.price)
    groups = np.array([g for g, t, b in prog.labels])
    incumbent = []
    mix = np.full(regimes, 1 / regimes)
    costs = np.zeros(h)
    resources = np.zeros(4)
    # If no curve mixture benefits even before the excess penalty, omission dominates.
    keep = np.flatnonzero(
        (np.max(prog.raw, axis=0) > 0)
        & np.all(prog.use <= prog.limits[:, None], axis=0)
    )
    cols = len(keep)
    if n and cols:
        # x in {0,1}, e >= 0, z free. Currency is in thousands.
        H = prog.use[:, keep] / np.maximum(1, prog.limits[:, None])
        A = np.zeros((12 + 4 + h + regimes, cols + h + 1))
        A[:12, :cols] = groups[keep][None, :] == np.arange(12)[:, None]
        A[12:16, :cols] = H
        A[16 : 16 + h, :cols] = prog.volume[:, keep]
        A[16 : 16 + h, cols:-1] = -np.eye(h)
        A[-regimes:, :cols] = -prog.raw[:, keep]
        A[-regimes:, cols:-1] = prog.price
        A[-regimes:, -1] = 1.0
        rhs = np.r_[np.ones(16), prog.quota, np.zeros(regimes)]
        lower = np.r_[np.zeros(cols + h), -np.inf]
        # Group inequalities imply x<=1 in the LP.
        upper = np.full(cols + h + 1, np.inf)
        c = np.r_[np.zeros(cols + h), -1.0]
        opts = dict(
            threads=1,
            primal_feasibility_tolerance=1e-9,
            dual_feasibility_tolerance=1e-9,
        )
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="Unrecognized options detected: .*threads.*"
            )
            lp = linprog(
                c,
                A,
                rhs,
                bounds=np.column_stack((lower, upper)),
                method="highs-ds",
                options=opts,
            )
            if not lp.success:
                raise RuntimeError("Deposit relaxation failed")
            y = np.maximum(-lp.ineqlin.marginals, 0)
            mix = y[-regimes:] / y[-regimes:].sum()
            costs = np.minimum(y[16 : 16 + h], mix @ prog.price)
            resources = y[12:16]
            upper[:cols] = 1
            integer = milp(
                c,
                bounds=Bounds(lower, upper),
                constraints=LinearConstraint(A, -np.inf, rhs),
                integrality=np.r_[np.ones(cols), np.zeros(h + 1)],
                options={
                    **opts,
                    "mip_rel_gap": 0.0,
                    "mip_abs_gap": 1e-7,
                    "mip_feasibility_tolerance": 1e-9,
                    "node_limit": 50000,
                },
            )
        if not integer.success or integer.x is None:
            raise RuntimeError("Deposit MILP did not finish")
        incumbent = keep[integer.x[:cols] > 0.5].tolist()
        if (
            not prog.feasible(incumbent)
            or abs(prog.score(incumbent) + integer.fun) > 1e-5
        ):
            raise RuntimeError(
                "Integer solution disagrees with the exact budget or objective"
            )
    bound = envelope(prog, mix, costs, resources)
    if not prog.feasible(incumbent) or not prog.score(incumbent) <= bound + 1e-5:
        raise RuntimeError("Invalid objective or upper bound")
    return incumbent, dict(
        mixture=mix.tolist(),
        quota_prices=costs.tolist(),
        resource_prices=resources.tolist(),
        upper=bound,
    )


def emit(prog, columns, certificate=None):
    if not prog.feasible(columns):
        raise ValueError("Invalid plan")
    rows = [
        dict(zip(("group", "months", "bp"), prog.labels[j])) for j in sorted(columns)
    ]
    return dict(rows=rows, objective=prog.score(columns), certificate=certificate)


def choose(q):
    ref = build(q, curves=False, common=False)
    robust = build(q)
    decisions = {name: emit(ref, greedy(ref, name)) for name in p.POLICIES[:4]}
    decisions["reference"] = emit(ref, *optimize(ref))
    decisions["candidate"] = emit(robust, *optimize(robust))
    return decisions
