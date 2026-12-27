"""Evaluate once frozen. Keep the latent benchmark separate from feasible plans."""

import numpy as np

from . import FEES, METHODS
from .allocate import best_value, feasible, gains, optimize, ratio, risk, to_vnd
from .learn import Plan
from .moments import contrast
from .off_policy import evaluate
from .schema import choices, probabilities, vector


def calibration(log, forecast, truth):
    """Arm-wise Hájek-weighted Brier and five-bin ECE on the randomized audit log."""
    forecast = probabilities(forecast, log.x.count)
    truth = probabilities(truth, log.x.count)
    rows = []
    for a in range(3):
        take = log.arm == a
        pred = forecast[take, a]
        y = log.y[take]
        weight = 1 / log.probability[take, a]
        weight /= weight.sum()
        label = np.minimum((pred * 5).astype(int), 4)
        bins = np.bincount(label, weight * (pred - y), minlength=5)
        rows.append(
            dict(
                brier=float(weight @ ((pred - y) ** 2)),
                ece=float(np.abs(bins).sum()),
                mean_prediction=float(weight @ pred),
                frequency=float(weight @ y),
            )
        )
    delta_err = (forecast[:, 1:] - forecast[:, :1]) - (truth[:, 1:] - truth[:, :1])
    return dict(
        brier=float(np.mean([q["brier"] for q in rows])),
        ece=float(np.mean([q["ece"] for q in rows])),
        rmse_uplift=float(np.sqrt(np.mean(delta_err**2))),
        rmse_by_arm=np.sqrt(np.mean(delta_err**2, axis=0)).tolist(),
        arms=rows,
    )


def policy(x, action, truth, uniform, prediction):
    """Expected and realized outcomes. The realized pair uses shared simulator noise."""
    action = choices(action, x.count)
    prediction = probabilities(prediction, x.count)
    truth = probabilities(truth, x.count)
    vector(uniform, x.count, "f", 0.0, np.nextafter(1.0, 0.0))
    row = np.arange(x.count)
    active = action != 0
    fee = np.take(FEES, action)
    p0, pa = truth[:, 0], truth[row, action]
    change = pa - p0
    u0, ua = uniform < p0, uniform < pa
    gain = x.margin * change - fee
    pred = (prediction[row, action] - prediction[:, 0]) * x.margin - fee

    def group(mask):
        treated = mask & active
        return dict(
            n=int(mask.sum()),
            contacts=int(treated.sum()),
            harmed=int(np.sum(treated & (change < 0))),
            nonpositive=int(np.sum(treated & (change <= 0))),
            uncovered=int(np.sum(treated & (gain <= 0))),
            score_k=float(gain[mask].sum()),
            expected_durable=float(change[mask].sum()),
            help_mass=float(np.maximum(change[mask], 0).sum()),
            harm_mass=float(np.maximum(-change[mask], 0).sum()),
        )

    return dict(
        **group(np.ones(x.count, bool)),
        strata=[group(x.stratum == g) for g in range(3)],
        forecast_k=float(pred.sum()),
        cost_k=int(fee.sum()),
        online=int(np.sum(action == 1)),
        assisted=int(np.sum(action == 2)),
        realized_k=float(x.margin @ (ua.astype(float) - u0) - fee.sum()),
        helped=int(np.sum(~u0 & ua)),
        lost=int(np.sum(u0 & ~ua)),
    )


def check_allocation(x, plan: Plan):
    x.check(0)
    if x.digest() != plan.context:
        raise ValueError("Plan is attached to a different ordered client panel")
    if set(plan.actions) != set(METHODS) or set(plan.opt_vnd) != {"R", "T"}:
        raise ValueError("Missing policy or certificate")
    if set(plan.forecasts) != {"constant", "T", "R"}:
        raise ValueError("Missing forecast model")
    for matrix in (*plan.forecasts.values(), plan.nuisance):
        probabilities(matrix, x.count)
    reference = plan.forecasts["T"]
    if not np.array_equal(plan.actions["risk"], risk(x, reference)) or not np.array_equal(
        plan.actions["ratio"], ratio(x, gains(x, reference))
    ):
        raise ValueError("Incorrect risk or value-to-cost comparator")
    for method, actions in plan.actions.items():
        feasible(actions, x.count, x.budget)
        if method == "none" and actions.any():
            raise ValueError("Nonempty no-contact policy")
        if method in plan.opt_vnd:
            gain = gains(x, plan.forecasts[method])
            values = to_vnd(gain, x.count)
            selected = np.flatnonzero(actions)
            achieved = values[selected, actions[selected] - 1].sum()
            if (
                type(plan.opt_vnd[method]) is not int
                or achieved != plan.opt_vnd[method]
                or achieved != best_value(values, x.budget)
                or not np.array_equal(actions, optimize(x.uid, gain, x.budget)[0])
            ):
                raise ValueError("Incorrect integer objective or non-optimal plan")


def assess(plan: Plan, log, truth, uniform):
    x = log.x
    log.check(0, 95)
    if plan.context != x.digest():
        raise ValueError("Scoring trial does not match the policy panel")
    truth = probabilities(truth, x.count)
    if truth.shape != (x.count, 3) or uniform.shape != (x.count,):
        raise ValueError("Hidden score dimension mismatch")
    if not ((truth >= 0) & (truth <= 1)).all() or not ((uniform >= 0) & (uniform < 1)).all():
        raise ValueError("Invalid hidden probability")
    if not np.array_equal(log.y, uniform < truth[np.arange(x.count), log.arm]):
        raise ValueError("Observed arm and latent simulator disagree")

    ideal = best_value(gains(x, truth), x.budget)
    scores = {}
    for name, actions in plan.actions.items():
        reference = plan.forecasts["R" if name == "R" else "T"]
        metrics = policy(x, actions, truth, uniform, reference)
        if metrics["score_k"] > ideal + 1e-7:
            raise ValueError("Feasible action exceeds simulator upper bound")
        scores[name] = dict(
            **metrics,
            regret_k=max(0.0, ideal - metrics["score_k"]),
            **evaluate(log, actions, plan.nuisance),
        )
    return dict(
        truth_bound_k=ideal,
        log=log.report(),
        methods=scores,
        moment_check=contrast(
            log, plan.nuisance, plan.actions["R"], plan.actions["T"], truth, scores
        ),
        calibration={k: calibration(log, q, truth) for k, q in plan.forecasts.items()},
    )
