"""Contract, dated inputs and separate scoring stream. All amounts are synthetic."""

from dataclasses import dataclass
from datetime import timedelta
import hashlib
import json

import numpy as np

from projects.P03.funding import term_days
from retail_lab import DISCLAIMER
from retail_lab.world import AS_OF, canonical

N = 8_000
DRAWS = 256
TERMS = (3, 6, 12)
BP = (10, 20, 30)
FIT = (1.12, 1.0, 0.82)
CAPS = (42, 60, 40)
QUOTA = (0.018, 0.030, 0.022)
STANDARD_DAYS = (91, 182, 365)
CENT = 100
BASIS = 365
DEN = 10_000 * BASIS
BUDGET = 5
TRANSFER = 0.21
CHEAP_BP = 60
IDLE_BP = 25
CALL_CENTS = 40
CURVES = ((165, 190, 215), (120, 145, 170), (205, 170, 125), (205, 230, 255))
MASS = (0.4, 0.2, 0.2, 0.2)
ROBUST = 0.2
RHO = 0.16
SCENARIOS = {
    "base": ((165, 190, 215), 0.08),
    "shift": ((105, 130, 155), 0.36),
    "reversal": ((235, 165, 75), 0.36),
}
POLICIES = ("baseline", "uniform", "balance", "marginal", "reference", "candidate")
UNIT = "nghìn đồng / toàn kỳ hạn"
EXPLANATION = (
    "Tái tục tiền gửi theo nhóm. Điểm là giá trị tăng thêm bình quân so với giữ nguyên, "
    "sau lãi ưu đãi, liên hệ, chi phí chuyển tiền nội bộ và vốn dư. "
    "Mọi quyết định chốt trước khi biết đường biên và tái tục ẩn. " + DISCLAIMER
)


def validate(seed, scenario):
    if (
        type(seed) is not int
        or seed < 0
        or type(scenario) is not str
        or scenario not in SCENARIOS
    ):
        raise ValueError(
            "Expected nonnegative integer seed and base, shift or reversal"
        )


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf8")
    ).hexdigest()


def hash_arrays(meta, *arrays):
    """Canonical little-endian bytes, including dimensions and dtype tags."""
    h = hashlib.sha256(digest(meta).encode("ascii"))
    for col in arrays:
        a = np.asarray(col)
        a = np.ascontiguousarray(a, dtype="<f8" if a.dtype.kind == "f" else "<i8")
        h.update(digest((a.dtype.str, a.shape)).encode("ascii"))
        h.update(a.tobytes())
    return h.hexdigest()


@dataclass(frozen=True)
class Known:
    group: np.ndarray
    cents: np.ndarray
    balance: np.ndarray
    p0: np.ndarray
    elasticity: np.ndarray
    days: np.ndarray

    def __post_init__(self):
        n = len(self.group)
        for name, a in vars(self).items():
            if (
                a.shape != ((n, 3) if name == "days" else (n,))
                or not np.isfinite(a).all()
            ):
                raise ValueError("Invalid input array")
            if name not in ("p0", "elasticity") and a.dtype.kind != "i":
                raise ValueError("Integer column expected")
            a.flags.writeable = False
        if (
            np.any((self.group < 0) | (self.group >= 12))
            or np.any(self.cents <= 0)
            or np.any(self.balance < 0)
            or np.any((self.p0 < 0) | (self.p0 > 1))
            or np.any(self.elasticity < 0)
            or np.any((self.days < 1) | (self.days > 366))
        ):
            raise ValueError("Invalid synthetic profile")

    @property
    def quota(self):
        return np.array(QUOTA) * STANDARD_DAYS * (int(self.cents.sum()) / (CENT * DEN))

    @property
    def funds(self):
        # Cost numerator in hundredths of a thousand VND times DEN.
        return int(self.cents.sum()) * BUDGET * BASIS

    @property
    def limits(self):
        total = int(self.cents.sum())
        return np.array([self.funds] + [total * q for q in CAPS], dtype=np.int64)


@dataclass(frozen=True)
class Hidden:
    base: np.ndarray
    slope: np.ndarray
    common: np.ndarray
    individual: np.ndarray


def prepare(world):
    """Vectorized P03 feature extraction. No seed, scenario nor realized response."""
    w = canonical(world)
    mask = (w["deposit"] > 0) & w["consent"] & (w["recent"] < 2)
    idx = np.flatnonzero(mask)
    activity = w["activity"][mask]
    digital = w["digital"][mask]
    due = idx % 30 + 1
    if "deposit_due" in world:
        raw = np.asarray(world["deposit_due"])[np.argsort(world["id"])]
        if (
            raw.dtype.kind not in "iu"
            or raw.shape != mask.shape
            or np.any((raw < 1) | (raw > 30))
        ):
            raise ValueError("Invalid maturity date")
        due = raw[mask]
    days = np.array(
        [
            [term_days(AS_OF.date() + timedelta(days=d), t) for t in TERMS]
            for d in range(1, 31)
        ],
        dtype=np.int64,
    )

    def amount(key):
        v = w[key][mask] * CENT
        if not np.allclose(v, v.round(), rtol=0, atol=1e-5):
            raise ValueError("Profile amounts must be multiples of 0.01")
        return v.round().astype(np.int64)

    known = Known(
        (4 * w["segment"][mask] + 2 * (activity > 0.5) + (due > 15)).astype(np.int64),
        amount("deposit"),
        amount("balance"),
        np.where(activity > 0.82, 1.0, 0.26 + 0.4 * activity + 0.13 * digital),
        0.010 + 0.021 * digital,
        days[due - 1],
    )
    return idx, known


def future(truth, idx, known):
    """Only the scoring phase can receive the P03 hidden arrays."""
    p0 = np.where(known.p0 == 1, 1.0, np.minimum(1.0, known.p0 * truth["demand"][idx]))
    slope = known.elasticity * truth["sensitivity"][idx]
    normals = truth["rng"].standard_normal((DRAWS // 2, len(idx) + 1))
    return Hidden(p0, slope, normals[:, 0], normals[:, 1:])


def inputs_hash(idx, q):
    return hash_arrays(
        (
            TERMS,
            BP,
            FIT,
            CAPS,
            QUOTA,
            STANDARD_DAYS,
            BASIS,
            BUDGET,
            TRANSFER,
            CHEAP_BP,
            IDLE_BP,
            CALL_CENTS,
            CURVES,
            MASS,
            ROBUST,
            RHO,
        ),
        idx,
        q.group,
        q.cents,
        q.balance,
        q.p0,
        q.elasticity,
        q.days,
    )


def outcomes_hash(scenario, f):
    return hash_arrays(
        (scenario, SCENARIOS[scenario]), f.base, f.slope, f.common, f.individual
    )
