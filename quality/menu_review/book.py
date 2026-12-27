"""Reconstruct markets, outside choices and incremental profits independently."""
from itertools import product
import math

import numpy as np

from . import TRAIN, DEV, STATES, require

SEASON = np.array([1, 1, 1.12, 1.24, 1.13, .94, .88, .91, .96, .90, .94, .98])
ENV = {
    "base": ([1,1,1], [1,1,1], 1., 1., 1.),
    "shift": ([1.6,1,.45], [1.9,1.55,1.2], 1.30, .85, 1.30),
    "reversal": ([.45,1,1.6], [.65,.75,.9], .70, 1.15, .70),
}
# Code 0 is an empty slot. Row zero corresponds to not opening at all.
MENUS = np.array([(0,0,0), *product(range(1,13), range(13,25), [0,*range(25,37)])])
FIXED = np.count_nonzero(MENUS, axis=1)*10200.
N = 1000


def features(seed):
    require(type(seed) is int and seed in (*TRAIN, *DEV), "development split only")
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0,)))
    rng.integers(4, size=N)
    inc = rng.lognormal(np.log(16000), .59, N).clip(2500, 220000).round(2)
    dig = rng.beta(2.1, 1.5, N)
    act = (.55*rng.beta(2, 2, N)+.45*dig+rng.normal(0,.09,N)).clip(0,1)
    spend = (inc*(.12+.55*act+rng.normal(0,.12,N)).clip(.01,.95)).round(2)
    bal = (inc*rng.lognormal(-.04+.4*act,.84,N)).round(2)
    seg = np.searchsorted([25000,65000], inc+bal, side="right")
    return inc, dig, act, spend, bal, seg


def future(seed):
    require(type(seed) is int and seed in (*TRAIN, *DEV), "development split only")
    r, b = [np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(i,))) for i in (2,3)]
    z = r.normal(0,.095)
    return (np.exp(r.normal(z-.27**2/2, .27, N)).clip(.3,2),
            np.exp(r.normal(-z-.31**2/2, .31, N)).clip(.3,2),
            np.exp(.18*b.standard_normal(N)-.18**2/2))


class Market:
    """Per-customer contribution before overhead from absolute choice flows."""
    def __init__(self, x, scene="base", shocks=(1.,1.,1.)):
        inc, dig, act, spend, bal, group = x
        pop, price, use, request, factor = ENV[scene]
        demand, sensitivity, cash = shocks
        self.group = group
        self.mass = np.take(pop,group).astype(float)
        self.mass *= N/self.mass.sum()
        intensity = use*request*demand*(.08+.42*act+.28*dig)
        activity = np.minimum(1., SEASON[:,None]*intensity)
        effort = activity.sum(axis=0)
        sensitivity = np.take(price,group)*sensitivity*(.063-.017*group-.004*dig)
        balance = bal*factor*cash
        common = .48*dig + .30*act + .30*np.log1p(inc/16000) + np.log(request*demand)
        # Existing services plus exit. Gross annual cash, not pre-netted odds.
        old = np.exp(act+.2-.2*dig)
        single = np.exp(.05+.5*dig)
        self.den = old+single+1
        self.income = 12*(old*(5+.0015*spend)+single*(1+.0012*spend))
        self.weight, self.revenue, self.paying = np.zeros((3,37,N))
        prices = ((15,25,39),(49,65,79),(95,119,149))
        limits = ((15000,30000),(45000,70000),(85000,120000))
        for tier in range(3):
            series = product(prices[tier], limits[tier], range(2))
            for index, (ticket, level, extra) in enumerate(series, 12*tier+1):
                fee = ticket*(balance < level)
                utility = (common - .68*abs(group-tier) - sensitivity*fee
                           + (.36+.29*tier+.34*extra)*effort/6)
                self.weight[index] = w = np.exp(utility)
                self.paying[index] = w*(fee > 0)
                reward = (10,25,48)[tier]*(1+.5*extra)
                increment = .009*.025*(2+tier+extra)*spend
                margin = (.0015*spend+fee-2-tier
                          + activity*(SEASON[:,None]*increment-reward))
                self.revenue[index] = margin.sum(axis=0)*w
        self.p_i = self.paying[MENUS[677]].sum(axis=0)/(
            self.den+self.weight[MENUS[677]].sum(axis=0))
        self.p = float(self.mass@self.p_i/N)

    def contributions(self, ids):
        a,b,c = MENUS[ids].T
        z = self.den+self.weight[a]+self.weight[b]+self.weight[c]
        money = self.income+self.revenue[a]+self.revenue[b]+self.revenue[c]
        return self.mass*(money/z-self.income/self.den)

    def values(self):
        # Slice across all three product slots to limit working memory.
        net = -FIXED.copy()
        for j in range(1, len(MENUS), 72):
            block = slice(j, j+72)
            net[block] += self.contributions(block).sum(axis=1)
        return net


def counts(n, p):
    """Bernoulli polynomial multiplication. No binomial PMF or log likelihood."""
    w = np.zeros(n+1)
    w[0] = 1.
    for j in range(n):
        w[1:j+2] = w[1:j+2]*(1-p) + w[:j+1]*p
        w[0] *= 1-p
    require(abs(math.fsum(w)-1) < 1e-12 and w.min() >= 0, "mass")
    return w


def history():
    shifts, odds = [], []
    for seed in TRAIN:
        x, latent = features(seed), future(seed)
        nominal = Market(x)
        base = nominal.values()
        for scene in STATES:
            m = Market(x,scene,latent)
            shifts.append(m.values()-base)
            odds.append((m.p/(1-m.p))/(nominal.p/(1-nominal.p)))
    return np.array(shifts), np.array(odds)
