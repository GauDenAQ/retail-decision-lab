"""Integer arithmetic for design sensitivity. No seed list, simulator or sample is loaded."""

from __future__ import annotations

from decimal import Decimal, localcontext
from functools import lru_cache
from math import comb, prod

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
LOW = 100_000_000
HIGH = 2_100_000_000
N = HIGH - LOW
SIZE = 1_000
LEVEL = 20  # alpha = 1/20
NULL = N // LEVEL
GRID = 10**16


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(x, lo, hi):
    require(type(x) is int and lo <= x <= hi, "integer out of range")


def as_decimal(a, b):
    with localcontext() as ctx:
        ctx.prec = 22
        return str(Decimal(a) / Decimal(b))


@lru_cache(maxsize=32)
def _choose(total, size):
    return comb(total, size)


def hyper_terms(total, size, affected):
    """Terms as integer subset counts, with their feasible indices in ascending order."""
    integer(total, 1, N)
    integer(size, 1, min(SIZE, total))
    integer(affected, 0, total)
    low = max(0, size - total + affected)
    high = min(size, affected)
    t = comb(affected, low)*comb(total-affected, size-low)
    yield low, t
    for j in range(low, high):
        t, remainder = divmod(t*(affected-j)*(size-j), (j+1)*(total-affected-size+j+1))
        require(remainder == 0, "non-integral subset count")
        yield j+1, t


def hyper_cdf(total, size, affected, x):
    """Exact P(X <= x), represented by a numerator and a positive denominator."""
    integer(total, 1, N)
    integer(size, 1, min(SIZE, total))
    integer(affected, 0, total)
    integer(x, 0, size)
    d = _choose(total, size)
    lo = max(0, size - total + affected)
    hi = min(size, affected)
    if x < lo:
        return 0, d
    if x >= hi:
        return d, d
    reverse = x-lo+1 > hi-x
    bound = size-x-1 if reverse else x
    k = total-affected if reverse else affected
    s = 0
    for j, count in hyper_terms(total, size, k):
        if j > bound:
            break
        s += count
    return (d-s if reverse else s), d


def upper_population(total, size, x):
    """Largest admissible integer K. Reject equality at alpha, per protocol."""
    integer(total, 1, N)
    integer(size, 1, min(SIZE, total))
    integer(x, 0, size)
    lo, hi = x, total-size+x+1
    while hi-lo > 1:
        mid = (lo+hi)//2
        a, b = hyper_cdf(total, size, mid, x)
        if LEVEL*a > b:
            lo = mid
        else:
            hi = mid
    return lo


@lru_cache(maxsize=8)
def binomial_weights(size):
    weights = [1]
    for i in range(size):
        weights.append(weights[-1]*(size-i)//(i+1))
    return tuple(weights)


def bin_cdf(size, x, p, base):
    """Exact P(X <= x) at p/base. Horner evaluation of the shorter tail."""
    integer(size, 1, SIZE)
    integer(x, 0, size)
    integer(base, 1, GRID)
    integer(p, 0, base)
    full = base**size
    if x == size:
        return full, full
    reverse = x+1 > size-x
    limit = size-x-1 if reverse else x
    a, b = (base-p, p) if reverse else (p, base-p)
    coefficients = binomial_weights(size)
    row, power = coefficients[limit], 1
    for j in range(limit-1, -1, -1):
        power *= b
        row = row*a + power*coefficients[j]
    tail = row * b**(size-limit)
    return (full-tail if reverse else tail), full


def upper_binomial(size, x):
    """Grid points bracketing the one-sided Clopper-Pearson endpoint."""
    integer(size, 1, SIZE)
    integer(x, 0, size)
    if x == size:
        return GRID, GRID
    lo, hi = 0, GRID
    while hi-lo > 1:
        mid = (lo+hi)//2
        a, b = bin_cdf(size, x, mid, GRID)
        if LEVEL*a > b:
            lo = mid
        else:
            hi = mid
    return lo, hi


@lru_cache(maxsize=4)
def collision(total, size):
    integer(total, 1, N)
    integer(size, 1, min(SIZE, total))
    all_orders = total**size
    unique = prod(range(total-size+1, total+1))
    return all_orders-unique, all_orders


def quick(bin_num, bin_den):
    """Classify the without-replacement left tail using a collision union bound."""
    margin = comb(SIZE, 2)
    if LEVEL*(bin_num*N + bin_den*margin) <= bin_den*N:
        return "below_or_equal"
    if LEVEL*(bin_num*N - bin_den*margin) > bin_den*N:
        return "above"
    return "undetermined"


def count_case(x):
    integer(x, 0, SIZE)
    a, b = bin_cdf(SIZE, x, 1, LEVEL)
    h, d = hyper_cdf(N, SIZE, NULL, x)
    lo, hi = upper_binomial(SIZE, x)
    last = upper_population(N, SIZE, x)
    accept, denominator = hyper_cdf(N, SIZE, last, x)
    require(LEVEL*accept > denominator, "invalid retained endpoint")
    reject = None
    if last < N:
        reject, _ = hyper_cdf(N, SIZE, last+1, x)
        require(LEVEL*reject <= denominator, "endpoint is not maximal")
    return dict(
        hypothetical_count=x,
        protocol_binomial=dict(
            left_at_five_percent=as_decimal(a, b), at_most_alpha=LEVEL*a <= b,
            upper95_bracket=[as_decimal(v, GRID) for v in (lo, hi)]),
        finite_hypergeometric=dict(
            left_at_five_percent=as_decimal(h, d), at_most_alpha=LEVEL*h <= d,
            upper95_K=last, upper95=as_decimal(last, N),
            left_at_K=as_decimal(accept, denominator),
            left_at_K_plus_one=as_decimal(reject, denominator) if reject is not None else None),
        hyper_minus_bin=as_decimal(h*b-a*d, b*d),
        quick_by_union_bound=quick(a, b))


def sweep():
    """One joint pass over all possible counts at the null boundary."""
    b, d = LEVEL**SIZE, _choose(N, SIZE)
    a = h = mismatch = inconclusive = peak = worst_x = 0
    last_b = last_h = -1
    unit = (LEVEL-1)**SIZE
    for x, count in hyper_terms(N, SIZE, NULL):
        a += unit
        h += count
        if LEVEL*a <= b:
            last_b = x
        if LEVEL*h <= d:
            last_h = x
        mismatch += (LEVEL*a <= b) != (LEVEL*h <= d)
        cheap = quick(a, b)
        if cheap == "undetermined":
            inconclusive += 1
        else:
            require((cheap == "below_or_equal") == (LEVEL*h <= d), "bad collision shortcut")
        distance = abs(h*b-a*d)
        if distance > peak:
            peak, worst_x = distance, x
        if x < SIZE:
            unit, rem = divmod(unit*(SIZE-x), (x+1)*(LEVEL-1))
            require(not rem, "non-integral binomial term")
    require((a, h) == (b, d), "missing probability mass")
    col, all_orders = collision(N, SIZE)
    require(peak*all_orders <= col*b*d, "coupling contradicted")
    return dict(counts=SIZE+1, binomial_cutoff=last_b, hypergeometric_cutoff=last_h,
                disagreements=mismatch, inconclusive_quick_checks=inconclusive,
                max_abs_tail_difference=as_decimal(peak, b*d), largest_at_count=worst_x)


def report(counts=(38, 39)):
    col, total = collision(N, SIZE)
    return dict(disclaimer=NOTICE, scope="hypothetical_counts_only", seed_space_size=N,
                sample_size=SIZE, hypothetical_affected_at_null=NULL, alpha="0.05",
                confidence="0.95", collision_probability_if_iid=as_decimal(col, total),
                collision_union_bound=as_decimal(comb(SIZE, 2), N),
                sweep=sweep(), examples=[count_case(x) for x in counts])
