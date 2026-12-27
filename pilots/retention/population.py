"""Independent experiment streams. Only observations may enter training or policy gates."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib

import numpy as np

from projects.P10.learning import randomized_history
from retail_lab.world import make_world
from studies.retention.cohort import NOTICE, Observed

SEEDS = range(4101, 4131)
SCENARIOS = ("stable", "decline", "reversal", "uneven")
POLICIES = ("none", "immediate", "point", "lower95", "bounded95", "group")
UNIT = "nghìn đồng cho hai đợt, mỗi đợt đo 90 ngày"
PILOT_N = 2000
LATER_N = 10000
PILOT_CAP = 1300
LATER_CAP = 6500
CONTACT = 5


@dataclass(frozen=True)
class Hidden:
    demand: np.ndarray
    u: np.ndarray


@dataclass(frozen=True)
class Draw:
    pre: Observed
    later: dict
    early_truth: Hidden
    late_truth: Hidden
    coins: np.ndarray
    available: np.ndarray

    def digest(self):
        # Only information at the two selection dates and exogenous randomization.
        digest = hashlib.sha256()
        for table in (self.pre.history, self.pre.profiles, self.later, {"coins": self.coins}):
            for k, v in sorted(table.items()):
                dtype = "<f8" if v.dtype.kind == "f" else "<i8"
                digest.update(repr((k, v.shape, dtype)).encode())
                digest.update(v.astype(dtype, copy=False).tobytes())
        return digest.hexdigest()


def wave(n, seed):
    w, truth = make_world(n, seed)
    p = {
        key: w[key]
        for key in ("id", "segment", "region", "activity", "digital", "spend", "consent", "recent")
    }
    p["previous"] = np.clip(w["activity"] + w["rng"].normal(0.16, 0.19, n), 0, 1)
    return p, Hidden(truth["demand"], truth["u"])


def generate(seed: int) -> Draw:
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Exploratory seeds 4101–4130 only")
    # Four disjoint child streams. make_world itself splits each wave into four streams.
    hist, early, late, randomize = np.random.SeedSequence(seed).spawn(4)
    h = randomized_history(np.random.default_rng(hist), 7200, 1.0)
    pilot, early_truth = wave(PILOT_N, int(early.generate_state(1, dtype=np.uint64)[0]))
    later, late_truth = wave(LATER_N, int(late.generate_state(1, dtype=np.uint64)[0]))
    rng = np.random.default_rng(randomize)
    return Draw(
        Observed(pilot, h),
        later,
        early_truth,
        late_truth,
        rng.integers(0, 2, PILOT_N),
        rng.integers(90, 96, PILOT_N),
    )


def admin_cost(enrolled):
    return 120.0 + 0.5 * enrolled


__all__ = ["generate", "NOTICE", "POLICIES", "SCENARIOS"]
