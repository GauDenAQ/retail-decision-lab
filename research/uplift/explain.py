"""Individual explanations and a separate exploratory development budget sweep."""

import numpy as np

from . import DAYS, DEVELOPMENT, FEES, NOTICE, SCENES, UNIT
from .allocate import best_value, gains, optimize, feasible
from .learn import decide, fit
from .simulate import generate, history, reveal
from .score import policy


def explain(seed):
    """No future outcomes needed for the forced-decision exercise."""
    if type(seed) is not int or seed not in DEVELOPMENT:
        raise ValueError("Use a development seed")
    fitted = fit(*history(seed))
    x, _ = generate(seed, 0)
    plan = decide(x, fitted)
    actions, probs = plan.actions["R"], plan.forecasts["R"]
    net = gains(x, probs)
    vnd = np.rint(1000 * net).astype(np.int64)
    examples = []
    # Show the most expensive selected channel and a compelling rejected alternative.
    for active in (True, False):
        candidates = np.flatnonzero((actions > 0) == active)
        if not candidates.size:
            continue
        i = int(
            candidates[np.argmax(actions[candidates] if active else vnd[candidates].max(axis=1))]
        )
        alternatives = []
        for a in (0, 1, 2):
            own = int(vnd[i, a - 1]) if a else 0
            rest = int(best_value(np.delete(vnd, i, axis=0), x.budget - FEES[a]))
            penalty = plan.opt_vnd["R"] - (own + rest)
            if penalty < 0 or (actions[i] == a and penalty):
                raise ArithmeticError("Invalid forced-decision certificate")
            alternatives.append(
                dict(
                    action=a,
                    day=DAYS[a],
                    fee_k=FEES[a],
                    predicted_probability=float(probs[i, a]),
                    own_net_vnd=own,
                    portfolio_loss_if_forced_vnd=penalty,
                )
            )
        examples.append(
            dict(
                id=int(x.uid[i]),
                margin_k=float(x.margin[i]),
                selected=int(actions[i]),
                options=alternatives,
            )
        )
    return dict(
        notice=NOTICE,
        seed=seed,
        method="R",
        budget_k=x.budget,
        optimum_forecast_vnd=plan.opt_vnd["R"],
        examples=examples,
    )


def frontier(seed):
    """Post hoc exercise only. Keep both fitted models and penalties fixed."""
    if type(seed) is not int or seed not in DEVELOPMENT:
        raise ValueError("Use a development seed")
    fitted = fit(*history(seed))
    x, hidden = generate(seed, 0)
    frozen = []
    for name in ("T", "R"):
        probabilities = fitted.predict(x, name)
        values = gains(x, probabilities)
        previous = 0
        for budget in (0, x.budget // 4, x.budget // 2, x.budget, 2 * x.budget):
            actions, total = optimize(x.uid, values, budget)
            cost = feasible(actions, x.count, budget)
            if total < previous or total != best_value(np.rint(values * 1000), budget):
                raise ArithmeticError("Incorrect forecast frontier")
            previous = total
            frozen.append((name, probabilities, actions, total, cost, budget))
    truth = {scene: reveal(x, hidden, scene)[1] for scene in SCENES}
    result = []
    for name, probabilities, actions, total, cost, budget in frozen:
        scored = {
            scene: policy(x, actions, p, hidden.shared_u, probabilities)["score_k"]
            for scene, p in truth.items()
        }
        result.append(
            dict(
                method=name,
                budget_k=budget,
                cost_k=cost,
                forecast_vnd=total,
                online=int((actions == 1).sum()),
                assisted=int((actions == 2).sum()),
                score_k=scored,
            )
        )
    return dict(notice=NOTICE, unit=UNIT, seed=seed, scope="exploratory", results=result)
