"""Independent synthetic book and planning certificate, strictly on development seeds."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from math import fsum, isfinite

import numpy as np
from scipy.special import ndtr

from .gates import finite, require

N = 3000
C, R, EL, REVIEWS = 165000., 51150., 15000., 60
EPS = 1e-7
DEV = range(4201, 4231)
STEPS = ("saturation", *(f"b={(36-i)/200:.3f}" for i in range(21)),
         *(f"d={(30-i)/100:.2f}" for i in range(21)))
OLD = ("baseline", "reference", "candidate", "scenario_v2", "fixed_10")
PAIRS = ("scalar", "conditional")
METHODS = (*OLD, "saturation", "keep", *PAIRS,
           *(f"{name}_0{j}" for name in PAIRS for j in (2, 3, 4)))
WORLDS = ("base", "shift", "reversal")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def digest(obj):
    return sha256(canonical(obj)).hexdigest()


def same(actual, target, place="root", *, tolerance=EPS):
    """Exact structure, integer type and non-numeric labels. No relative tolerance."""
    if type(target) is dict:
        require(type(actual) is dict and set(actual) == set(target), place + " keys")
        for key, value in target.items():
            same(actual[key], value, f"{place}.{key}", tolerance=tolerance)
    elif type(target) is list:
        require(type(actual) is list and len(actual) == len(target), place + " size")
        for i, v in enumerate(target):
            same(actual[i], v, f"{place}[{i}]", tolerance=tolerance)
    elif type(target) is float:
        require(finite(actual) and isfinite(target) and abs(actual-target) <= tolerance,
                place + " amount")
    else:
        require(type(actual) is type(target) and actual == target, place + " value")


@dataclass(frozen=True)
class Book:
    ident: np.ndarray
    zone: np.ndarray
    delta: np.ndarray
    u: np.ndarray
    q: np.ndarray
    pd: np.ndarray
    lgd: np.ndarray
    info: np.ndarray
    capital: np.ndarray
    loss: np.ndarray
    net: np.ndarray
    regions: np.ndarray
    input_hash: str

    @property
    def review(self):
        return self.delta == 0

    def check(self, picks, method=""):
        require(type(picks) is list and len(picks) <= N and
                all(type(j) is int and 0 <= j < self.ident.size for j in picks),
                method + " malformed picks")
        require(picks == sorted(picks) and len(set(self.ident[picks])) == len(picks),
                method + " noncanonical or duplicate client")
        cap = self.capital[picks]
        factor = {"reference": .95, "fixed_10": .9}.get(method, 1.)
        areas = np.bincount(self.zone[picks], weights=cap, minlength=4)
        require(fsum(cap) <= C*factor + EPS and max(areas) <= R*factor + EPS, method + " capital")
        require(fsum(self.loss[picks]) <= EL + EPS and sum(self.review[picks]) <= REVIEWS,
                method + " EL or reviews")
        return float(fsum(self.net[picks]) - max(0., C-fsum(cap))/50)


def book(seed):
    require(type(seed) is int and seed in DEV, "development seed required")
    stream = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed).spawn(1)[0]))
    region = stream.integers(4, size=N)
    inc = stream.lognormal(np.log(16000), .59, N).clip(2500, 220000).round(2)
    digital = stream.beta(2.1, 1.5, N)
    act = (.55*stream.beta(2, 2, N) + .45*digital + stream.normal(0, .09, N)).clip(0, 1)
    spend = (inc * (.12 + .55*act + stream.normal(0, .12, N)).clip(.01, .95)).round(2)
    balance = (inc * stream.lognormal(-.04 + .4*act, .84, N)).round(2)
    segment = np.searchsorted([25000, 65000], inc+balance, side="right")
    risk = (.046 - .026*act - .009*np.log(inc/16000)
            + stream.normal(0, .017, N)).clip(.002, .15)
    stream.random(2*N)
    old = np.where(stream.random(N) < .32 + .36*act,
                   (inc*stream.uniform(.45, 2.4, N)).round(-2), 0.)
    h = sha256(b"RDL-21/1.0/P04-7138090")
    for key, arr in zip(("region", "segment", "income", "spend", "old", "activity", "risk"),
                        (region, segment, inc, spend, old, act, risk)):
        h.update(key.encode() + b"\0" + np.asarray(arr, dtype="<f8").tobytes())
    ids = np.flatnonzero((old > 0) & (inc - spend >= 2200) & (risk <= .066))
    who = np.repeat(ids, 3)
    ratio = np.tile([.20, .55, 0.], len(ids))
    change = 100 * np.floor(old[who]*ratio/100)
    room = np.minimum(2.6*inc[who]-old[who], 1.5*(inc[who]-spend[who]))
    good = (ratio == 0) | ((change > 0) & (change <= room))
    who, ratio, delta = who[good], ratio[good], change[good]
    u = np.minimum(.96, .17 + .59*act[who] + .10*ratio)
    q = .27 + .37 * (spend[who]/inc[who])
    pd = risk[who]*(1 + .9*ratio)
    lgd = .46 + .07*ratio
    info = 11 + 270*risk[who] - 5*act[who]
    exposure = delta*(.31 + .69*q*u)
    capital = .12*exposure
    loss = exposure*pd*lgd
    profit = .083*delta*q*u - .10*capital - loss - 9
    net = np.where(ratio == 0, info-12, profit)
    return Book(who, region[who], delta, u, q, pd, lgd, info, capital, loss,
                net, region, h.hexdigest())


def utilization(a, drift):
    """A call-spread identity for the truncated lognormal mean."""
    a = np.asarray(a, dtype=float)
    sigma = .27
    high = np.minimum(2., 1/np.where(a > 0, a, .5))

    def stop_loss(strike):
        z = (drift - .5*sigma**2 - np.log(strike)) / sigma
        return np.exp(drift)*ndtr(z+sigma) - strike*ndtr(z)

    return np.where(a*.3 >= 1, 1., a*(.3 + stop_loss(.3) - stop_loss(high)))


def capital_pair(b, key):
    def amount(w):
        return .12*b.delta*(.31 + .69*b.q*w)
    if key == "saturation":
        full = amount(1.)
        return full, full
    if key.startswith("b="):
        scaled = b.capital / (1-float(key[2:]))
        return scaled, scaled
    d = float(key[2:])
    return amount(utilization(1.2*b.u, d)), amount(utilization(1.45*b.u, d))


def certificate(b, item, key):
    require(type(item) is dict and set(item) ==
            {"key", "picks", "status", "plan_value_k", "upper_k", "prices"}, "plan schema")
    require(item["status"] == "FEASIBLE" and item["key"] == key, "plan status or order")
    picks = item["picks"]
    value = b.check(picks, key)
    same(item["plan_value_k"], value, key + " value")
    prices = item["prices"]
    require(type(prices) is list and len(prices) == 15 and all(finite(p) and p >= 0 for p in prices),
            "nonnegative finite prices")
    cold, hot = capital_pair(b, key)
    location = b.zone[picks]
    normal = np.bincount(location, weights=cold[picks], minlength=4)
    heavy = np.bincount(location, weights=hot[picks], minlength=4)
    require(max(heavy) <= R + EPS and max(heavy-normal) + fsum(normal) <= C + EPS,
            key + " design capacity")
    p = np.asarray(prices, dtype=float)
    with np.errstate(over="raise", invalid="raise"):
        paid = (cold * fsum(p[:4]) + (hot-cold)*p[b.zone] + hot*p[4+b.zone]
                + b.capital*(p[8]+p[9+b.zone]) + b.loss*p[13] + b.review*p[14])
        start = np.flatnonzero(np.r_[True, np.diff(b.ident) != 0])
        rents = np.maximum.reduceat(b.net + b.capital/50 - paid, start)
        intercept = (C*(fsum(p[:4])+p[8]-.02) + R*(fsum(p[4:8])+fsum(p[9:13]))
                     + p[13]*EL + p[14]*REVIEWS)
        upper = float(fsum(np.maximum(rents, 0.)) + intercept)
    same(item["upper_k"], upper, key + " upper")
    require(value <= upper + EPS, key + " impossible upper")
    return dict(value=value, upper=upper, gap=upper-value)


def validate_grid(b, plans):
    require(type(plans) is list and len(plans) == 43, "grid length")
    return [certificate(b, row, key) for row, key in zip(plans, STEPS, strict=True)]


def scenarios(seed, b, picks, scale=.095):
    """Same latent standardized normals for both score sensitivities."""
    require(type(seed) is int and seed in DEV, "development seed required")
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed).spawn(3)[2]))
    drift = scale * rng.standard_normal()
    z1, z2, z3 = rng.standard_normal((3, N))
    hot = int(rng.random()*4)
    ids = b.ident[picks]
    demand = np.exp(drift + .27*z1[ids] - .27**2/2).clip(.3, 2.)
    sensitivity = np.exp(-drift + .31*z2[ids] - .31**2/2).clip(.3, 2.)
    default = np.exp(drift/2 + .35*z3[ids] - .35**2/2).clip(.3, 2.)
    zones = b.zone[picks]
    review = b.review[picks]
    delta = b.delta[picks]
    fee = max(0., C-fsum(b.capital[picks])) / 50
    common = dict(fee_k=fee, plan_capital_k=fsum(b.capital[picks]),
                  plan_el_k=fsum(b.loss[picks]), reviews_count=int(sum(review)),
                  increases_count=int(sum(~review)))
    result = {}
    for name, direction in zip(WORLDS, (0, 1, -1)):
        shifted = demand * (1 + direction*np.where(zones == hot, .45, .20))
        drawn = delta*b.q[picks]*np.minimum(1., b.u[picks]*shifted)
        exposure = .31*delta + .69*drawn
        cap = .12*exposure
        losses = exposure*b.lgd[picks]*np.minimum(1., b.pd[picks]*default)
        revenue = np.where(review, b.info[picks]*sensitivity - 12,
                           .083*drawn - .10*cap - 9 - losses)
        net = fsum(revenue)
        regions = [fsum(cap[zones == area]) for area in range(4)]
        shortage = max(fsum(regions)-C, fsum(max(0., z-R) for z in regions))
        result[name] = dict(**common, score=net-fee-shortage, net_k=net,
                            shortfall_k=shortage, capital_k=fsum(regions),
                            el_k=fsum(losses), regions_k=regions)
    return result
