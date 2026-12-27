"""Synthetic data adapter and empirical paired-residual prior for RDL-52."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import expit, logit

from pilots.pricing.design import FIXED, NOMINAL, NUM_MENUS, SHOCKS, digest, population, reveal
from pilots.pricing.policy import grid, market, rows
from .decision import Prior

SEEDS = tuple(range(4601, 4631))
SCENES = ("base", "shift", "reversal")


@dataclass(frozen=True)
class Surface:
    values: np.ndarray
    paid: float

    def __post_init__(self):
        v = np.asarray(self.values)
        if (v.dtype.kind not in "iuf" or v.shape != (1 + NUM_MENUS,) or not np.isfinite(v).all()
                or v[0] != 0 or type(self.paid) is not float or not 0 < self.paid < 1):
            raise ValueError("Bad menu cash flows or test response")
        v = v.astype(float, copy=True)
        v.flags.writeable = False
        object.__setattr__(self, "values", v)


@dataclass(frozen=True)
class Known:
    fingerprint: str
    nominal: Surface


@dataclass(frozen=True)
class Batch:
    known: Known
    outcomes: tuple[Surface, ...]


def _surface(x, scenario, latent=None):
    m, mass = market(x, scenario, latent)
    offered = [m.offer(entry) for entry in rows(FIXED)]
    den = m.z0 + sum(t.weight for t in offered)
    paid = sum(t.weight * (t.fee > 0) for t in offered)
    p = float(np.sum(mass * paid / den) / m.n)
    return Surface(np.r_[0., grid(m, mass)], p)


def check_seed(seed):
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Use only P02 development seeds 4601..4630")


def generate(seed):
    check_seed(seed)
    x, hidden = population(seed)
    known = Known(digest(x), _surface(x, NOMINAL))
    latent = reveal(hidden)
    return Batch(known, tuple(_surface(x, SHOCKS[s], latent) for s in SCENES))


def sample_path(seed):
    check_seed(seed)
    stream = np.random.SeedSequence(seed).spawn(5)[4]
    return np.random.default_rng(stream).random(144)


def learn(target: Known, history: tuple[Batch, ...]):
    """Only current nominal payoffs and past batches. Do not pass a target Batch."""
    if type(target) is not Known or not history:
        raise ValueError("Expect a target Known object and non-empty history")
    seen = {target.fingerprint}
    payoffs, rates = [], []
    for h in history:
        if h.known.fingerprint in seen or len(h.outcomes) != len(SCENES):
            raise ValueError("Target leaked, duplicate or incomplete market")
        seen.add(h.known.fingerprint)
        for market_row in h.outcomes:
            residual = market_row.values - h.known.nominal.values
            p_residual = logit(market_row.paid) - logit(h.known.nominal.paid)
            payoffs.append(target.nominal.values + residual)
            rates.append(expit(logit(target.nominal.paid) + p_residual))
    return Prior(payoffs, rates, np.full(len(rates), 1 / len(rates)))


def history_ids(fold, seed):
    check_seed(seed)
    if fold == "split" and seed >= 4619:
        return SEEDS[:18]
    if fold == "oof":
        return tuple(j for j in SEEDS if (seed-4601)//6 != (j-4601)//6)
    raise ValueError("Unknown fold or in-sample target")


def nominal_only(seed):
    """For the explanation exercise. Discard the common generator's unobserved state."""
    check_seed(seed)
    x, _ = population(seed)
    return Known(digest(x), _surface(x, NOMINAL))
