"""Pooled factors fitted from the available history only. No solver or future inputs."""

from functools import lru_cache

import numpy as np
from scipy.special import ndtri
from scipy.stats import qmc

POWER = 14


@lru_cache(maxsize=1)
def _quadrature():
    # Fixed quadrature, independent of the data generator. Never skip or thin the net.
    u = qmc.Sobol(d=32, scramble=True, rng=0).random_base2(POWER)
    z = ndtri(np.clip(u, 1e-14, 1 - 1e-14))
    z.flags.writeable = False
    return z


def estimate(data):
    """Exchangeable log-covariances and additive level effects on a balanced 3x2x4 grid."""
    loss = np.asarray(data["loss"])
    order = np.asarray(data["keys"])
    groups = order.T
    if (
        loss.ndim != 2
        or loss.shape[0] < 2
        or loss.shape[1] != 24
        or not np.isfinite(loss).all()
        or (loss <= 0).any()
        or (loss > 1).any()
        or order.shape != (24, 3)
        or len(np.unique(order, axis=0)) != 24
        or any(set(idx) != set(range(size)) for idx, size in zip(groups, (3, 2, 4)))
    ):
        raise ValueError("positive losses on a complete product-tenor-region grid required")
    log_rates = np.log(loss)
    covariance = np.cov(log_rates, rowvar=False)
    total = float(np.trace(covariance) / 24)
    p, _, r = groups
    same_p = np.equal.outer(p, p)
    same_r = np.equal.outer(r, r)
    common = max(0.0, float(covariance[~same_p & ~same_r].mean()))
    product = max(0.0, float(covariance[same_p & ~same_r].mean()) - common)
    region = max(0.0, float(covariance[~same_p & same_r].mean()) - common)
    individual = max(0.0, total - common - product - region)
    var = np.array([common, product, region, individual])
    if var.sum() > 0:
        var *= total / var.sum()

    # Project 24 cell estimates onto the main effects. No cell interactions are fitted.
    levels = np.exp(log_rates.mean(axis=0) + total / 2)
    overall = levels.mean()
    mu = np.full(24, overall)
    for idx in groups:
        means = np.bincount(idx, weights=levels) / np.bincount(idx)
        mu += means[idx] - overall
    return np.clip(mu, 1e-10, 1), var


def regimes(data):
    mu, var = estimate(data)
    p, t, g = np.asarray(data["keys"]).T
    z = _quadrature()
    # Common random numbers across the two fitted regimes. Variance per cell stays fixed.
    residual = np.sqrt(var[1]) * z[:, 1 + p] + np.sqrt(var[2]) * z[:, 4 + g]
    residual += np.sqrt(var[3]) * z[:, 8 + 8 * p + 4 * t + g]
    distributions = []
    for shift in (0, 0.5):
        common = np.sqrt(var[0] + shift * var[1:].sum()) * z[:, :1]
        log_shocks = common + np.sqrt(1 - shift) * residual - var.sum() / 2
        # Fitted losses use only a generic [0,1] bound, not the generator's clipping rule.
        losses = np.exp(np.minimum(np.log(mu) + log_shocks, 0))
        distributions.append(np.ascontiguousarray(losses))
    return distributions
