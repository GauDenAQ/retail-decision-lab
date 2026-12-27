"""Independent P02 oracle using odds relative to all outside choices and monthly flows."""

from itertools import product

import numpy as np

# This copy of the grid and states is transcribed from the protocol and P02 model.
NAMES = ("baseline", "reference", "candidate", "guard", "worst")
SEASON = (1.0, 1.0, 1.12, 1.24, 1.13, 0.94, 0.88, 0.91, 0.96, 0.90, 0.94, 0.98)
PRICES = ((15, 25, 39), (49, 65, 79), (95, 119, 149))
LIMITS = ((15_000, 30_000), (45_000, 70_000), (85_000, 120_000))
UNIT_COST = (10, 25, 48)
BASE = ((1, 1, 1), (1, 1, 1), 1, 1, 1)
PLAN = (
    BASE,
    ((1.4, 1, 0.75), (1.55, 1.35, 1.2), 0.9, 0.9, 0.8),
    ((1.4, 1, 0.75), (1.55, 1.35, 1.2), 1.25, 0.9, 1.25),
    ((0.75, 1, 1.4), (0.8, 0.85, 0.9), 1.3, 1.1, 1.25),
    ((1, 1, 1), (1.25, 1.25, 1.25), 1.5, 1, 1.45),
    ((0.75, 1, 1.4), (0.8, 0.85, 0.9), 0.8, 1.1, 0.8),
)
CASES = dict(
    base=BASE,
    shift=((1.6, 1, 0.45), (1.9, 1.55, 1.2), 1.3, 0.85, 1.3),
    reversal=((0.45, 1, 1.6), (0.65, 0.75, 0.9), 0.7, 1.15, 0.7),
)
# 0 means 'no third package'. It has no odds, costs or contribution.
PRODUCTS = [None] + [
    dict(tier=t + 1, fee=float(price), waiver=float(limit), benefit=level)
    for t in range(3)
    for price, limit, level in product(PRICES[t], LIMITS[t], (1, 2))
]
GRID = list(product(range(1, 13), range(13, 25), [0, *range(25, 37)]))
GUARDED = [
    i
    for i, (a, b, _) in enumerate(GRID)
    if PRODUCTS[a]["fee"] <= 25
    and PRODUCTS[b]["fee"] <= 65
    and PRODUCTS[a]["waiver"] <= 15_000
    and PRODUCTS[b]["waiver"] <= 45_000
]


def rows(i):
    return [PRODUCTS[p].copy() for p in GRID[i] if p]


def make_future(seed, n):
    """Recreate the documented hidden effects without reading the shared world truth."""
    _, _, effects, events = np.random.SeedSequence(seed).spawn(4)
    rng = np.random.default_rng(effects)
    drift = rng.normal(0, 0.095)
    demand, sensitivity = [
        np.clip(np.exp(rng.normal(d - 0.5 * s * s, s, n)), 0.3, 2)
        for d, s in [(drift, 0.27), (-drift, 0.31)]
    ]
    balance = np.exp(np.random.default_rng(events).normal(-0.0162, 0.18, n))
    return demand, sensitivity, balance


class Book:
    def __init__(self, x, state, future=(1, 1, 1)):
        mix, elasticity, usage, request, cash = state
        d, fee_factor, fluctuation = future
        seg = x["segment"]
        self.n = n = len(seg)
        mass = np.asarray(mix, dtype=float)[seg]
        self.mass = mass / mass.mean()
        self.income = x["income"]
        b = x["balance"] * cash * fluctuation
        a = x["activity"]
        dig = x["digital"]
        spend = x["spend"]
        demand = request * d
        beta = (
            np.asarray(elasticity)[seg]
            * fee_factor
            * (np.take((0.063, 0.046, 0.029), seg) - 0.004 * dig)
        )
        outside = np.stack([np.exp(a + 0.2 * (1 - dig)), np.exp(0.5 * dig + 0.05), np.ones(n)])
        self.mix = outside / outside.sum(axis=0)
        # Compare one monthly margin with the counterfactual of no launch.
        old = (5 + 0.0015 * spend) * self.mix[0] + (1 + 0.0012 * spend) * self.mix[1]
        potential = demand * usage * (0.08 + 0.42 * a + 0.28 * dig)
        visits = np.minimum(1, np.outer(SEASON, potential))
        active_months = visits.sum(axis=0)
        self.odds, self.margin, self.cost, self.payment = np.zeros((4, 37, n))
        self.lost = np.zeros((37, n), dtype=bool)
        preference = (
            np.exp(0.48 * dig + 0.3 * a)
            * (1 + self.income / 16_000) ** 0.3
            * demand
            / outside.sum(axis=0)
        )
        for j, item in enumerate(PRODUCTS[1:], 1):
            t = item["tier"] - 1
            u = item["benefit"] - 1
            threshold = item["waiver"]
            paid = (b < threshold) * item["fee"]
            self.lost[j] = (x["balance"] >= threshold) & (b < threshold)
            self.payment[j] = paid
            self.odds[j] = (
                preference
                * np.exp(-0.68 * abs(seg - t))
                * np.exp((0.36 + 0.29 * t + 0.34 * u) * active_months / 6)
                * np.exp(-paid * beta)
            )
            reward = UNIT_COST[t] * (1 + 0.5 * u) * visits
            self.cost[j] = reward.sum(axis=0)
            basic = 0.0015 * spend + paid - (2 + t) - old
            extra = 0.009 * 0.025 * (2 + t + u) * spend
            monthly = basic - reward + extra * visits * np.array(SEASON)[:, None]
            self.margin[j] = monthly.sum(axis=0)

    def surface(self):
        """Score all 1,872 menus. Broadcast by third-tier choice, not first-tier pair."""
        amounts = np.zeros((144, 13))
        stakes = self.odds * self.margin
        a, b = np.array(list(product(range(1, 13), range(13, 25)))).T
        den = 1 + self.odds[a] + self.odds[b]
        value = stakes[a] + stakes[b]
        for col, third in enumerate((0, *range(25, 37))):
            net = (value + stakes[third]) / (den + self.odds[third])
            amounts[:, col] = (net @ self.mass) - self.n * (2 + int(third != 0)) * 10.2
        return amounts.ravel()

    def detail(self, i):
        picks = list(GRID[i])
        odds = self.odds[picks]
        customers = self.mass / (1 + odds.sum(axis=0))
        outside = self.mix @ customers
        usage = odds * customers
        monthly = self.payment[picks]
        cash = (usage * monthly).sum(axis=0) * 12
        penalty = (usage * (monthly > 0.005 * self.income)).sum(axis=0)
        lost = (usage * self.lost[picks]).sum(axis=0)
        fixed = 10.2 * self.n * sum(bool(p) for p in picks)
        result = dict(
            score=float(np.sum(usage * self.margin[picks]) - fixed),
            new_customers=usage.sum(),
            tier1=usage[0].sum(),
            tier2=usage[1].sum(),
            tier3=usage[2].sum(),
            legacy=outside[0],
            unbundled=outside[1],
            inactive=outside[2],
            fees_k=cash.sum(),
            benefits_k=(usage * self.cost[picks]).sum(),
            overhead_k=fixed,
            waived=usage[monthly == 0].sum(),
            lost_waiver=lost.sum(),
        )
        for label, mask in (("watch", self.income < 9000), ("other", self.income >= 9000)):
            group = self.mass[mask].sum()
            result[label + "_mass"] = group
            result[label + "_lost_waiver"] = lost[mask].sum()
            result[label + "_high_fee"] = penalty[mask].sum()
            result[label + "_high_fee_pct"] = penalty[mask].sum() * 100 / group if group else None
            result[label + "_uptake_pct"] = usage[:, mask].sum() * 100 / group if group else None
            result[label + "_fees_per_profile_k"] = cash[mask].sum() / group if group else None
        return result


def solutions(sheet, *, include_defer=False):
    """Only for a counterfactual, add a zero-cost decision *before* computing all peaks."""
    if include_defer:
        sheet = np.column_stack([sheet, np.zeros(len(sheet))])
    peaks = sheet.max(axis=1)
    regret = np.max(peaks[:, None] - sheet, axis=0)
    floors = np.min(sheet, axis=0)
    whole = range(sheet.shape[1])
    guard = [*GUARDED, len(GRID)] if include_defer else GUARDED

    def best(loss, feasible):
        return min(feasible, key=lambda i: (round(float(loss[i]), 6), i))

    chosen = dict(
        baseline=GRID.index((5, 17, 0)),
        reference=best(-sheet[0], whole),
        candidate=best(regret, whole),
        guard=best(regret, guard),
        worst=best(-floors, whole),
    )
    return chosen, peaks, regret, floors
