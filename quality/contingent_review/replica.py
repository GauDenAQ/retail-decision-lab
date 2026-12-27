"""Rebuild restricted P13 schedules without importing any of the authors' optimizers."""
from dataclasses import dataclass
from math import comb, floor
import numpy as np

from . import TIMES, require


@dataclass
class Law:
    move: np.ndarray
    end: np.ndarray
    lost: np.ndarray


def transition(mu, width):
    """NB(12) by its closed-form mass. Censored tails end at zero stock."""
    m = np.asarray(mu, dtype=float)[:, None]
    levels = np.arange(width)
    factor = np.asarray([comb(int(y)+11, 11) for y in levels], float)
    pmf = factor * (12/(12+m))**12 * (m/(12+m))**levels
    y, z = np.tril_indices(width, -1)
    matrix = np.zeros((len(m), width, width))
    # Positive post-sale inventory z+1 requires demand y-z-1.
    matrix[:, y, z+1] = pmf[:, y-z-1]
    matrix[:, :, 0] = np.maximum(0., 1.-np.sum(matrix[:, :, 1:], axis=2))
    # E[(y-X)+] = sum_{j=0}^{y-1} F(j).
    held = np.zeros((len(m), width))
    held[:, 1:] = pmf[:, :-1].cumsum(1).cumsum(1)
    return Law(matrix, held, (held+(m-levels)).clip(min=0))


def allocate(calendars, expected, stock, quota):
    """Bounded min-cost DP with at-most budgets and a packed secondary trip count."""
    n, options, days = calendars.shape
    budgets = min(int(quota), n*days)
    price = np.rint(expected[np.arange(n), stock]*1_000_000).astype(np.int64)
    require(budgets >= 0 and price.min() >= 0 and
            int(price.max())*n*(budgets+1)+budgets < 2**63-1, "scaled range")
    use = np.count_nonzero(calendars, axis=2)
    require(np.all(use[:, 0] == 0), "missing no-visit option")
    before = np.zeros(budgets+1, dtype=np.int64)
    trace = np.empty((n, budgets+1), dtype=np.int16)
    for i in range(n):
        now = before + price[i, 0]*(budgets+1)
        trace[i] = 0
        for k in range(1, min(days, budgets)+1):
            candidates = np.flatnonzero(use[i] == k)
            if not len(candidates):
                continue
            tag = candidates[np.argmin(price[i, candidates])]
            proposed = before[:-k] + price[i, tag]*(budgets+1) + k
            chosen = proposed < now[k:]
            trace[i, k:][chosen] = tag
            np.minimum(proposed, now[k:], out=now[k:])
        before = now
    best, trips = divmod(int(before[-1]), budgets+1)
    selected = np.zeros(n, np.int64)
    balance = budgets
    for i in reversed(range(n)):
        selected[i] = trace[i, balance]
        balance -= int(use[i, selected[i]])
    require(budgets-balance == trips and best == sum(int(price[i, j])
            for i, j in enumerate(selected)), "allocation recovery")
    return best, selected


@dataclass
class Branch:
    mode: str
    weight: float
    trip: float
    shortage: int
    laws: list[Law]
    tail: tuple


def distributions(grid, stock, laws):
    """Forward propagation of the probability that arrives before each booking."""
    n, options, days = grid.shape
    width = laws[0].move.shape[1]
    initial = np.zeros((n, width, options))
    initial[np.arange(n), stock] = 1
    masses = [initial]
    y = np.arange(width)[None, :, None]
    for day in range(days-1):
        level = grid[:, None, :, day]
        new = np.where(level < y, masses[-1], 0.)
        np.put_along_axis(new, level, np.sum(masses[-1]-new, axis=1, keepdims=True), axis=1)
        masses.append(laws[day].move.swapaxes(1, 2) @ new)
    return masses


def optimize(cap, branches, grid=None, stock=None):
    """First build date subsets, then (if grid supplied) update booked levels only."""
    n = len(cap)
    days = len(branches[0].laws)
    width = max(cap)+1
    y = np.arange(width)[None, :, None]
    eligible = (y > 0) & (y <= cap[:, None, None])
    repair = grid is not None
    if repair:
        prior = [distributions(grid, stock, b.laws) for b in branches]
        result = grid.copy()
    else:
        result = np.zeros((n, 1, days), np.int16)
    cash = [b.tail[0][..., None] for b in branches]
    load = [b.tail[1][..., None] for b in branches]
    for day in reversed(range(days)):
        forecast = []
        for j, b in enumerate(branches):
            law = b.laws[day]
            stage = (law.end+b.shortage*law.lost)[..., None]
            cash[j] = stage + law.move @ cash[j]
            load[j] = law.move @ load[j]
            q = cash[j]
            if repair:
                # Every potential target receives an average over the original opening
                # stock distribution. The suffix has already been revised.
                freq = prior[j][day]
                above = (freq*q)[:, ::-1].cumsum(axis=1)[:, ::-1]
                q = q*freq.cumsum(axis=1) + np.pad(above[:, 1:], ((0,0),(0,1),(0,0)))
            forecast.append(b.weight*q)
        forecast = sum(forecast)
        target = np.argmin(np.where(eligible, forecast, np.inf), axis=1)
        if repair:
            old = result[:, :, day]
            a = np.take_along_axis(forecast, old[:, None], axis=1)[:, 0]
            b = np.take_along_axis(forecast, target[:, None], axis=1)[:, 0]
            target = np.where((old > 0) & (b < a-1e-8), target, old)
            result[:, :, day] = target
        else:
            booked = result.copy()
            booked[:, :, day] = target
            result = np.concatenate([result, booked], axis=1)
        look = np.maximum(y, target[:, None])
        for j, b in enumerate(branches):
            move = (target[:, None] > 0).astype(float)
            revised = np.take_along_axis(cash[j], look, axis=1) + b.trip*move
            visits = np.take_along_axis(load[j], look, axis=1) + move
            if repair:
                cash[j], load[j] = revised, visits
            else:
                cash[j] = np.concatenate([cash[j], revised], axis=2)
                load[j] = np.concatenate([load[j], visits], axis=2)
    combined = sum(b.weight*v for b, v in zip(branches, cash, strict=True))
    return result, combined, cash, load


class Planner:
    """Per-observation planner. No seed, future requests, or saved schedule arguments."""

    def __init__(self, public, mean):
        self.cap = np.asarray(public["capacities"])
        self.mean = mean
        self.n = len(self.cap)
        self.index = np.arange(self.n)
        self.width = max(self.cap)+1
        zero = np.zeros((self.n, self.width))
        self.zero = zero, zero
        self.end = 12*np.maximum(0., np.array(public["terminal"])[:, None]-np.arange(self.width)), zero
        self.laws, self.continuation, self.memo = {}, {}, {}

    def law(self, mode, day):
        factor = 1. if mode == "N" else 1.6 if mode == "H" and day >= 7 else .4
        key = factor, day
        if key not in self.laws:
            self.laws[key] = transition(self.mean[:, day]*factor, self.width)
        return self.laws[key]

    def branches(self, day, group, price, percent, shadow, carry):
        stop = TIMES[TIMES.index(day)+1]
        weights = {"QH": (100-percent, percent), "NQH": (100, 100-percent, percent)}
        probabilities = weights.get(group, (100,))
        result = []
        for mode, mass in zip(group, probabilities, strict=True):
            if day == 0 and not carry:
                tail = self.zero
            elif stop == 14:
                tail = self.end
            else:
                future = "QH" if mode != "N" and stop < 10 else mode
                key = stop, future, price, percent, shadow
                if key not in self.continuation:
                    tree = self.branches(stop, future, price, percent, shadow, True)
                    _, quotes, cash, count = optimize(self.cap, tree)
                    cheapest = quotes.argmin(axis=2)[:, :, None]
                    cut = lambda m: np.take_along_axis(m, cheapest, 2)[:, :, 0]
                    self.continuation[key] = [(cut(a), cut(b)) for a, b in zip(cash, count, strict=True)]
                tail = self.continuation[key][future.index(mode)]
            laws = [self.law(mode, d) for d in range(day, stop)]
            costs = (25., 12) if mode == "Q" else (25.+shadow, price)
            result.append(Branch(mode, mass/sum(probabilities), *costs, laws, tail))
        return result

    def reserve(self, day, group, price, percent, stock, left):
        if day == 10:
            return 0., left, []
        points = []

        def probe(shadow):
            branches = self.branches(day, group, price, percent, shadow, True)
            calendars, fees, _, trips = optimize(self.cap, branches)
            tags = fees[self.index, stock].argmin(1)
            now = int(np.count_nonzero(calendars[self.index, tags]))
            load = max(float(v[self.index, stock, tags].sum()) for v in trips)
            points.append([shadow, now, load])
            return load
        if probe(0.) > left:
            a, b = 0., price/4
            while probe(b) > left and b < price*4:
                a, b = b, b*2
            for _ in range(3):
                mid = (a+b)/2
                if probe(mid) > left:
                    a = mid
                else:
                    b = mid
        shadow, now, predicted = sorted(points, key=lambda p: (
            abs(p[2]-left), p[2]>left, p[0]))[0]
        scaled = floor(.5 + now*left/predicted) if predicted > left else now
        return shadow, min(left, scaled), points

    def solve(self, stock, day, left, group, rule):
        price, percent, carry, _ = rule
        key = tuple(stock), day, left, group, price, percent, bool(carry and day == 0)
        if key not in self.memo:
            shadow, quota, probes = self.reserve(day, group, price, percent, stock, left)
            states = self.branches(day, group, price, percent, shadow, carry)
            grid, fees, _, _ = optimize(self.cap, states)
            before, _ = allocate(grid, fees, stock, quota)
            for _ in range(2):
                original = grid
                grid, fees, _, loads = optimize(self.cap, states, grid, stock)
                require(np.array_equal(grid > 0, original > 0), "revised visit dates")
            total, tags = allocate(grid, fees, stock, quota)
            require(total <= before, "forecast worse after repair")
            selected = grid[self.index, tags]
            trips = [float(v[self.index, stock, tags].sum()) for v in loads]
            rows = [dict(day=day+t, id=i, target=int(level))
                    for t, column in enumerate(selected.T)
                    for i, level in enumerate(column) if level]
            details = dict(quota=quota, shadow=shadow, probes=probes, expected=trips,
                           before_micro_k=before, projected_micro_k=total)
            self.memo[key] = rows, details
        return self.memo[key]
