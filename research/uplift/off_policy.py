"""Evaluate a precommitted policy from one randomized outcome per person.

No dependency on the simulator, hidden responses or the policy optimizer.
"""

import numpy as np

from . import FEES
from .schema import Trial, choices, effective, probabilities


def evaluate(log: Trial, actions: np.ndarray, nuisance: np.ndarray) -> dict:
    """Total net gain vs no contact. Nuisance is fixed before the scored trial."""
    x = log.x
    log.check(x.day, {-120: 0, 0: 95, -240: -120}[x.day])
    n = x.count
    actions = choices(actions, n)
    nuisance = probabilities(nuisance, n)
    spent = int(np.take(FEES, actions).sum())
    if spent > x.budget:
        raise ValueError("Policy exceeds budget")

    # Skipped persons have exactly zero contrast. Never estimate their costs via IPW.
    i = np.flatnonzero(actions)
    act = actions[i]
    y = log.y[i]
    wa = (log.arm[i] == act) / log.probability[i, act]
    w0 = (log.arm[i] == 0) / log.probability[i, 0]
    qa, q0 = nuisance[i, act], nuisance[i, 0]
    aipw = (qa - q0) + wa * (y - qa) - w0 * (y - q0)
    ips = (wa - w0) * y
    return dict(
        aipw_k=float(x.margin[i] @ aipw - spent),
        ipw_k=float(x.margin[i] @ ips - spent),
        direct_k=float(x.margin[i] @ (qa - q0) - spent),
        aipw_durable=float(aipw.sum()),
        matches=int(np.count_nonzero(wa)),
        controls=int(np.count_nonzero(w0)),
        ess_match=effective(wa[wa > 0]),
        ess_control=effective(w0[w0 > 0]),
    )
