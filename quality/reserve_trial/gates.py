"""Independent exact binomial arithmetic and paired, approximate efficacy check."""

from fractions import Fraction
from functools import lru_cache
from math import fsum, isfinite, sqrt
from statistics import median

from scipy.special import betainc


def require(ok, field):
    if not ok:
        raise ValueError(field)


def _ratio(x):
    require(type(x) in (float, int, Fraction) and 0 < x < 1, "probability")
    return x if type(x) is Fraction else Fraction(str(x))


def _law(n, null):
    require(type(n) is int and 0 < n <= 100_000, "sample size")
    p = _ratio(null)
    a, b = p.numerator, p.denominator - p.numerator
    denominator = (a+b)**n
    term = b**n
    partial = term
    yield partial, denominator
    for j in range(1, n+1):
        term, rest = divmod(term * (n + 1 - j) * a, j*b)
        require(rest == 0, "integral binomial mass")
        partial += term
        yield partial, denominator


def cdf(n, k, null=.05):
    require(type(k) is int and type(n) is int and 0 < n and -1 <= k <= n, "binomial count")
    if k < 0:
        return Fraction(0)
    for j, (numerator, denominator) in enumerate(_law(n, null)):
        if j == k:
            return Fraction(numerator, denominator)
    raise ValueError("unreachable count")


@lru_cache(maxsize=64, typed=True)
def cutoff(n, null=.05, level=.025):
    t = _ratio(level)
    for j, (numerator, denominator) in enumerate(_law(n, null)):
        if numerator * t.denominator > denominator * t.numerator:
            return j - 1
    raise ValueError("invalid alpha")


def upper95(n, k):
    """One-sided Clopper-Pearson inversion via incomplete beta tails."""
    require(type(k) is int and type(n) is int and 0 <= k <= n and n > 0, "proportion count")
    if k == n:
        return 1.
    left, right = 0., 1.
    for _ in range(80):
        p = (left + right) / 2
        # P_p(X <= k) decreases from 1 to 0 for k < n.
        if betainc(n-k, k+1, 1-p) <= .05:
            right = p
        else:
            left = p
    return right


def joint(n, scalar, conditional):
    """A single intersection-union claim. Dependence within each pair is allowed."""
    k = cutoff(n, .05, .05)
    rows = {}
    for label, events in (("scalar", scalar), ("conditional", conditional)):
        require(type(events) is int and 0 <= events <= n, "invalid primary count")
        rows[label] = dict(events=events, rate=events/n, upper95=upper95(n, events),
                           p=float(cdf(n, events)))
    p = max(x["p"] for x in rows.values())
    # Decide by integers even if float(p) rounds to the significance level.
    return dict(n=n, threshold=k, methods=rows, p=p, passes=max(scalar, conditional) <= k)


def critical(df, confidence=.95):
    require(type(df) is int and df > 0 and .5 < confidence < 1, "student parameter")

    def survival(x):
        return .5 * betainc(df/2, .5, df/(df+x*x))
    high = 1.
    while survival(high) > 1-confidence:
        high *= 2
    low = 0.
    for _ in range(85):
        z = (low + high)/2
        if survival(z) <= 1-confidence:
            high = z
        else:
            low = z
    return high


def finite(x):
    return type(x) in (float, int) and isfinite(x)


def paired(values, *, inference=True):
    """One finite useful contrast per jointly sampled portfolio."""
    x = tuple(values)
    n = len(x)
    require(n >= 2 and all(map(finite, x)), "paired scores")
    mean = fsum(x)/n
    sd = sqrt(fsum((v-mean)**2 for v in x) / (n-1)) if min(x) < max(x) else 0.
    se = sd / sqrt(n)
    lower = mean - critical(n-1)*se if se and inference else None
    p = None
    if se and inference:
        t = mean / se
        half = .5*betainc((n-1)/2, .5, (n-1)/(n-1+t*t))
        p = float(half if t >= 0 else 1-half)
    ordered = sorted(x)
    j, rem = divmod(n-1, 10)
    p10 = (ordered[j]*(10-rem) + ordered[j+1]*rem)/10
    return dict(n=n, mean=mean, sd=sd, se=se, lower95=lower, p=p,
                median=median(x), p10=p10, ties=sum(abs(z) <= 1e-8 for z in x))


def two_gates(observations):
    """Consume (scalar event, conditional event, three *paired* differences) rows."""
    n = len(observations)
    a = b = 0
    values = []
    for left, right, diffs in observations:
        require(type(left) is int and type(right) is int and
                left in (0, 1) and right in (0, 1), "Bernoulli indicators")
        require(len(diffs) == 3 and all(map(finite, diffs)), "three paired differences")
        a += left
        b += right
        values.append(fsum(diffs)/3)
    gate1 = joint(n, a, b)
    effect = paired(values, inference=gate1["passes"])
    gate2 = None
    if gate1["passes"]:
        gate2 = effect["lower95"] is not None and effect["lower95"] > 0
    else:
        effect.update(lower95=None, p=None)
    return dict(risk=gate1, effect=effect, gate2=gate2, passes=gate2 is True)


def analytical():
    rows = []
    for n, level in [(1024, .025), (100, .05), (1000, .05)]:
        k = cutoff(n, .05, level)
        power = {str(p): float(cdf(n, k, p)) for p in (.03, .04)}
        rows.append(dict(n=n, level=level, limit=k, at_limit=float(cdf(n, k)),
                         next=float(cdf(n, k+1)), power=power,
                         joint_power_lower_if_both_003=max(0., 2*power["0.03"]-1)))
    return dict(binomial=rows, conditional_family_upper=2*rows[0]["at_limit"],
                one_policy_marginal_bound=.05+.95*rows[0]["at_limit"],
                false_rejection_example_lower=.999**1000 - 2*.4995**1000,
                critical_n1000=critical(999))
