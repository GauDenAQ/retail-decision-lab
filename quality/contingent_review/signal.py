"""Historical forecast and censored-window reconstruction, independent of P13 imports."""
import numpy as np

from . import TIMES, digest, require


def public_mean(values):
    x = np.array(values)
    require(x.ndim == 2 and x.shape[1] == 42 and x.dtype.kind in "iu" and
            np.min(x) >= -1, "historical matrix")
    rates = []
    default = float(x[x >= 0].mean()) if np.any(x >= 0) else 0.
    for day in range(14):
        group = x[:, day::14]
        known = group[group >= 0]
        rates.append(float(known.mean()) if known.size else default)
    month = np.asarray(rates)
    factor = month/month.mean() if month.mean() else np.ones(14)
    # Count the last week twice in each ATM's exposure.
    weighted = np.hstack((x, x[:, -7:]))
    periods = np.r_[np.tile(factor, 3), factor[-7:]]
    amount = np.maximum(weighted, 0).sum(axis=1)
    time = np.sum((weighted >= 0)*periods, axis=1)
    scale = np.divide(amount, time, out=np.full(len(x), month.mean()), where=time > 0)
    return np.outer(scale, factor)


def estimate(mu, available, paid):
    """Solve the score via a positive survival series, no gamma special functions."""
    weight = mu.sum()/(2*mu.shape[1])
    if not weight:
        return 1.
    clear = (available > paid) & (mu > 0)
    hidden = (available > 0) & (available == paid) & (mu > 0)
    fixed = weight + paid[clear].sum()
    slope = weight + mu[clear].sum()
    if not np.any(hidden):
        return float(min(2., max(.2, fixed/slope)))
    a, u = available[hidden].astype(float), mu[hidden]
    # P(X>=a)/P(X=a) = 1 + x/(a+1) + x^2/((a+1)(a+2)) + ...
    terms = (u[:, None] / (a[:, None] + np.arange(1, 121))).cumprod(axis=1)
    require(np.all(terms[:, -1]*2.**120 < 1e-15), "tail remainder")
    indices = np.arange(1, 121)

    def score(z):
        return fixed-slope*z + np.sum(a/(1+terms @ (z**indices)))
    lo, hi = .2, 2.
    if score(lo) <= 0:
        return lo
    if score(hi) >= 0:
        return hi
    for _ in range(42):
        z = (lo+hi)/2
        if score(z) < 0:
            hi = z
        else:
            lo = z
    return (lo+hi)/2


def identify(mean, day, history, share):
    require(day in TIMES[:-1] and all(x.shape == (len(mean), day) for x in history),
            "only completed observations")
    supply, served = history
    require(np.all((served >= 0) & (served <= supply)), "observations")
    windows = [[supply[:, i:j].tolist(), served[:, i:j].tolist()]
               for i, j in zip(TIMES, TIMES[1:]) if j <= day]
    sig = digest(windows)
    if not day:
        return "NQH", [], sig
    old = slice(0, min(day, 7))
    earlier = estimate(mean[:, old], supply[:, old], served[:, old])
    if day == 10:
        last = estimate(mean[:, 7:10], supply[:, 7:], served[:, 7:])
        group = "N" if earlier >= .75 else "Q" if last < 1. else "H"
        return group, [earlier, last], sig
    group = "N" if earlier >= .75 else "H" if day == 7 and not share else "QH"
    return group, [earlier], sig
