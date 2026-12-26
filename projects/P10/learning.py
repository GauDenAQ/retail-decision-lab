"""Three-arm randomized history and separate ridge-logistic learners."""

from __future__ import annotations

import numpy as np
from scipy.special import expit

# All event dates are relative to the decision date in local calendar days.
# The last training label arrives strictly before the first validation contact.
RIDGES = (1.0, 8.0, 32.0)
TRAIN = (-420, -300)
VALIDATION = (-190, -96)


def design(a, d, decline, recent, segment) -> np.ndarray:
    """Feature order is fixed. There is no fitting on test entities."""
    return np.column_stack(
        (
            np.ones(len(a)),
            3 * (a - 0.4),
            2 * (d - 0.5),
            4 * (decline - 0.25),
            recent,
            segment - 1,
            4 * (d - 0.5) * (a - 0.4),
        )
    )


def potential(x: np.ndarray, strength: float, *, demand=1.0, shock=0.0, drift=0.0) -> np.ndarray:
    """Simulator only. A single Bernoulli endpoint indicates activity at both checks."""
    _, level, digital, drop, fatigue, group, interaction = x.T
    logit = (
        -0.45 + 1.22 * level + 0.30 * digital - 0.64 * drop - 0.18 * fatigue + 0.12 * group + drift
    )
    online = (
        0.34 + 0.97 * digital + 0.22 * level - 0.43 * fatigue - 0.15 * drop + 0.12 * interaction
    )
    assisted = 0.19 - 0.70 * digital + 0.24 * drop - 0.36 * fatigue + 0.17 * group
    return expit(
        np.column_stack(
            (
                logit,
                logit + strength * (online * demand + shock),
                logit + strength * (assisted * demand + shock),
            )
        )
    )


def randomized_history(rng: np.random.Generator, size: int, effect: float) -> dict:
    """Each historical identity appears once. Trial entities are distinct from targets."""
    n_train = int(0.75 * size)
    event = np.concatenate(
        [
            rng.integers(lo, hi + 1, n)
            for (lo, hi), n in ((TRAIN, n_train), (VALIDATION, size - n_train))
        ]
    )
    known = event + 90 + rng.integers(0, 6, size)
    digital = rng.beta(2.1, 1.5, size)
    act = np.clip(0.6 * rng.beta(2, 2, size) + 0.25 * digital, 0.01, 0.65)
    decline = np.minimum(0.04 + 0.55 * rng.beta(2, 3, size), 1 - act)
    recent = rng.binomial(1, 0.42, size)
    group = rng.choice(3, size=size, p=[0.3, 0.5, 0.2])
    x = design(act, digital, decline, recent, group)
    arm = rng.integers(0, 3, size)
    probabilities = potential(x, effect, drift=0.00028 * event)
    outcome = rng.random(size) < probabilities[np.arange(size), arm]
    return dict(x=x, arm=arm, y=outcome.astype(float), event=event, observed=known)


def fit_logit(x: np.ndarray, y: np.ndarray, ridge: float) -> np.ndarray:
    """Newton iterations. Weak intercept penalty keeps degenerate small samples finite."""
    w = np.zeros(x.shape[1])
    penalty = np.diag([0.01, *([ridge] * (x.shape[1] - 1))])
    for _ in range(30):
        p = expit(x @ w)
        gradient = x.T @ (p - y) + penalty @ w
        hessian = (x.T * (p * (1 - p))) @ x + penalty
        step = np.linalg.solve(hessian, gradient)
        w -= step
        if np.max(np.abs(step)) < 1.0e-8:
            return w
    raise ArithmeticError("P10 logistic fit did not converge")


def train(history: dict) -> dict:
    event = np.asarray(history["event"])
    observed = np.asarray(history["observed"])
    if (observed < event + 90).any():
        raise ValueError("Sustained-activity labels require 90 days")
    use_train = (event >= TRAIN[0]) & (event <= TRAIN[1]) & (observed < VALIDATION[0])
    use_valid = (event >= VALIDATION[0]) & (event <= VALIDATION[1]) & (observed <= 0)
    x, arms, y = (np.asarray(history[k]) for k in ("x", "arm", "y"))
    if not np.isin(arms[use_train | use_valid], (0, 1, 2)).all():
        raise ValueError("Unsupported trial assignment")
    if not np.isin(y[use_train | use_valid], (0, 1)).all():
        raise ValueError("Nonbinary observed label")
    weights, means, diagnostics = [], [], []
    for arm in range(3):
        pre = use_train & (arms == arm)
        val = use_valid & (arms == arm)
        if not pre.any() or not val.any():
            raise ValueError("Historical trial lacks overlap")
        means.append(float(y[pre].mean()))
        fits = [fit_logit(x[pre], y[pre], ridge) for ridge in RIDGES]
        errors = [float(np.mean((expit(x[val] @ w) - y[val]) ** 2)) for w in fits]
        best = int(np.argmin(errors))
        weights.append(fits[best])
        diagnostics.append(
            dict(
                train_n=int(pre.sum()),
                valid_n=int(val.sum()),
                last_training_label=int(observed[pre].max()),
                first_valid_event=int(event[val].min()),
                last_valid_label=int(observed[val].max()),
                brier=errors,
                ridge=RIDGES[best],
            )
        )
    return dict(weights=np.array(weights), means=np.array(means), diagnostics=diagnostics)


def calibration(predicted: np.ndarray, actual: np.ndarray) -> dict:
    """Five fixed-width reliability bins. Empty slices have no score."""
    if not len(actual):
        return dict(n=0, brier=None, ece=None, bins=[])
    bins = []
    index = np.minimum(4, (predicted * 5).astype(int))
    for k in range(5):
        select = index == k
        if select.any():
            bins.append(
                dict(
                    bin=k,
                    n=int(select.sum()),
                    estimate=float(predicted[select].mean()),
                    frequency=float(actual[select].mean()),
                )
            )
    ece = sum(abs(b["estimate"] - b["frequency"]) * b["n"] for b in bins) / len(actual)
    return dict(n=len(actual), brier=float(np.mean((predicted - actual) ** 2)), ece=ece, bins=bins)
