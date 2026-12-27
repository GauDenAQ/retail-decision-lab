"""Learn only from mature randomized trials. No seed, scenario or hidden outcome input."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations_with_replacement

import numpy as np
from scipy.special import expit

from projects.P10.learning import RIDGES, TRAIN, VALIDATION, fit_logit
from projects.P10 import model as p10

from .cohort import COST, FUND, Observed, eligible, features, gains

FOLDS = 5
PAIRS = tuple(ij for ij in combinations_with_replacement(range(1, 6), 2) if ij != (4, 4))


@dataclass(frozen=True)
class Fits:
    """Probabilities, the old historical arm means and a proof of all regressions."""

    old: np.ndarray
    candidate: np.ndarray
    means: np.ndarray
    proof: dict


def windows(history: dict) -> tuple[np.ndarray, np.ndarray]:
    event, observed = (np.asarray(history[k]) for k in ("event", "observed"))
    if (observed < event + 90).any():
        raise ValueError("Premature 90-day label")
    tr = (event >= TRAIN[0]) & (event <= TRAIN[1]) & (observed < VALIDATION[0])
    va = (event >= VALIDATION[0]) & (event <= VALIDATION[1]) & (observed <= 0)
    arm, y = history["arm"], history["y"]
    for subset in (tr, va):
        if set(arm[subset].tolist()) != {0, 1, 2}:
            raise ValueError("Missing or invalid randomized arm in a historical window")
        if not np.isin(y[subset], (0, 1)).all():
            raise ValueError("Nonbinary response in a mature trial")
        if not np.isfinite(history["x"][subset]).all():
            raise ValueError("Nonfinite historical features")
    return tr, va


def old_logit(history: dict, tr: np.ndarray, va: np.ndarray) -> tuple:
    """Exactly P10's three ridge choices. Retain all coefficients for gradient checks."""
    x, arm, y = (history[k] for k in ("x", "arm", "y"))
    coefficients = []
    best = []
    means = []
    for a in range(3):
        fit = tr & (arm == a)
        val = va & (arm == a)
        ws = [fit_logit(x[fit], y[fit], r) for r in RIDGES]
        mse = [np.mean((expit(x[val] @ w) - y[val]) ** 2) for w in ws]
        best.append(ws[int(np.argmin(mse))])
        coefficients.append(np.array(ws).tolist())
        means.append(np.mean(y[fit]))
    return np.array(best), np.array(means), coefficients


def basis(x: np.ndarray, *, quadratic: bool = True) -> np.ndarray:
    """Five main effects. Recent is binary in the trial, so omit its square."""
    if not quadratic:
        return x[:, :6]
    return np.column_stack([x[:, :6], *(x[:, i] * x[:, j] for i, j in PAIRS)])


def aipw(nuisance: np.ndarray, arm: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Known randomization probability 1/3. Scores may fall outside [0,1]."""
    out = nuisance.copy()
    rows = np.arange(len(arm))
    out[rows, arm] += 3 * (y - nuisance[rows, arm])
    return out


def cross_fit(x: np.ndarray, arm: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, list]:
    """Keep every response out of its own nuisance fit, including hyperparameters."""
    fold = np.arange(len(y)) % FOLDS
    oof = np.empty((len(y), 3))
    proof = []
    for k in range(FOLDS):
        hold = fold == k
        weights = []
        for a in range(3):
            use = ~hold & (arm == a)
            if not use.any():
                raise ValueError("No overlap in a fitting fold")
            w = fit_logit(x[use], y[use], 8.0)
            oof[hold, a] = expit(x[hold] @ w)
            weights.append(w.tolist())
        proof.append(weights)
    return oof, proof


def fit_projection(z: np.ndarray, response: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """Canonical logistic projection. A positive diagonal keeps the problem coercive.

    The linear term uses an AIPW pseudo-response. Clipping it would break the
    conditional-mean identity. Backtracking protects Newton steps on tiny fixtures.
    """
    penalty = np.array([0.03, *([24.0] * 5), *([480.0] * (z.shape[1] - 6))]) * scale
    w = np.zeros(z.shape[1])
    target = z.T @ response

    def loss(v):
        return np.logaddexp(0, z @ v).sum() - target @ v + 0.5 * (v * penalty) @ v

    for _ in range(64):
        p = expit(z @ w)
        gradient = z.T @ p - target + penalty * w
        if np.max(np.abs(gradient)) < 1e-8:
            return w
        hessian = (z.T * (p * (1 - p))) @ z + np.diag(penalty)
        direction = np.linalg.solve(hessian, gradient)
        initial = loss(w)
        step = 1.0
        for _ in range(48):
            proposed = w - step * direction
            if loss(proposed) <= initial - 1e-4 * step * (gradient @ direction) + 1e-10:
                w = proposed
                break
            step *= 0.5
        else:
            raise ArithmeticError("Projection line search failed")
    raise ArithmeticError("Projection gradient did not converge")


def project(z: np.ndarray, pseudo: np.ndarray) -> np.ndarray:
    return np.vstack([fit_projection(z, pseudo[:, a]) for a in range(3)])


def estimate(data: Observed) -> Fits:
    h = data.history
    tr, va = windows(h)
    old_w, means, legacy = old_logit(h, tr, va)
    x, a, y = (h[k][tr | va] for k in ("x", "arm", "y"))
    nuisances, fold_proof = cross_fit(x, a, y)
    w = project(basis(x), aipw(nuisances, a, y))
    target = features(data.profiles)
    proof = {
        "legacy": legacy,
        "folds": fold_proof,
        "projection": w.tolist(),
        "trial": [
            int(tr.sum()),
            int(va.sum()),
            int(h["observed"][tr].max()),
            int(h["event"][va].min()),
            int(h["observed"][va].max()),
        ],
    }
    return Fits(expit(target @ old_w.T), expit(basis(target) @ w.T), means, proof)


def by_value(p: dict, prob: np.ndarray, cost: int, fund: int) -> list[dict]:
    """Choose one action per person, abstain at zero margin, stable ties."""
    if type(cost) is not int or cost < 1 or type(fund) is not int or fund < 0:
        raise ValueError("Expected a positive integer cost and nonnegative integer fund")
    arm = 1 + np.argmax(prob[:, 1:], axis=1)
    gain = gains(p) * (prob[np.arange(len(arm)), arm] - prob[:, 0]) - cost
    active = np.flatnonzero(eligible(p) & (gain > 0))
    ids = active[np.argsort(-gain[active], kind="stable")[: fund // cost]]
    return [dict(id=int(i), arm=int(arm[i]), day=1 if arm[i] == 1 else 7) for i in ids]


def plan(p: dict, fits: Fits, cost: int = COST) -> dict:
    """Invoke the two published selectors unchanged. Forecasting is already complete."""
    if type(cost) is not int or not 1 <= cost <= 50:
        raise ValueError("Unsupported contact cost")
    old = {**p, "prediction": fits.old, "fitted": {"means": fits.means}}
    cfg = {"unit_cost": cost}
    return {
        "baseline": p10.baseline(old, cfg)["rows"],
        "reference": p10.solve(old, cfg)["rows"],
        "candidate": by_value(p, fits.candidate, cost, FUND),
    }
