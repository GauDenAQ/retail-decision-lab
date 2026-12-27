"""Whitelisted decision-time features and one observed arm per randomized person."""

from dataclasses import dataclass, fields
from hashlib import sha256

import numpy as np

from . import FEES, PERIODS


def signature(**arrays) -> str:
    """Stable dimensions and endianness, no dependency on JSON float rendering."""
    h = sha256()
    for name, value in sorted(arrays.items()):
        x = np.asarray(value)
        kind = {"f": "<f8", "i": "<i8", "u": "<u8", "b": "u1"}[x.dtype.kind]
        h.update(f"{name}:{kind}:{x.shape};".encode())
        h.update(x.astype(kind, copy=False).tobytes(order="C"))
    return h.hexdigest()


def vector(x, n, kinds, lo, hi):
    if (
        type(x) is not np.ndarray
        or x.shape != (n,)
        or x.dtype.kind not in kinds
        or x.dtype.itemsize > 8
        or not np.isfinite(x).all()
        or (n and (x.min().item() < lo or x.max().item() > hi))
    ):
        raise ValueError("Invalid vector, type, range or shape")


def real_matrix(values, rows, cols, lo, hi):
    """Promote before subtraction, scaling or absolute value, including int16/float16."""
    if (
        type(values) is not np.ndarray
        or values.shape != (rows, cols)
        or values.dtype.kind not in "iuf"
        or values.dtype.itemsize > 8
    ):
        raise ValueError("Expected a real numeric matrix")
    out = values.astype(np.float64, copy=False)
    if not np.isfinite(out).all() or (out < lo).any() or (out > hi).any():
        raise ValueError("Matrix outside the supported range")
    return out


def probabilities(values, n):
    return real_matrix(values, n, 3, 0, 1)


def choices(values, n):
    vector(values, n, "iu", 0, 2)
    return values.astype(np.int64, copy=False)


@dataclass(frozen=True, slots=True)
class Eligible:
    day: int
    uid: np.ndarray
    consent: np.ndarray
    level: np.ndarray
    decline: np.ndarray
    recent: np.ndarray
    segment: np.ndarray
    digital: np.ndarray
    spend: np.ndarray

    @property
    def count(self):
        if type(self.uid) is not np.ndarray or self.uid.ndim != 1:
            raise ValueError("Expected a vector of client IDs")
        return len(self.uid)

    @property
    def margin(self):
        return 70 + np.minimum(200, 0.009 * self.spend.astype(np.float64, copy=False))

    @property
    def budget(self):
        return 3 * PERIODS[self.day][0] // 4

    @property
    def stratum(self):
        return np.where(np.isnan(self.digital), 2, (self.digital >= 0.5).astype(int))

    @property
    def propensity(self):
        return np.array([[0.35, 0.15, 0.50], [0.35, 0.50, 0.15], [0.40, 0.30, 0.30]])[self.stratum]

    def digest(self):
        return signature(**{f.name: getattr(self, f.name) for f in fields(self)})

    def check(self, day):
        if (
            type(self.day) is not int
            or type(day) is not int
            or day not in PERIODS
            or self.day != day
        ):
            raise ValueError("Unexpected cohort date")
        n = self.count
        start = sum(size for d, (size, _) in PERIODS.items() if d < day)
        vector(self.uid, n, "iu", start, start + PERIODS[day][0] - 1)
        if not n or len(np.unique(self.uid)) != n:
            raise ValueError("Empty trial or duplicate identity")
        vector(self.consent, n, "b", 1, 1)
        vector(self.level, n, "f", 0, 0.65)
        vector(self.decline, n, "f", 0.08, 1)
        if (self.level.astype(np.float64, copy=False) + self.decline > 1 + 1e-12).any():
            raise ValueError("Previous activity exceeds 1")
        vector(self.recent, n, "iu", 0, 1)
        vector(self.segment, n, "iu", 0, 2)
        vector(self.spend, n, "f", 0, 220000)
        if type(self.digital) is not np.ndarray or self.digital.dtype.kind != "f":
            raise ValueError("Expected floating-point familiarity scores or missing values")
        vector(np.where(np.isnan(self.digital), 0.5, self.digital), n, "f", 0, 1)


@dataclass(frozen=True, slots=True)
class Trial:
    x: Eligible
    observed: np.ndarray
    arm: np.ndarray
    probability: np.ndarray
    y: np.ndarray

    def check(self, day, as_of):
        if type(day) is not int or type(as_of) is not int:
            raise ValueError("Trial dates and observation cutoffs must be integer days")
        self.x.check(day)
        n = self.x.count
        vector(self.observed, n, "iu", day + 90, min(day + 95, as_of))
        arm = choices(self.arm, n)
        vector(self.y, n, "biu", 0, 1)
        p = probabilities(self.probability, n)
        if not np.array_equal(p, self.x.propensity):
            raise ValueError("Logging probabilities differ from randomization design")
        if len(np.unique(3 * self.x.stratum + arm)) != 9:
            raise ValueError("A randomized stratum has no observations on an arm")

    def report(self):
        x, a, p = self.x, choices(self.arm, self.x.count), self.probability
        return dict(
            digest=signature(observed=self.observed, arm=a, probability=p, y=self.y),
            day=x.day,
            n=x.count,
            last=int(self.observed.max()),
            fee_k=int(np.take(FEES, a).sum()),
            min_probability=float(p.min()),
            max_weight=float(1 / p.min()),
            counts=np.bincount(3 * x.stratum + a, minlength=9).reshape(3, 3).tolist(),
            ess=[effective(1 / p[a == k, k]) for k in range(3)],
        )


def effective(weights):
    return float(weights.sum() ** 2 / (weights @ weights)) if weights.size else None
