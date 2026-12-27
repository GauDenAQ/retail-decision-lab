"""Pre-specified gates from integer arithmetic and a Student integral, no SciPy."""
from math import (atan, comb, cos, exp, fsum, isfinite, log, log1p, pi, sin, sqrt)
from statistics import fmean, median

from . import N, PRIMARY, TIE, require


def event(k):
    """One-sided binomial p and exact-binomial upper limit by inversion."""
    require(type(k) is int and 0 <= k <= N, "event count")
    coeff = [comb(N, j) for j in range(k + 1)]
    numer = sum(c * 19**(N-j) for j, c in enumerate(coeff))
    denom = 20**N
    passed = 20 * numer <= denom
    require(passed == (k <= 38), "binomial threshold")
    if k == N:
        upper = 1.
    else:
        logc = [log(c) for c in coeff]
        lo, hi = 0., 1.
        for _ in range(54):
            p = (lo + hi) / 2
            left = fsum(exp(v + j * log(p) + (N-j) * log1p(-p))
                        for j, v in enumerate(logc))
            if left > .05:
                lo = p
            else:
                hi = p
        upper = (lo + hi) / 2
    return dict(events=k, p=numer / denom, upper95=upper, threshold_met=passed)


def student_tail(t, df=N-1):
    """P(T > t), odd df only. Substitute T = sqrt(df) tan(theta)."""
    require(type(df) is int and df > 0 and df % 2 == 1 and isfinite(t), "Student input")
    if t < 0:
        return 1 - student_tail(-t, df)
    # Integrate cos(theta)**(df-1) from 0 to theta by parts.
    end = atan(t / sqrt(df))
    norm, inside = pi / 2, end
    s, c = sin(end), cos(end)
    for m in range(2, df, 2):
        norm *= (m-1) / m
        inside = ((m-1)*inside + s * c**(m-1)) / m
    if t < 3:
        return .5 * (1 - inside / norm)
    # Avoid subtracting near-equals in the upper tail. Write x = cos(theta)**2
    # and integrate x**(df/2-1) / sqrt(1-x) via a positive binomial series.
    x = df / (df + t*t)
    a = df / 2
    terms = [1 / a]
    term = 1.
    for j in range(1, 20_001):
        term *= x * (2*j-1) / (2*j)
        terms.append(term / (a+j))
        # Geometric bound on the uncomputed tail.
        if terms[-1] < 1e-16 * (1-x) * terms[0]:
            return x**a * fsum(terms) / (4 * norm)
    raise ValueError("Student series did not converge")


def critical():
    lo, hi = 0., 3.
    for _ in range(52):
        t = (lo+hi) / 2
        if student_tail(t) > .05:
            lo = t
        else:
            hi = t
    return (lo+hi) / 2


def mean_se(values):
    n = len(values)
    require(n > 1 and all(map(isfinite, values)), "paired vector")
    avg = fmean(values)
    return dict(mean=avg, se=sqrt(fsum((x-avg)**2 for x in values) / ((n-1)*n)))


def describe(values):
    n = len(values)
    require(n == N, "panel length")
    stats = mean_se(values)
    # The p10 interpolation for 1,000 values lies 90% of the way from
    # the 100th to the 101st order statistic. Break trim ties by position.
    ordered = sorted(values)
    removed = sorted(range(n), key=lambda i: (-abs(values[i]), i))[:10]
    wins = sum(x > TIE for x in values)
    losses = sum(x < -TIE for x in values)
    return dict(**stats, n=n, sd=stats["se"]*sqrt(n), median=median(values),
                p10=(ordered[99] + 9*ordered[100]) / 10,
                wins=wins, ties=n-wins-losses, losses=losses,
                trimmed_mean=fmean(v for i, v in enumerate(values) if i not in removed),
                removed_positions=[i+1 for i in removed])


def gates(counts, stats):
    require(set(counts) == set(PRIMARY) and stats["n"] == N, "arm or sample size")
    arms = {key: event(counts[key]) for key in PRIMARY}
    opened = all(x["threshold_met"] for x in arms.values())
    money = dict(status="NOT_OPENED", lower95=None, p=None)
    if opened:
        if stats["se"] == 0:
            money["status"] = "ZERO_VARIANCE"
        else:
            low = stats["mean"] - critical()*stats["se"]
            money = dict(status="PASS" if low > 0 else "FAIL", lower95=low,
                         p=student_tail(stats["mean"]/stats["se"]))
    return dict(risk=dict(status="PASS" if opened else "FAIL", arms=arms),
                economic=money, passed=opened and money["status"] == "PASS")
