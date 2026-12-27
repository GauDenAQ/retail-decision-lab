"""The decision process. Public history and completed observation windows only."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor

import numpy as np

from pilots.refill.policy import Window, estimate
from research.early_service.policy import validate
from studies.inventory.forecast import fit

from . import STAGES, kernel


@dataclass(frozen=True)
class Rule:
    """A factorial experiment: price carried inventory and share the week-two decision."""
    price: int
    carry: bool
    share: bool
    high_pct: int = 50

    def __post_init__(self):
        if (type(self.price) is not int or not 12 <= self.price <= 1000
                or type(self.high_pct) is not int or not 1 <= self.high_pct <= 99
                or type(self.carry) is not bool or type(self.share) is not bool):
            raise ValueError("Unsupported rule")

    @property
    def name(self):
        return f"p{self.price}-w{self.high_pct}-c{int(self.carry)}-s{int(self.share)}"


def observations_at(data, start, remaining, history):
    if (type(start) is not int or start not in STAGES[:-1]
            or type(remaining) is not int or not 0 <= remaining <= 604
            or not isinstance(history, (tuple, list)) or len(history) != STAGES.index(start)):
        raise ValueError("Unobserved time or invalid quota")
    stock = np.asarray(data["initial"], dtype=np.int64)
    minimum = 0
    for i, window in enumerate(history):
        expected = (len(stock), STAGES[i+1]-STAGES[i])
        if not isinstance(window, Window):
            raise ValueError("Only past availability and served volume")
        buy, sell = window.available, window.served
        if (not all(isinstance(a, np.ndarray) and a.shape == expected and a.dtype.kind in "iu"
                    and np.all(a >= 0) for a in (buy, sell)) or np.any(sell > buy)
                or np.any(buy > np.asarray(data["capacities"])[:, None])):
            raise ValueError("Invalid daily movements")
        for a, b in zip(buy.T, sell.T):
            if np.any(a < stock):
                raise ValueError("Inventory withdrawal before demand")
            minimum += int(np.count_nonzero(a > stock))
            stock = a.astype(np.int64) - b.astype(np.int64)
    possible = sum(int(np.count_nonzero(w.available)) for w in history)
    if not minimum <= 604-remaining <= possible:
        raise ValueError("Quota cannot explain history")
    return stock


def signal(mu, history, lo, hi):
    past = Window(np.hstack([w.available for w in history])[:, lo:hi],
                  np.hstack([w.served for w in history])[:, lo:hi])
    return estimate(mu[:, lo:hi], past, censored=True)


def branches(start, mean, history, share):
    """N, Q, H are forecasting hypotheses, never environment inputs."""
    if start == 0:
        return "NQH", []
    earlier = signal(mean, history, 0, min(7,start))
    if start == 10:
        newest = signal(mean, history, 7, 10)
        if earlier < .75:
            return ("Q" if newest < 1. else "H"), [earlier, newest]
        return "N", [earlier, newest]
    if earlier < .75:
        return ("H" if start == 7 and not share else "QH"), [earlier]
    return "N", [earlier]


class Planner:
    """Precompute public transition laws and conditional values, scoped to one opening profile."""

    def __init__(self, data, price, high_pct):
        validate(data)
        Rule(price, True, True, high_pct)
        self.data = data
        self.cap = np.asarray(data["capacities"])
        self.price, self.high = price, high_pct
        self.mean = fit(data["history"]).mean
        self.closed = kernel.terminal(self.cap, data["terminal"])
        self.zero = kernel.blank(self.cap)
        self.edges, self.nodes = {}, {}

    def law(self, mode, day):
        rate = 1. if mode == "N" else (.4 if day < 7 or mode == "Q" else 1.6)
        key = day, rate
        if key not in self.edges:
            self.edges[key] = kernel.transitions(self.mean[:, day]*rate, int(self.cap.max())+1)
        return self.edges[key]

    def after(self, start, mode, shadow):
        """Value for all possible opening stocks at a later decision, before actual sales."""
        if start == 14:
            return self.closed
        # A quiet first week does not separate Q from H at the day-4 or day-7 decisions.
        group = "QH" if start < 10 and mode != "N" else mode
        key = start, group, shadow
        if key not in self.nodes:
            node = self.make(start, group, shadow, True)
            self.nodes[key] = node.continuation()
        return self.nodes[key][group.index(mode)]

    def states(self, start, group, shadow, carry):
        stop = STAGES[STAGES.index(start)+1]
        high = self.high/100.
        probs = {"NQH": (.5, .5*(1-high), .5*high), "QH": (1-high, high)}.get(group, (1.,))
        states = []
        for mode, weight in zip(group, probs, strict=True):
            nxt = self.zero if start == 0 and not carry else self.after(stop, mode, shadow)
            laws = tuple(self.law(mode, t) for t in range(start, stop))
            price, surcharge = (12, 0) if mode == "Q" else (self.price, shadow)
            states.append(kernel.State(weight, price, 25+surcharge, laws, nxt))
        return states

    def make(self, start, group, shadow, carry):
        return kernel.menus(self.cap, self.states(start, group, shadow, carry))

    def reserve(self, start, group, stock, remaining):
        """A small price search. Only the number of executable visits is a hard constraint."""
        if start == 10:
            return 0., remaining, []
        probes = []
        def probe(extra):
            node = self.make(start, group, extra, True)
            now, projected = node.quote(stock)
            pressure = max(projected)
            probes.append((extra, now, pressure))
            return pressure

        if probe(0.) > remaining:
            lo, hi = 0., self.price/4.
            while probe(hi) > remaining and hi < self.price*4:
                lo, hi = hi, 2*hi
            for _ in range(3):
                middle = .5*(lo+hi)
                if probe(middle) > remaining:
                    lo = middle
                else:
                    hi = middle
        extra, now, pressure = min(probes, key=lambda point: (
            abs(point[2]-remaining), point[2] > remaining, point[0]))
        if pressure > remaining:
            now = floor(now*remaining/pressure+.5)
        return extra, min(remaining, now), probes

    def select(self, rule, start, remaining, observations):
        if (rule.price, rule.high_pct) != (self.price, self.high):
            raise ValueError("Misaligned settings")
        stock = observations_at(self.data, start, remaining, observations)
        group, signals = branches(start, self.mean, observations, rule.share)
        shadow, quota, probes = self.reserve(start, group, stock, remaining)
        states = self.states(start, group, shadow, rule.carry)
        offers = kernel.menus(self.cap, states)
        _, before, _ = kernel.commit(offers, stock, quota)
        for _ in range(2):
            offers = kernel.sweep(self.cap, states, offers, stock)
        matrix, price, expected = kernel.commit(offers, stock, quota)
        if price > before:
            raise ArithmeticError("The selected portfolio did not improve weakly")
        rows = [dict(id=int(i), day=start+int(t), target=int(matrix[i, t]))
                for t, i in zip(*np.nonzero(matrix.T))]
        return rows, dict(group=group, signals=list(map(float, signals)), quota=quota, shadow=shadow,
                          before_micro_k=before,
                          projected_micro_k=price, expected=list(expected), probes=[list(x) for x in probes])


def select(data, rule, start, remaining, observations):
    """Public API. The result contains executable dates in exactly the current block."""
    return Planner(data, rule.price, rule.high_pct).select(rule, start, remaining, observations)
