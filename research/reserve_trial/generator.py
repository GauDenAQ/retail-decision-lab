"""Synthetic P04 exposures. No simulation of scoring outcomes during preparation."""
from dataclasses import dataclass

import numpy as np

from studies.capital.api import model
from studies.capital.contract import fingerprint
from . import N, CAL, AUX, STREAMS, require


def prepare(seed):
    # First stream of retail_lab.world only. Preserve every draw in the original order.
    r = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0,)))
    region = r.integers(0, 4, N)
    income = np.round(np.clip(r.lognormal(np.log(16000), .59, N), 2500, 220000), 2)
    digital = r.beta(2.1, 1.5, N)
    activity = np.clip(.55*r.beta(2, 2, N) + .45*digital + r.normal(0, .09, N), 0, 1)
    spend = np.round(income*np.clip(.12 + .55*activity + r.normal(0, .12, N), .01, .95), 2)
    balance = np.round(income*r.lognormal(-.04 + .4*activity, .84, N), 2)
    segment = np.digitize(income + balance, [25000, 65000])
    risk = np.clip(.046 - .026*activity - .009*np.log(income/16000)
                   + r.normal(0, .017, N), .002, .15)
    deposit = np.where(r.random(N) < .18 + .12*segment,
                       np.round(balance*r.uniform(.8, 6, N), 2), 0.)
    limit = np.where(r.random(N) < .32 + .36*activity,
                     np.round(income*r.uniform(.45, 2.4, N), -2), 0.)
    world = dict(id=np.arange(N), region=region, income=income, digital=digital,
                 activity=activity, spend=spend, balance=balance, segment=segment,
                 risk=risk, deposit=deposit, limit=limit, consent=r.random(N) < .74 + .13*digital,
                 recent=np.minimum(r.poisson(.72, N), 3), rng=None)
    return model.generate(world, {}), fingerprint(dict(world, old=limit))


@dataclass(frozen=True)
class Draws:
    demand: np.ndarray
    default: np.ndarray | None = None
    correlated: np.ndarray | None = None


def draws(seed, role, regions=None):
    m = {"calibration": CAL, "event": 1, "diagnostic": AUX}[role]
    g = np.random.default_rng(np.random.SeedSequence([seed, *STREAMS[role]]))
    z = g.standard_normal((m, 1))
    shift = np.maximum(.095*z, .15*z)
    residual = g.standard_normal((m, N))
    def factors(innovations, sd, common):
        out = innovations*sd
        out += common - sd*sd/2
        np.exp(out, out=out)
        np.clip(out, .3, 2., out=out)
        out.flags.writeable = False
        return out
    demand = factors(residual, .27, shift)
    if role != "diagnostic":
        return Draws(demand)
    require(np.shape(regions) == (N,), "diagnostic regions")
    default = factors(g.standard_normal((m, N)), .35, shift/2)
    by_region = g.standard_normal((m, 4))
    residual *= np.sqrt(.75)
    residual += .5*by_region[:, regions]
    return Draws(demand, default, factors(residual, .27, shift))


def economic(seed):
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(2,)))
    common = rng.standard_normal()
    z = rng.standard_normal((3, N))
    hot = int(rng.random()*4)
    def scenario(sigma):
        d = sigma*common
        return {key: np.clip(np.exp((drift - sd*sd/2) + sd*noise), .3, 2.)
                for key, drift, sd, noise in zip(("demand", "sensitivity", "default"),
                                                 (d, -d, d/2), (.27, .31, .35), z)}
    return hot, scenario(.095), scenario(.15)
