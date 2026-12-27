"""A two-sided paired test on 100 independent clusters, never on repeated rows."""

from math import exp, fsum, lgamma, log, log1p, pi, sqrt
from statistics import mean, median, stdev

from . import close, require

DF = 99


def probability(t):
    """Two-sided t_99 tail. Avoid 1-CDF cancellation in the far tail."""
    t = abs(t)
    a = DF / 2
    c = lgamma(a + 0.5) - lgamma(a) - 0.5 * log(pi)
    if t <= 1.5:
        # At these t values the remaining two tails carry at least 13%.
        n = 1024
        h = t / n
        f = [exp(-(a + 0.5) * log1p((i * h) ** 2 / DF)) for i in range(n + 1)]
        area = (f[0] + f[-1] + 4 * fsum(f[1::2]) + 2 * fsum(f[2:n:2])) * h / 3
        return 1 - 2 * exp(c) * area / sqrt(DF)
    # I_x(a,1/2), x = df/(df+t^2). Expand (1-u)^-1/2 with positive terms.
    x = DF / (DF + t * t)
    terms = [1 / a]
    coef = 1.0
    for k in range(1, 10000):
        coef *= x * (1 - 0.5 / k)
        terms.append(coef / (k + a))
        if terms[-1] / (1 - x) < 1e-18:
            return exp(c + a * log(x)) * fsum(terms)
    raise ArithmeticError("tail convergence")


def critical():
    lo, hi = 1.0, 3.0
    for _ in range(52):
        t = (lo + hi) / 2
        if probability(t) > 0.05:
            lo = t
        else:
            hi = t
    return (lo + hi) / 2


CRITICAL = critical()


def stats(values, eps=1e-8):
    values = sorted(values)
    require(len(values) == 100, "expected 100 clusters")
    m, sd = mean(values), stdev(values)
    wins = sum(x > eps for x in values)
    losses = sum(x < -eps for x in values)
    half = CRITICAL * sd / 10
    return dict(
        n=100,
        mean=m,
        sd=sd,
        wins=wins,
        ties=100 - wins - losses,
        losses=losses,
        p10=0.1 * values[9] + 0.9 * values[10],
        median=median(values),
        min=values[0],
        max=values[-1],
        ci95=[m - half, m + half] if sd else None,
        p_two_sided=probability(10 * m / sd) if sd else None,
    )


def compare(values, published, label, *, eps=1e-8, interval=True):
    local = stats(values, eps)
    for key in ("n", "wins", "ties", "losses", "mean", "median", "p10", "min", "max"):
        field = key if key in published else {"min": "lowest", "max": "highest"}[key]
        close(local[key], published[field], f"{label}: {key}", atol=1e-8)
    if interval:
        close(local["sd"], published["sd"], f"{label}: sd")
        if local["sd"] == 0:
            require(
                published["ci95"] is None and published["p_two_sided"] is None,
                "degenerate inference",
            )
        else:
            for x, y in zip(local["ci95"], published["ci95"], strict=True):
                close(x, y, f"{label}: interval", atol=1e-8 + 1e-11 * local["sd"])
            close(
                local["p_two_sided"],
                published["p_two_sided"],
                f"{label}: p",
                atol=0.0,
                rtol=1e-9,
            )
    return local


def holm(primary):
    pairs = sorted((v["p_two_sided"], k) for k, v in primary.items())
    p = 0.0
    adjusted = {}
    for i, (raw, key) in enumerate(pairs):
        p = max(p, min(1.0, (len(pairs) - i) * raw))
        adjusted[key] = p
    return adjusted
