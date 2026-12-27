"""Compact offer / labour flow model. All incumbent and bound arithmetic is integral."""

from __future__ import annotations

import math
from typing import NamedTuple

D = 1_000_000
MAX_PRICE = 10**18


class Choice(NamedTuple):
    offer: int
    client: int
    channel: int
    reserve: int
    minutes: int
    reward: int
    pool: int | None
    direct: int | None


def minutes(group):
    return 12 + 4 * (group % 3)


class Campaign:
    """Only the direct retention bonus depends on both offer and worker."""

    def __init__(self, problem):
        self.data = problem
        self.n = problem["n"]
        self.limits = [problem["budget"], *problem["capacity"], *(s["minutes"] for s in problem["staff"])]
        pools = [[] for _ in range(12)]
        for a, s in enumerate(problem["staff"]):
            for product in s["skills"]:
                group = 3 * s["region"] + product
                if s["minutes"] >= minutes(group):
                    pools[group].append(a)
        self.pools = pools
        blocked = set(problem["blocked"])
        offers = problem["offers"]
        self.prior = {offers[j]["client"]: (j, a) for j, a in problem["prior"]
                      if offers[j]["client"] not in blocked}
        cancel, change, swap = problem["penalties"]
        self.base = -cancel * len(self.prior)
        self.choices = []
        for j, o in enumerate(offers):
            i, c, b = o["client"], o["channel"], o["reserve"]
            if i in blocked or not self.limits[c + 1] or b > self.limits[0]:
                continue
            gain = o["gain"]
            old = self.prior.get(i)
            if old is not None:
                gain += cancel - (change if old[0] != j else 0)
            group = None
            if c == 0:
                group = 3 * o["region"] + o["product"]
                if not pools[group]:
                    continue
                if old is not None and old[0] == j and swap:
                    if gain > 0 and old[1] in pools[group]:
                        self.choices.append(Choice(j, i, c, b, o["minutes"], gain, None, old[1]))
                        if len(pools[group]) == 1:
                            continue
                    gain -= swap
            if gain > 0:
                self.choices.append(Choice(j, i, c, b, o["minutes"], gain, group, None))

    def score(self, rows):
        total = self.base
        cancel, change, swap = self.data["penalties"]
        for j, a in rows:
            offer = self.data["offers"][j]
            total += offer["gain"]
            old = self.prior.get(offer["client"])
            if old is not None:
                total += cancel
                total -= change if old[0] != j else swap if old[1] != a else 0
        return total


class Prices:
    """An arbitrary nonnegative price vector is valid, including all zeros."""

    def __init__(self, campaign, units):
        self.units = units
        self.proof = dict(budget=units[0], capacity=units[1:4], staff=units[4:])
        self.cheapest = [min((units[4 + a] for a in pool), default=0) for pool in campaign.pools]
        maxima = [0] * campaign.n
        margins = []
        for q in campaign.choices:
            v = D * q.reward - units[0] * q.reserve - units[1 + q.channel]
            if q.direct is not None:
                v -= units[4 + q.direct] * q.minutes
            elif q.pool is not None:
                v -= self.cheapest[q.pool] * q.minutes
            margins.append(v)
            maxima[q.client] = max(maxima[q.client], v)
        self.maxima = maxima
        self.margins = margins
        self.bound = D * campaign.base + sum(maxima) + sum(
            u * lim for u, lim in zip(units, campaign.limits)
        )
        self.ceiling = self.bound // D

    def staff_loss(self, group, a):
        return minutes(group) * (self.units[4 + a] - self.cheapest[group])


def prices(campaign, dual=None):
    zero = Prices(campaign, [0] * len(campaign.limits))
    if dual is None:
        return zero
    scaled = [max(0.0, min(MAX_PRICE, D * float(p))) for p in dual]
    best = zero
    seen = set()
    for cast in (round, math.floor, math.ceil):
        units = [cast(x) for x in scaled]
        # Budget rounding matters when a unit price applies to billions of dong.
        for b in (round(scaled[0]), math.floor(scaled[0]), math.ceil(scaled[0])):
            key = (b, *units[1:])
            if key in seen:
                continue
            seen.add(key)
            current = Prices(campaign, list(key))
            if current.bound < best.bound:
                best = current
    return best
