"""Reference calculations independent of the workbench reporting implementation."""

from __future__ import annotations

from fractions import Fraction
import math

from scipy.special import betainc, betaincc, betaincinv

TIE = 1e-8


def _tails(stat: float, df: int) -> float:
    """Two-sided t tail via regularized incomplete beta; preserve precision near zero."""
    sq = stat * stat
    denominator = df + sq
    if sq < df:
        return float(betaincc(0.5, df / 2, sq / denominator))
    return float(betainc(df / 2, 0.5, df / denominator))


def _critical(df: int) -> float:
    ratio = betaincinv(df / 2, 0.5, 0.05)
    return math.sqrt(df * (1 - ratio) / ratio)


def paired(values) -> dict:
    """One observation per seed, in the original score unit."""
    data = list(values)
    count = len(data)
    if count < 2 or any(type(x) not in (float, int) or not math.isfinite(x) for x in data):
        raise ValueError("Expected at least two finite paired observations")
    data.sort()
    # Center exact rationals of the binary input, then round only the estimates.
    exact = [Fraction(x) for x in data]
    center = sum(exact) / count
    variance = sum((x - center) ** 2 for x in exact) / (count - 1)
    mean = float(center)
    sd = math.sqrt(variance)
    se = sd / math.sqrt(count)
    if variance and not se:
        raise ValueError("Nonconstant sample with underflowing standard error")
    if se:
        width = _critical(count - 1) * se
        interval = [mean - width, mean + width]
        p = _tails(abs(mean / se), count - 1)
    else:
        interval = p = None
    i, w = divmod(count - 1, 10)
    p10 = float((exact[i] * (10 - w) + exact[i + 1] * w) / 10)
    mid = float((exact[(count - 1) // 2] + exact[count // 2]) / 2)
    return dict(
        n=count,
        mean=mean,
        sd=sd,
        median=mid,
        p10=p10,
        min=data[0],
        max=data[-1],
        wins=sum(x > TIE for x in data),
        ties=sum(abs(x) <= TIE for x in data),
        losses=sum(x < -TIE for x in data),
        ci95=interval,
        p_two_sided=p,
    )


def holm(raw: dict[str, float | None]) -> dict[str, float | None]:
    """Max of closed step-down multipliers. Keep null tests in the family size."""
    if not raw or not all(
        value is None or (type(value) in (float, int) and 0 <= value <= 1) for value in raw.values()
    ):
        raise ValueError("Invalid p-values")
    numbers = [p for p in raw.values() if p is not None]
    # For tied p, the strongest multiplier belonging to their group applies to all.
    adjustments = {p: p * (len(raw) - sum(q < p for q in numbers)) for p in numbers}
    return {
        key: None
        if target is None
        else min(1.0, max(mult for p, mult in adjustments.items() if p <= target))
        for key, target in raw.items()
    }
