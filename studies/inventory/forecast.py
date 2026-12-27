"""Learn from the masked past only. Column zero corresponds to day -42."""

from dataclasses import dataclass

import numpy as np

PERIOD = 14
ORIGINS = (21, 28, 35)
GAP = 3
SHRINK = 42
SAMPLES = 128
PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43)


@dataclass(frozen=True)
class Forecast:
    mean: np.ndarray
    scale: np.ndarray
    paths: np.ndarray  # machine x scenario x relative day
    validation: np.ndarray  # held-out predictions in historical order


def _history(values) -> np.ndarray:
    a = np.asarray(values)
    if (a.ndim != 2 or a.shape[1] != 42 or not 1 <= len(a) <= 180
            or a.dtype.kind not in "iu" or np.any(a < -1) or np.any(a > 10_000)):
        raise ValueError("Expected a nonempty matrix of 42 days, -1 for unavailable")
    return a.astype(np.int64)


def _predict(past: np.ndarray, origin: int, length: int) -> np.ndarray:
    """Pool calendar factors, then estimate each rate per unit of seasonal exposure."""
    t = np.arange(past.shape[1])
    observed = past >= 0
    amounts = np.maximum(past, 0)
    numerator = np.bincount(t % PERIOD, amounts.sum(axis=0), minlength=PERIOD)
    counts = np.bincount(t % PERIOD, observed.sum(axis=0), minlength=PERIOD)
    fallback = numerator.sum() / max(1, counts.sum())
    phase = np.divide(numerator, counts, out=np.full(PERIOD, fallback), where=counts > 0)
    level = phase.mean()
    season = phase / level if level else np.ones(PERIOD)
    weights = 1 + (t >= len(t) - 7).astype(int)
    exposure = (observed * weights * season[t % PERIOD]).sum(axis=1)
    rate = np.divide((amounts * weights).sum(axis=1), exposure,
                     out=np.full(len(past), level), where=exposure > 0)
    return rate[:, None] * season[(origin + np.arange(length)) % PERIOD]


def rolling(past: np.ndarray) -> np.ndarray:
    """The last three days at each simulated origin may not yet have arrived."""
    return np.hstack([_predict(past[:, :r - GAP], r, 7) for r in ORIGINS])


def _ranks() -> np.ndarray:
    """Rank-transform a deterministic Halton grid. Each column uses every rank once."""
    table = np.empty((SAMPLES, PERIOD), dtype=int)
    for day, base in enumerate(PRIMES):
        numbers = np.arange(1, SAMPLES + 1)
        points = np.zeros(SAMPLES)
        factor = 1.0
        while numbers.any():
            factor /= base
            points += factor * (numbers % base)
            numbers //= base
        table[np.argsort(points), day] = np.arange(SAMPLES)
    return table


def fit(values, *, individual: bool = True) -> Forecast:
    past = _history(values)
    mean = _predict(past, 42, PERIOD)
    validation = rolling(past)
    held = past[:, ORIGINS[0]:]
    mask = held >= 0
    z = np.clip((held - validation) / np.sqrt(np.maximum(1, validation)), -4, 4)
    # In the absence of validation evidence, keep the point forecast only.
    centered = np.where(mask, z - (z[mask].mean() if mask.any() else 0.0), 0.0)
    squares = (centered ** 2).sum(axis=1)
    pooled = squares.sum() / max(1, int(mask.sum()))
    if individual:
        variance = (squares + SHRINK * pooled) / (mask.sum(axis=1) + SHRINK)
    else:
        variance = np.full(len(past), pooled)
    scale = np.sqrt(variance)
    shocks = np.zeros((SAMPLES, PERIOD))
    if pooled > 0:
        ordered = np.sort(centered[mask])
        idx = ((2 * _ranks() + 1) * len(ordered)) // (2 * SAMPLES)
        shocks = ordered[idx] / np.sqrt(pooled)
    raw = mean[:, None, :] + np.sqrt(mean)[:, None, :] * scale[:, None, None] * shocks
    paths = np.floor(np.maximum(0, raw) + 0.5).astype(np.int64)
    return Forecast(mean, scale, paths, validation)
