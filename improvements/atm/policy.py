"""Forecast and booking use public P13 inputs and completed windows only."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor, isfinite

import numpy as np
from scipy.special import gammainc, gammaln

from research.contingent_refill import kernel, policy as prior
from research.early_service.policy import validate
from studies.inventory.forecast import fit

from . import STAGES


@dataclass(frozen=True)
class Settings:
    price: int = 360
    opening: int | None = 154
    shrink: int = 55
    shape: float = 12
    weight: float = 0.5
    recent: float = 0.25
    urgency: float = 1.0
    late: float = 0.

    def __post_init__(self):
        if (type(self.price) is not int or not 12 <= self.price <= 1000
                or type(self.shrink) is not int or not 0 <= self.shrink <= 10000
                or self.opening is not None and (type(self.opening) is not int
                                                 or not 0 <= self.opening <= 604)):
            raise ValueError("Unsupported price, prior or opening quota")
        for value in (self.weight, self.recent, self.late, self.urgency, self.shape):
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("Expected finite numerical settings")
        if not (0 <= self.weight <= 1 and 0 <= self.late <= 1 and 0 <= self.recent <= 1
                and 0.5 <= self.urgency <= 1.5 and 0 < self.shape <= 1000):
            raise ValueError("Invalid weight, urgency or shape")


def rates(history, recent):
    baseline = fit(history).mean
    past = np.asarray(history)

    def level(x):
        return np.maximum(x, 0).sum(axis=1) / np.maximum(1, (x >= 0).sum(axis=1))

    q = (1 - recent) * level(past) + recent * level(past[:, -7:])
    season = baseline.sum(axis=0)
    return q[:, None] * season / (season.mean() or 1.)


def expectation(x, available, served):
    """E[D|D>=a] = x + a P(D=a)/P(D>=a) when a paid bundles emptied the machine."""
    exact = np.where(available > 0, served, x).astype(float)
    mask = (available == served) & (available > 0)
    lam = x[mask]
    a = available[mask].astype(float)
    tail = gammainc(a, lam)
    numerator = np.exp(a * np.log(np.maximum(lam, 1e-300)) - lam - gammaln(a + 1))
    ratio = np.divide(numerator, tail, where=tail > 1e-240, out=np.ones_like(lam))
    exact[mask] = lam + a * ratio
    return exact


def update(mean, history, shrink):
    if not history or not shrink:
        return mean
    available = np.hstack([w.available for w in history])
    served = np.hstack([w.served for w in history])
    exposure = mean[:, :available.shape[1]] * (available > 0)
    factor = np.ones((len(mean), 1))
    day = np.ones((1, available.shape[1]))
    for _ in range(6):
        obs = expectation(exposure * day * factor, available, served)
        day = obs.sum(axis=0) / np.maximum(1, (exposure * factor).sum(axis=0))
        factor = (shrink + obs.sum(axis=1, keepdims=True)) / (
            shrink + (exposure * day).sum(axis=1, keepdims=True))
    return factor * mean


class Block:
    """Construct a value curve for every initial stock with fixed full-refill dates."""

    def __init__(self, cap, mean, shape, penalty):
        self.cap = cap
        self.ix = np.arange(len(cap)), cap
        self.laws = [kernel.transitions(mu, int(cap.max()) + 1, shape=shape) for mu in mean.T]
        self.days = len(self.laws)
        self.edges = {}
        # Loss and holding up to (excluding) the next visit.
        for stop in range(1, self.days + 1):
            curve = np.zeros_like(self.laws[0].held)
            for day in reversed(range(stop)):
                law = self.laws[day]
                curve = law.held + penalty * law.lost + (law.mass @ curve[..., None])[..., 0]
                self.edges[day, stop] = curve

    def price(self, tail, trip):
        # At a booking, capacity is restored. The choice of the next appointment
        # therefore does not depend on any within-block observation.
        end = self.days
        values, counts = tail.value, tail.count
        best = {}
        for day in reversed(range(end)):
            law = self.laws[day]
            values = (law.mass @ values[..., None])[..., 0]
            counts = (law.mass @ counts[..., None])[..., 0]
            curve = self.edges[day, end] + values
            if day:
                v, k = curve[self.ix], counts[self.ix]
                for stop, (cost, trips) in best.items():
                    more = self.edges[day, stop][self.ix] + cost
                    k = np.where(more < v, trips, k)
                    v = np.minimum(v, more)
                best[day] = (v + trip, k + 1)
        k = counts
        for stop, (cost, trips) in best.items():
            more = self.edges[0, stop] + cost[:, None]
            k = np.where(more < curve, trips[:, None], k)
            curve = np.minimum(curve, more)
        more = curve[self.ix][:, None] + trip
        return kernel.Tail(np.minimum(curve, more), np.where(more < curve, k[self.ix][:, None] + 1, k))


def reserve(blocks, terminal, stock, left, price):
    # Solve the relaxed total-visit budget by bisection, retaining the closest quote.
    def trial(extra):
        tail = terminal
        for block in reversed(blocks[1:]):
            tail = block.price(tail, 25 + extra)
        active = blocks[0].price(tail, 25 + extra)
        projected = float(active.count[np.arange(len(stock)), stock].sum())
        return projected, tail, extra
    best = trial(0.)
    if best[0] > left:
        lo, hi = 0., price * 8.
        for _ in range(10):
            quote = trial((lo + hi) / 2)
            if quote[0] > left:
                lo = quote[2]
            else:
                hi = quote[2]
            if abs(quote[0] - left) < abs(best[0] - left):
                best = quote
    return best


class Planner:
    def __init__(self, data, settings):
        validate(data)
        if not isinstance(settings, Settings):
            raise ValueError("Unsupported policy configuration")
        self.data = data
        self.cfg = settings
        self.cap = np.asarray(data["capacities"])
        self.base = rates(data["history"], settings.recent)
        self.end = kernel.terminal(self.cap, data["terminal"])

    def select(self, start, left, history):
        stock = prior.observations_at(self.data, start, left, history)
        cfg = self.cfg
        group, signal = prior.branches(start, self.base, history, True)
        mean = update(self.base, history, cfg.shrink)
        modes = (("N", 1-cfg.weight), ("H", cfg.weight)) if not start else (
            ("H" if group == "QH" else group, 1.),)
        if start == 10 and group == "Q" and cfg.late:
            modes = (("Q", 1-cfg.late), ("H", cfg.late))
        stages = STAGES[STAGES.index(start):]
        states, projected, quotes = [], [], []
        for mode, mass in modes:
            if mass == 0.:
                continue
            multiplier = {"N": 1., "Q": .4, "H": np.where(np.arange(14) < 7, .4, 1.6)}[mode]
            cost = 12 if mode == "Q" else cfg.price
            forecast = mean * multiplier
            blocks = [Block(self.cap, forecast[:, i:j], cfg.shape, cost)
                      for i,j in zip(stages, stages[1:])]
            q, tail, extra = reserve(blocks, self.end, stock, left, cost) if start < 10 else (0., self.end, 0.)
            projected.append(q)
            quotes.append(extra)
            states.append(kernel.State(mass, cost, 25. + extra, tuple(blocks[0].laws), tail))
        offers = kernel.menus(self.cap, states)
        now, future = offers.quote(stock)
        if not start:
            quota = now if cfg.opening is None else cfg.opening
        elif start == 10:
            quota = left
        else:
            quota = max(0, min(left, floor(now + left - max(future) + 0.5)))
            if start == 7 and group == 'QH':
                quota = max(0, min(left, floor(cfg.urgency * quota + .5)))
        # Remove the active visits' shadow prices once enforcing the hard block quota.
        counts = np.count_nonzero(offers.calendars, axis=2)[:, None, :]
        offers.expected[:] -= counts * sum(s.mass * e for s,e in zip(states, quotes))
        quota = min(left, quota)
        matrix, _, _ = kernel.commit(offers, stock, quota)
        rows = [dict(id=int(i), day=start+int(t), target=int(matrix[i,t]))
                for t,i in zip(*np.nonzero(matrix.T))]
        return rows, dict(group=group, quota=quota, signal=list(map(float, signal)), quotes=quotes,
                          relaxed=projected, now=now, projected=list(future))
