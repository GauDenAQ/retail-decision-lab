"""Out-of-time evaluation. Randomized estimates and simulator-only truth are distinct."""

from __future__ import annotations

import numpy as np

from projects.P10.learning import calibration

from .cohort import COST, METHODS, Future, eligible, gains
from .learner import Fits, aipw


def indices(rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    return (
        np.array([row["id"] for row in rows], dtype=int),
        np.array([row["arm"] for row in rows], dtype=int),
    )


def randomized_interval(point: np.ndarray, residual: np.ndarray) -> dict:
    """Descriptive normal approximation. Sum of squared corrections bounds variance in mean."""
    estimate = float(np.sum(point + residual))
    se = float(np.linalg.norm(residual))
    return {
        "estimate": estimate,
        "se_proxy": se,
        "approx95": [estimate - 1.96 * se, estimate + 1.96 * se],
    }


def reliability(pred: np.ndarray, p: dict, future: Future, gamma: np.ndarray) -> dict:
    """Calibration of levels on observed responses and contrasts on fixed strata."""
    ok = eligible(p)
    i = np.flatnonzero(ok)
    assigned = future.assignment
    levels = calibration(pred[i, assigned[i]], future.response[i])
    by_arm = {}
    for a in range(3):
        mask = ok & (assigned == a)
        cal = calibration(pred[mask, a], future.response[mask])
        by_arm[str(a)] = {k: cal[k] for k in ("n", "brier", "ece")}
    tau = pred[i, 1:] - pred[i, :1]
    truth = future.probabilities
    delta = truth[i, 1:] - truth[i, :1]
    pseudo = gamma[i, 1:] - gamma[i, :1]
    groups = []
    for j in range(2):
        bins = np.digitize(tau[:, j], [0.0, 0.05, 0.15])
        for k in range(4):
            use = bins == k
            if use.any():
                groups.append(
                    dict(
                        arm=j + 1,
                        bin=k,
                        n=int(use.sum()),
                        forecast=float(tau[use, j].mean()),
                        aipw=float(pseudo[use, j].mean()),
                        truth=float(delta[use, j].mean()),
                    )
                )
    return dict(
        brier=levels["brier"],
        ece=levels["ece"],
        calibration_by_arm=by_arm,
        uplift_rmse=float(np.sqrt(np.mean((tau - delta) ** 2))) if len(i) else None,
        uplift_bins=groups,
    )


def costs_and_effects(p, rows, prob, future, cost=COST) -> dict:
    i, arm = indices(rows)
    actual = future.probabilities
    effect = actual[i, arm] - actual[i, 0]
    contribution = gains(p)[i]
    achieved = contribution * effect - cost
    forecast = contribution * (prob[i, arm] - prob[i, 0]) - cost
    with_support = int((future.uniforms[i] < actual[i, arm]).sum())
    without = int((future.uniforms[i] < actual[i, 0]).sum())
    return dict(
        score=float(achieved.sum()),
        forecast=float(forecast.sum()),
        eligible=int(eligible(p).sum()),
        treated=len(rows),
        cost_k=len(rows) * cost,
        expected_sustained_gain=float(effect.sum()),
        durable_with=with_support,
        durable_without=without,
        incremental_realized=with_support - without,
        harmful=int((effect < 0).sum()),
        unnecessary=int((effect <= 0).sum()),
        wasted_cost_k=cost * int((effect <= 0).sum()),
        unprofitable=int((achieved <= 0).sum()),
    )


def group_counts(p, rows, future) -> dict:
    ok = eligible(p)
    i, arm = indices(rows)
    effect = future.probabilities[i, arm] - future.probabilities[i, 0]
    slices = {
        "region": (p["region"], 4),
        "segment": (p["segment"], 3),
        "digital": ((p["digital"] >= 0.5).astype(int), 2),
    }
    out = {}
    for name, (col, size) in slices.items():
        out[name] = []
        for j in range(size):
            mask = col == j
            out[name].append(
                {
                    "eligible": int((mask & ok).sum()),
                    "treated": int(mask[i].sum()),
                    "harmful": int((mask[i] & (effect < 0)).sum()),
                }
            )
    return out


def evaluate(p: dict, fits: Fits, decisions: dict, future: Future) -> tuple[dict, dict]:
    """Use one common AIPW nuisance predictor across policies for paired comparisons."""
    m = gains(p)
    gamma = aipw(fits.old, future.assignment, future.response)
    methods = {}
    components = {}
    for key in METHODS:
        pred = fits.candidate if key == "candidate" else fits.old
        rows = decisions[key]
        i, a = indices(rows)
        point = np.zeros(len(m))
        point[i] = m[i] * (fits.old[i, a] - fits.old[i, 0]) - COST
        residual = np.zeros(len(m))
        residual[i] = m[i] * (gamma[i, a] - gamma[i, 0]) - COST - point[i]
        components[key] = point, residual
        methods[key] = dict(
            status="FEASIBLE",
            violations=0,
            **costs_and_effects(p, rows, pred, future),
            **reliability(pred, p, future, gamma),
            ope=randomized_interval(point, residual),
            groups=group_counts(p, rows, future),
        )
    cand, ref = components["candidate"], components["reference"]
    return methods, randomized_interval(cand[0] - ref[0], cand[1] - ref[1])
