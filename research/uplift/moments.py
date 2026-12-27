"""Simulator-only diagnostic. Integrate all assignments and binary responses.

Added after looking at the development discrepancy. Never used by a decision.
"""

import numpy as np

from . import FEES
from .schema import choices, probabilities


def contrast(log, nuisance, r, t, latent, methods):
    """Exact conditional moments of the paired R minus T AIPW contrast.

    Fix the batch, trained functions, forecasts, latent probabilities and decisions,
    then average over the independent logged action and binary response of each row.
    """
    n = log.x.count
    nuisance = probabilities(nuisance, n)
    latent = probabilities(latent, n)
    r, t = choices(r, n), choices(t, n)
    row = np.arange(n)
    v = log.x.margin
    cost = np.take(FEES, r) - np.take(FEES, t)
    primary = v * (latent[row, r] - latent[row, t]) - cost
    direct = v * (nuisance[row, r] - nuisance[row, t]) - cost
    mean = np.zeros(n)
    centered = np.zeros(n)
    observed = np.zeros(n)
    for logged in range(3):
        e = log.probability[:, logged]
        p = latent[:, logged]
        weight = v * ((r == logged).astype(int) - (t == logged).astype(int)) / e
        for outcome, probability in ((0, 1 - p), (1, p)):
            value = direct + weight * (outcome - nuisance[:, logged])
            mass = e * probability
            mean += mass * value
            centered += mass * (value - primary) ** 2
            used = (log.arm == logged) & (log.y == outcome)
            observed[used] = value[used]
    if not np.allclose(mean, primary, atol=1e-9, rtol=0):
        raise ValueError("AIPW conditional expectation is not the latent policy contrast")
    for field, result in (("aipw_k", observed.sum()), ("score_k", mean.sum())):
        posted = methods["R"][field] - methods["T"][field]
        if not np.isclose(posted, result, atol=1e-7, rtol=0):
            raise ValueError(f"Wrong paired {field} contrast")
    return dict(
        active_rows=int(np.sum(r != t)),
        max_identity_error_k=float(np.max(np.abs(mean - primary))),
        aipw_error_k=float(observed.sum() - primary.sum()),
        variance_k2=float(centered.sum()),
    )


def aggregate(rows):
    """Use independent trial seeds. The three environments are never pooled."""
    panel = [r["moment_check"] for r in rows]
    sigma = float(np.sqrt(sum(d["variance_k2"] for d in panel)) / len(panel))
    difference = float(np.mean([d["aipw_error_k"] for d in panel]))
    return dict(
        mean_active_rows=float(np.mean([d["active_rows"] for d in panel])),
        max_identity_error_k=max(d["max_identity_error_k"] for d in panel),
        mean_aipw_error_k=difference,
        conditional_sd_of_mean_k=sigma,
        standardized_error=difference / sigma if sigma else None,
    )
