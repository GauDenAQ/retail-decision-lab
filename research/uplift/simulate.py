"""Only the experiment driver and scoring code see simulator state."""

from dataclasses import dataclass

import numpy as np

from projects.P10.learning import design, potential
from src.retail_lab.world import make_world

from . import PERIODS, SCENES
from .schema import Eligible, Trial, vector


@dataclass(frozen=True, slots=True)
class Hidden:
    true_x: np.ndarray
    demand: np.ndarray
    shared_u: np.ndarray
    draw: np.ndarray
    delay: np.ndarray
    context: str


def generate(seed: int, day: int) -> tuple[Eligible, Hidden]:
    if type(seed) is not int or not 0 < seed < 2**32 or type(day) is not int or day not in PERIODS:
        raise ValueError("Expected a positive 32-bit seed and a known cohort")
    n, missing = PERIODS[day]
    # Distinct streams even if the order of calls or the simulated future changes.
    seq = np.random.SeedSequence([seed, 88, tuple(PERIODS).index(day)])
    profile, assignment, maturity = seq.spawn(3)
    w, h = make_world(n, int.from_bytes(profile.generate_state(4, "<u4").tobytes(), "little"))
    a, d = w["activity"], w["digital"]
    drop = np.clip(a + w["rng"].normal(0.16, 0.19, n), 0, 1) - a
    take = w["consent"] & (a <= 0.65) & (drop >= 0.08) & (w["recent"] < 2)
    start = sum(size for t, (size, _) in PERIODS.items() if t < day)
    x = Eligible(
        day,
        w["id"][take] + start,
        w["consent"][take],
        a[take],
        drop[take],
        w["recent"][take],
        w["segment"][take],
        np.where(w["rng"].random(n) < missing, np.nan, d)[take],
        w["spend"][take],
    )
    x.check(day)
    return x, Hidden(
        design(x.level, d[take], x.decline, x.recent, x.segment),
        h["demand"][take],
        h["u"][take],
        np.random.default_rng(assignment).random(n)[take],
        np.random.default_rng(maturity).integers(0, 6, n)[take],
        x.digest(),
    )


def reveal(x: Eligible, hidden: Hidden, scene: str) -> tuple[Trial, np.ndarray]:
    if scene not in SCENES or (x.day and scene != "future"):
        raise ValueError("A shift may only affect evaluation")
    x.check(x.day)
    if x.digest() != hidden.context:
        raise ValueError("Hidden panel does not match ordered client profiles")
    vector(hidden.draw, x.count, "f", 0, np.nextafter(1.0, 0.0))
    vector(hidden.shared_u, x.count, "f", 0, np.nextafter(1.0, 0.0))
    vector(hidden.demand, x.count, "f", 0.3, 2.0)
    vector(hidden.delay, x.count, "iu", 0, 5)
    if hidden.true_x.shape != (x.count, 7) or not np.isfinite(hidden.true_x).all():
        raise ValueError("Invalid hidden features")
    probabilities = potential(
        hidden.true_x,
        float(scene != "null"),
        demand=hidden.demand,
        shock=-0.8 if scene == "shock" else 0.0,
        drift=0.00028 * x.day,
    )
    p = x.propensity
    arms = (hidden.draw[:, None] >= p[:, :2].cumsum(axis=1)).sum(axis=1)
    y = hidden.shared_u < probabilities[np.arange(x.count), arms]
    log = Trial(
        x, x.day + 90 + hidden.delay.astype(np.int64, copy=False), arms, p, y.astype(np.int64)
    )
    log.check(x.day, x.day + 95)
    return log, probabilities


def history(seed: int) -> tuple[Trial, Trial]:
    # Return no hidden values or counterfactuals, only one observed arm per person.
    train = reveal(*generate(seed, -240), "future")[0]
    validation = reveal(*generate(seed, -120), "future")[0]
    return train, validation
