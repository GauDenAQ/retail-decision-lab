"""Public history and private potential outcomes. One seed creates all counterfactuals."""

from __future__ import annotations

from dataclasses import dataclass, fields
from hashlib import sha256

import numpy as np

from src.retail_lab.world import make_world
from . import N, SCENES


@dataclass(frozen=True)
class Panel:
    region: np.ndarray
    segment: np.ndarray
    activity: np.ndarray
    digital: np.ndarray
    consent: np.ndarray
    recent: np.ndarray
    on: np.ndarray                 # t = -90,...,0
    internal: np.ndarray           # t = -89,...,0
    credit: np.ndarray             # external channel incoming, two anonymous slots per day
    debit: np.ndarray              # linked day t-1, two slots if reconciliation available
    covered: np.ndarray            # t-1 feed available
    coverage: np.ndarray           # observation probability per household

    def __post_init__(self):
        n = len(self.region)
        for f in fields(self):
            k, a = f.name, getattr(self, f.name)
            shape = {"on": (n, 91), "internal": (n, 90), "credit": (n, 90, 2),
                     "debit": (n, 90, 2), "covered": (n, 90)}.get(k, (n,))
            if a.shape != shape or a.dtype.kind not in "biuf" or not np.isfinite(a).all():
                raise ValueError("Bad panel field: " + k)
            if k in ("consent", "on", "covered"):
                if a.dtype.kind != "b":
                    raise ValueError("Expected boolean field: " + k)
            elif k not in ("activity", "digital", "coverage") and a.dtype.kind not in "iu":
                raise ValueError("Expected integer field: " + k)
            if (a < 0).any():
                raise ValueError("Negative panel feature")
            a.flags.writeable = False
        if ((self.coverage <= 0).any() or (self.coverage > 1).any() or
                (self.debit[~self.covered] != 0).any() or (self.region > 3).any() or
                (self.segment > 2).any() or (self.digital > 1).any() or (self.activity > 1).any()):
            raise ValueError("Invalid features or missing-feed encoding")
        for slots in (self.credit, self.debit):
            if ((slots > 0) & (slots < 16)).any() or (slots[..., 0] > slots[..., 1]).any():
                raise ValueError("Invalid transaction encoding or order")

    def digest(self):
        h = sha256()
        for f in fields(self):
            a = getattr(self, f.name)
            h.update(f"{f.name}:{a.shape}:{a.dtype.str}".encode())
            h.update(a.tobytes("C"))
        return h.hexdigest()


@dataclass(frozen=True)
class Hidden:
    size: np.ndarray
    circulating: np.ndarray
    demand: np.ndarray
    intensity: np.ndarray
    rng: np.random.Generator


@dataclass(frozen=True)
class Tapes:
    sales: np.ndarray
    internal: np.ndarray
    loop: np.ndarray
    propensity: np.ndarray
    demand: np.ndarray


def season(region, days):
    t = np.asarray(days)[None, :]
    r = np.asarray(region)[:, None]
    return (1 + .16*np.sin(2*np.pi*(t+3*r)/30) + .09*np.cos(2*np.pi*(t+r)/7)
            + .12*(t % 30 <= 3))


def _potential(size, z, region, days, rng, intensity=1.):
    s = season(region, days)
    shape = s.shape
    common = rng.lognormal(-.5*.11**2, .11, len(days))
    scale = size[:, None] * s * common * rng.lognormal(-.5*.21**2, .21, shape)
    sales = scale * np.where(z, .10, .72)[:, None] * (rng.random(shape) < .82)
    internal = scale * np.where(z, .90, .32)[:, None] * (rng.random(shape) < .78)
    looping = rng.random(shape) < np.where(z, .65, .12)[:, None]
    loop = scale * np.where(z, 1.8, .35)[:, None] * looping * intensity
    return sales, internal, loop


def _money(a):
    return np.floor(a/50 + .5).astype(np.int64)*50


def _keys(a, rng):
    # Zero marks an empty slot. Matching key contains no hidden type bit.
    return np.where(a > 0, a//50*16 + rng.integers(0, 16, a.shape), 0)


def prepare(seed):
    if type(seed) is not int or not 0 <= seed < 2**63:
        raise ValueError("Invalid seed")
    w, h = make_world(2*N, seed)
    rng = w["rng"]
    attrs = {k: w[k][::2].copy() for k in ("region", "segment", "activity", "digital",
                                           "consent", "recent")}
    size = (5*w["income"][::2] + 3*w["spend"][::2])/30
    z = rng.random(N) < .28
    p0 = .07 + .4*attrs["digital"] + .15*attrs["activity"]
    on = rng.random((N, 91)) < p0[:, None]
    sales, internal, loop = _potential(size, z, attrs["region"], np.arange(-90, 1), rng)
    paid = _keys(_money(sales*on)[:, 1:], rng)
    back = _keys(_money(loop*on)[:, :-1], rng)
    # Unrelated supplier debits can look exactly like a genuine receipt one day later.
    supplier = _keys(_money(.30*size[:, None]*rng.lognormal(-.08, .40, paid.shape)
                            * (rng.random(paid.shape) < .6)), rng)
    supplier = np.where(rng.random(paid.shape) < .06, paid, supplier)
    coverage = .45 + .2*attrs["digital"]
    covered = rng.random(paid.shape) < coverage[:, None]
    credit = np.sort(np.stack([paid, back], axis=2), axis=2)
    debit = np.sort(np.stack([supplier, back], axis=2), axis=2) * covered[:, :, None]
    x = Panel(**attrs, on=on, internal=_money(internal*on)[:, 1:], credit=credit,
              debit=debit, covered=covered, coverage=coverage)
    return x, Hidden(size, z, h["demand"][::2], h["sensitivity"][::2], h["rng"])


def reveal(x, hidden):
    """Call once after committing plans. All policies and scenes share these draws."""
    rng = hidden.rng
    goods, house, cycles = _potential(hidden.size, hidden.circulating, x.region,
                                     np.arange(1, 91), rng, hidden.intensity[:, None])
    u = rng.random((N, 90))
    cycles[:, -1] = 0.  # no unresolved withdrawals at horizon
    return Tapes(_money(goods), _money(house), _money(cycles), u, hidden.demand)


def scene(tape, name):
    if name not in SCENES:
        raise ValueError("Unknown scene")
    if name == "stable":
        return tape
    if name == "switch":
        # Same amounts reattributed to new customers instead of pre-funded round-trips.
        return Tapes(tape.sales + tape.loop, tape.internal, np.zeros_like(tape.loop),
                     tape.propensity, tape.demand)
    return Tapes(_money(.8*tape.sales), tape.internal, _money(1.7*tape.loop),
                 tape.propensity, tape.demand)
