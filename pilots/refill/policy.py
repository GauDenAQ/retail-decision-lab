"""The policy sees only public history and previously served volumes, never a simulation seed."""

from dataclasses import dataclass

import numpy as np
from scipy.special import gammainc, gammaln

from projects.P13 import model
from studies.inventory.forecast import Forecast, fit
from studies.inventory.policy import plan, select


@dataclass(frozen=True)
class Window:
    available: np.ndarray
    served: np.ndarray


def initial(data: dict):
    locked = plan(data)
    return fit(data["history"]), {"baseline": locked["baseline"], "reference": locked["candidate"]}


def _checked(mu, window):
    mean = np.asarray(mu, dtype=float)
    stock, paid = np.asarray(window.available), np.asarray(window.served)
    if (mean.ndim != 2 or not mean.size or not np.isfinite(mean).all()
            or np.any(mean < 0) or stock.shape != mean.shape or paid.shape != mean.shape
            or stock.dtype.kind not in "iu" or paid.dtype.kind not in "iu"
            or np.any(stock < 0) or np.any(paid < 0) or np.any(paid > stock)):
        raise ValueError("Incomplete or physically inconsistent observation window")
    return mean, stock, paid


def estimate(mu, window: Window, *, censored: bool) -> float:
    """Bounded mode of the penalized common Poisson multiplier, or smoothed raw ratio."""
    mean, stock, paid = _checked(mu, window)
    h = 0.5 * mean.sum() / mean.shape[1]
    if h == 0:
        return 1.0
    if not censored:
        return float(np.clip((paid.sum() + h) / (mean.sum() + h), 0.2, 2.0))
    exact = (paid < stock) & (mean > 0)
    cens = (paid == stock) & (stock > 0) & (mean > 0)
    intercept = h + paid[exact].sum()
    slope = h + mean[exact].sum()
    if not np.any(cens):
        return float(np.clip(intercept / slope, 0.2, 2.0))
    a = stock[cens].astype(float)
    mu_c = mean[cens]
    log_factorial = gammaln(a + 1)

    def derivative(r):
        # r * d log P(X>=a)/dr = a * P(X=a) / P(X>=a).
        x = r * mu_c
        tail = gammainc(a, x)
        pmf = np.exp(a * np.log(x) - x - log_factorial)
        # For a nonrepresentable extreme tail, calculate the conditional mass by series.
        weight = np.divide(pmf, tail, where=tail > 1e-280, out=np.zeros_like(x))
        tiny = tail <= 1e-280
        if tiny.any():
            term = np.ones_like(x[tiny])
            denom = term.copy()
            for j in range(1, 100):
                term *= x[tiny] / (a[tiny] + j)
                denom += term
                if np.all(term < 1e-16 * denom):
                    break
            weight[tiny] = 1 / denom
        return float(intercept - slope * r + np.sum(a * weight))

    left, right = 0.2, 2.0
    if derivative(left) <= 0:
        return left
    if derivative(right) >= 0:
        return right
    for _ in range(36):
        mid = (left + right) / 2
        if derivative(mid) > 0:
            left = mid
        else:
            right = mid
    return (left + right) / 2


def remaining(data: dict, start: int, stock, budget: int, mean: np.ndarray) -> dict:
    return model.from_forecast(
        np.floor(mean[:, start:] + 0.5).astype(int), stock, data["capacities"], budget,
        ids=data["ids"], terminal=data["terminal"], trip_cost=data["trip_cost"],
        holding=data["holding"], penalty=data["penalty"],
    )


def revise(data: dict, forecast: Forecast, kind: str, start: int, window: Window,
           budget: int, continuation: list[dict]) -> tuple[list[dict], float]:
    """Commit a new suffix using just one past window. All dates returned are absolute."""
    if kind not in ("simple", "state", "naive", "candidate"):
        raise ValueError("Unknown adaptive policy")
    if not isinstance(window, Window) or np.ndim(window.available) != 2:
        raise ValueError("Missing observation window")
    width = np.shape(window.available)[1]
    if not 0 < width <= start < forecast.mean.shape[1] or not 0 <= budget <= data["visits"]:
        raise ValueError("Invalid decision epoch or quota")
    mu = forecast.mean[:, start-width:start]
    _, available, served = _checked(mu, window)
    if np.any(available > np.asarray(data["capacities"])[:, None]):
        raise ValueError("Observed supply over capacity")
    factor = 1.0 if kind == "state" else estimate(mu, window, censored=kind == "candidate")
    stock = available[:, -1] - served[:, -1]
    suffix = remaining(data, start, stock, budget, forecast.mean * factor)
    if kind == "simple":
        relative = model.buffered(suffix, {})["rows"]
    else:
        old = [{**r, "day": r["day"] - start} for r in continuation]
        center = forecast.mean[:, None, start:]
        previous = forecast.paths[:, :, start:]
        raw = factor * center + np.sqrt(factor) * (previous - center)
        paths = np.floor(np.maximum(raw, 0.0) + 0.5).astype(np.int64)
        relative = select(suffix, paths, [old])
    return [{**r, "day": r["day"] + start} for r in relative], factor
