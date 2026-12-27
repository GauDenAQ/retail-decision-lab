"""Independent paired statistics without SciPy, NumPy or experiment modules."""

from fractions import Fraction
from functools import lru_cache
import math

TIE = 1e-8


def _ratio(x, a, b):
    """Regularized incomplete beta from a positive series.

    d/dx [x^a (1-x)^b sum(c_k x^k)] is x^(a-1) (1-x)^(b-1) when
    c_0=1/a and c_k/c_(k-1)=(a+b+k-1)/(a+k). Bound the uncomputed
    positive tail by a geometric sum. Only evaluate the well-scaled side.
    """
    if x == 0:
        return 0.0
    terms = [1.0]
    for k in range(1, 100001):
        q = x * ((a + b + k - 1) / (a + k))
        terms.append(terms[-1] * q)
        ceiling = max(q, x)
        if ceiling < 1 and terms[-1] <= (1 - ceiling) * 1e-18:
            break
    else:
        raise ArithmeticError("Incomplete beta series did not converge")
    log_scale = math.lgamma(a + b) - math.lgamma(a + 1) - math.lgamma(b)
    return math.exp(a * math.log(x) + b * math.log1p(-x) + log_scale + math.log(math.fsum(terms)))


def tail(stat, df):
    """Two-sided t tail. The small tail is evaluated directly, never as 1-CDF."""
    if type(df) is not int or df < 1 or math.isnan(stat):
        raise ValueError("Invalid t statistic")
    t2 = stat * stat
    if math.isinf(t2):
        # For very large t and one degree of freedom, t² can overflow while p is still finite.
        a = df / 2
        return math.exp(
            a * (math.log(df) - 2 * math.log(abs(stat)))
            + math.lgamma(a + 0.5)
            - math.lgamma(a + 1)
            - math.lgamma(0.5)
        )
    x = df / (df + t2)
    a = df / 2
    if x <= (a + 1) / (a + 2.5):
        return _ratio(x, a, 0.5)
    return 1 - _ratio(t2 / (df + t2), 0.5, a)


@lru_cache(maxsize=16)
def critical(df):
    lo, hi = 0.0, 1.0
    while tail(hi, df) > 0.05:
        hi *= 2
    for _ in range(64):
        mid = (lo + hi) / 2
        if tail(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired(values):
    data = list(values)
    n = len(data)
    if n < 2 or any(type(x) not in (float, int) or not math.isfinite(x) for x in data):
        raise ValueError("Finite paired observations required")
    raw = sorted(map(Fraction, data))
    center = sum(raw) / n
    variance = sum((x - center) ** 2 for x in raw) / (n - 1)
    mean = float(center)
    sd = math.sqrt(variance)
    se = sd / math.sqrt(n)
    if variance and not se:
        raise ArithmeticError("Underflow in a nonconstant sample")
    q, w = divmod(n - 1, 10)
    p10 = (raw[q] * (10 - w) + raw[q + 1] * w) / 10
    result = {
        "n": n,
        "mean": mean,
        "sd": sd,
        "min": float(raw[0]),
        "max": float(raw[-1]),
        "median": float((raw[(n - 1) // 2] + raw[n // 2]) / 2),
        "p10": float(p10),
        "wins": sum(x > TIE for x in data),
        "ties": sum(abs(x) <= TIE for x in data),
        "losses": sum(x < -TIE for x in data),
        "ci95": None,
        "p_two_sided": None,
    }
    if se:
        width = critical(n - 1) * se
        result["ci95"] = [mean - width, mean + width]
        result["p_two_sided"] = tail(mean / se, n - 1)
    return result


def holm(probabilities):
    """Closed form across distinct p-values, retaining degenerate family members."""
    if not probabilities:
        raise ValueError("Empty family")
    observed = [p for p in probabilities.values() if p is not None]
    if any(type(p) not in (float, int) or not 0 <= p <= 1 for p in observed):
        raise ValueError("Invalid probability")
    products = {p: p * (len(probabilities) - sum(x < p for x in observed)) for p in observed}
    return {
        key: None if p is None else min(1.0, max(v for k, v in products.items() if k <= p))
        for key, p in probabilities.items()
    }


def contrasts(group):
    """Align scores by seed first, then compute both requested three-scenario effects."""
    average = []
    worst = []
    for seed in sorted(group):
        cases = group[seed]
        a = [cases[s]["candidate"] for s in ("base", "shift", "reversal")]
        b = [cases[s]["reference"] for s in ("base", "shift", "reversal")]
        average.append(math.fsum(x - y for x, y in zip(a, b, strict=True)) / 3)
        worst.append(min(a) - min(b))
    return average, worst
