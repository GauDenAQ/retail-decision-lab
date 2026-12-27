"""Localize arithmetic drift with the same LP solution, resource prices and matrix."""

from fractions import Fraction
from hashlib import sha256
import math
import numpy as np

from quality.reserve_portability import compare
from research.reserve_trial import generator, solver, seal
from . import CASES, require


class Trace(solver.Robust):
    """Capture a native development solve without altering it."""

    def _dual(self, prices):
        self.prices = prices
        return super()._dual(prices)

    def _neighborhood(self, x, core, rents, margins):
        self.fraction = np.flatnonzero((x > 1e-8) & (x < 1 - 1e-8)).tolist()
        self.x = x
        self.core = core
        self.margins = margins
        return super()._neighborhood(x, core, rents, margins)

    def repair(self, margin):
        indices = np.arange(self.m)
        greedy = self._complete([], np.lexsort((indices, -self.density)))
        rents = np.zeros(self.n)
        np.maximum.at(rents, self.ids, margin)
        nearby, _ = super()._neighborhood(self.x, self.core, rents, margin)
        order = np.lexsort((indices, -self.density, -margin))
        schedules = [
            self.core,
            greedy,
            self._complete(self.core, order),
            self._complete(nearby, order),
        ]
        ranked = [self.value(row) for row in schedules]
        i = max(range(len(schedules)), key=ranked.__getitem__)
        return schedules[i], i


def hash64(arr):
    return sha256(np.asarray(arr, dtype="<f8").tobytes(order="C")).hexdigest()


def clip(data, key, seed):
    require(
        type(seed) is int and seed in CASES and key in CASES[seed],
        "six development probes only",
    )
    obj = Trace(data)
    obj.A = solver.Resources(data).matrix(key)
    obj.b = solver.RHS.copy()
    obj.density = obj.gain / np.maximum(1.0, obj.A.max(axis=0))
    result = obj.solve(seconds=4.0)
    require(result.status == "FEASIBLE", "native LP timeout")
    native, which = obj.repair(obj.margins)
    require(native == result.picks, "repair must reproduce native solver")
    return obj, result, which


def probe_pair(prices, column):
    terms = [
        (float(w), float(v)) for w, v in zip(prices, column, strict=True) if w * v != 0
    ]
    require(len(terms) == 2, "probe requires two nonzero products")
    (p, a), (q, b) = terms
    p1, p2 = Fraction(p) * Fraction(a), Fraction(q) * Fraction(b)
    return {
        "separate": p * a + q * b,
        "fuse_first": float(p1 + Fraction(q * b)),
        "fuse_second": float(Fraction(p * a) + p2),
        "exact": float(p1 + p2),
    }


def stationarity(obj):
    """Alternative ordering inside the repair step only, never an LP bound."""
    adjusted = obj.margins.copy()
    for g in set(obj.ids[obj.fraction]):
        positions = np.flatnonzero((obj.ids == g) & (obj.x > 1e-8))
        mass = math.fsum(obj.x[positions])
        require(mass <= 1 + 1e-8, "group constraint")
        value = (
            0.0 if mass < 1 - 1e-8 else math.fsum(adjusted[positions]) / len(positions)
        )
        require(
            np.max(abs(adjusted[positions] - value)) <= 1e-8, "LP support inconsistency"
        )
        adjusted[positions] = value
    return adjusted


def selections(obj, data, saved):
    modes = {"native": obj.margins.copy(), "support_tie": stationarity(obj)}
    for j in obj.fraction:
        for mode, cost in probe_pair(obj.prices, obj.A[:, j]).items():
            modes.setdefault(mode, obj.margins.copy())[j] = obj.gain[j] - cost
    choices = {}
    source = set(saved["picks"])
    for mode, m in modes.items():
        picks, which = obj.repair(m)
        value = solver.check_picks(data, picks)
        item = dict(saved, picks=picks, plan_value_k=value)
        solver.Resources(data).check(item, saved["key"], obj.A)
        choices[mode] = dict(
            margins=m[obj.fraction].tolist(),
            branch=which,
            added=sorted(set(picks) - source),
            dropped=sorted(source - set(picks)),
            objective_k=round(value, 9),
        )
    return choices


def case(data, seed, saved):
    key = saved["key"]
    obj, native, _ = clip(data, key, seed)
    require(native.prices == saved["prices"], "unexpected LP price drift")
    choices = selections(obj, data, saved)
    probe = choices["native"]
    matching = [
        name for name, mode in choices.items() if mode == probe and name != "native"
    ]
    detail = {}
    for j in obj.fraction:
        terms = {
            i: float(a) for i, a in enumerate(obj.A[:, j]) if a * obj.prices[i] != 0
        }
        detail[j] = dict(
            id=data["offers"][j]["id"],
            x=float(obj.x[j]),
            gain=float(obj.gain[j]),
            A=terms,
            margin=float(obj.margins[j]),
            density=float(obj.density[j]),
        )
    return dict(
        seed=seed,
        key=key,
        native=probe,
        matching=matching,
        A_hash=hash64(obj.A),
        gain_hash=hash64(obj.gain),
        x_hash=hash64(obj.x),
        prices_hash=hash64(obj.prices),
        core_hash=seal.stamp(obj.core),
        fraction=detail,
        modes=choices,
    )


def run(seed):
    require(type(seed) is int and seed in CASES, "development only")
    saved = compare.archived()[seed]["body"]
    data, tag = generator.prepare(seed)
    history = compare.check_inputs(seed, tag, saved["input_hash"])
    result = [case(data, seed, p) for p in saved["plans"] if p["key"] in CASES[seed]]
    require(len(result) == 3, "three conditional plans")
    return dict(seed=seed, history=history, cases=result)
