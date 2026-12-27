"""Fit only on earlier mature logs. No test assignment, response, seed or regime."""

from dataclasses import dataclass, fields
import numpy as np
from scipy.special import expit

from projects.P10.learning import design, fit_logit

from . import METHODS
from .allocate import gains, optimize, ratio, risk
from .off_policy import evaluate
from .schema import Eligible, Trial

GRID = {"T": (2, 8, 32), "R": (8, 32, 128)}
FOLDS = 5


def features(x: Eligible):
    d = np.where(np.isnan(x.digital), 0.5, x.digital).astype(np.float64, copy=False)
    return np.column_stack(
        (
            design(
                x.level.astype(np.float64, copy=False),
                d,
                x.decline.astype(np.float64, copy=False),
                x.recent,
                x.segment.astype(float),
            ),
            np.isnan(x.digital).astype(float),
        )
    )


def _canonical(log):
    """Order before doing floating point reductions, never fit on the ID."""
    idx = np.argsort(log.x.uid)
    p = {f.name: getattr(log.x, f.name)[idx] for f in fields(log.x) if f.name != "day"}
    return Trial(
        Eligible(log.x.day, **p), log.observed[idx], log.arm[idx], log.probability[idx], log.y[idx]
    )


def nuisance_oof(z, uid, y):
    """The marginal regression never sees its held-out responses, even indirectly."""
    excluded = uid % FOLDS
    result = np.empty(len(y))
    for fold in range(FOLDS):
        hold = excluded == fold
        if not hold.any() or hold.all():
            raise ValueError("Empty fold")
        w = fit_logit(z[~hold], y[~hold], 8)
        result[hold] = expit(z[hold] @ w)
    return result


def residual_fit(z, y, arm, probabilities, marginal, ridge):
    """Joint two-contrast regression on randomized residuals, fixed baseline."""
    d = (arm[:, None] == np.array([1, 2])).astype(float) - probabilities[:, 1:]
    design_r = np.column_stack([z * d[:, [j]] for j in (0, 1)])
    penalty = np.tile([0.01] + [ridge] * (z.shape[1] - 1), 2)
    normal = design_r.T @ design_r + np.diag(penalty)
    target = design_r.T @ (y - marginal)
    beta = np.linalg.solve(normal, target)
    if not np.isfinite(beta).all() or np.max(np.abs(normal @ beta - target)) > 1e-7:
        raise ArithmeticError("Unresolved residual fit")
    return beta.reshape(2, -1)


@dataclass(frozen=True, slots=True)
class Fit:
    t: dict
    r: dict
    constant: np.ndarray
    selected: dict
    validation: dict

    def predict(self, x: Eligible, method: str, penalty=None) -> np.ndarray:
        z = features(x)
        if method == "constant":
            return np.broadcast_to(self.constant, (x.count, 3))
        lam = self.selected[method] if penalty is None else penalty
        if method == "T":
            return expit(z @ self.t[lam].T)
        if method != "R":
            raise ValueError("Unknown estimator")
        base = expit(z @ self.t[8][0])
        return np.column_stack((base, np.clip(base[:, None] + z @ self.r[lam].T, 0.0, 1.0)))

    def proof(self):
        return dict(
            weights={
                k: {str(p): w.tolist() for p, w in family.items()}
                for k, family in (("T", self.t), ("R", self.r))
            },
            constant=self.constant.tolist(),
            selected=self.selected,
            validation=self.validation,
        )


def fit(train: Trial, validation: Trial) -> Fit:
    train.check(-240, -120)
    validation.check(-120, 0)
    tr = _canonical(train)
    val = _canonical(validation)
    z = features(tr.x)
    t, r, constant = {}, {}, []
    for lam in GRID["T"]:
        weights = []
        for a in range(3):
            use = tr.arm == a
            weights.append(fit_logit(z[use], tr.y[use], lam))
            if lam == 8:
                constant.append(float(np.average(tr.y[use], weights=1 / tr.probability[use, a])))
        t[lam] = np.array(weights)
    marginal = nuisance_oof(z, tr.x.uid, tr.y)
    for lam in GRID["R"]:
        r[lam] = residual_fit(z, tr.y, tr.arm, tr.probability, marginal, lam)

    preliminary = Fit(t, r, np.array(constant), {}, {})
    q = preliminary.predict(val.x, "T", 8)
    results, selected = {}, {}
    for method, grid in GRID.items():
        result = {}
        for lam in grid:
            prob = preliminary.predict(val.x, method, lam)
            a, _ = optimize(val.x.uid, gains(val.x, prob), val.x.budget)
            result[str(lam)] = evaluate(val, a, q)["aipw_k"]
        results[method] = result
        selected[method] = max(grid, key=lambda v: result[str(v)])
    return Fit(t, r, preliminary.constant, selected, results)


@dataclass(frozen=True, slots=True)
class Plan:
    actions: dict
    forecasts: dict
    nuisance: np.ndarray
    opt_vnd: dict
    context: str


def decide(x: Eligible, fitted: Fit) -> Plan:
    x.check(0)
    forecasts = {m: fitted.predict(x, m) for m in ("constant", "T", "R")}
    q = fitted.predict(x, "T", 8)
    actions = {
        "none": np.zeros(x.count, dtype=np.int64),
        "risk": risk(x, forecasts["T"]),
        "ratio": ratio(x, gains(x, forecasts["T"])),
    }
    objectives = {}
    for method in ("T", "R"):
        scores = gains(x, forecasts[method])
        actions[method], objectives[method] = optimize(x.uid, scores, x.budget)
    if tuple(actions) != METHODS:
        raise ArithmeticError("Incomplete comparison")
    return Plan(actions, forecasts, q, objectives, x.digest())
