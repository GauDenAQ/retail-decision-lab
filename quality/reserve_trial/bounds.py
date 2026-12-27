"""Finite sample checks and outward arithmetic for regenerated binary64 coefficients."""

from __future__ import annotations

from fractions import Fraction
from math import ceil, comb, floor, factorial, fsum

from . import NOTICE, gates
from .book import C, EL, R, REVIEWS, STEPS, capital_pair
from .gates import require

GRID = 1 << 48
TICK = 10_000_000


def integrated_mass(n, j):
    """Integral over t in [0,1] of the j-th binomial mass, by integer arithmetic."""
    require(type(n) is int and type(j) is int and 0 <= j <= n, "mass index")
    top = comb(n, j) * factorial(j) * factorial(n-j)
    return Fraction(top, factorial(n+1))


def marginal_bound(m, k):
    require(type(k) is int and type(m) is int and m > 0 and -1 <= k <= m, "threshold")
    return sum((integrated_mass(m, j) for j in range(k+1)), Fraction())


def risk_report():
    base = gates.analytical()
    rows = []
    for pct in (2, 3, 4, 5):
        k = gates.cutoff(1024, Fraction(pct, 100), Fraction(1, 40))
        bound = marginal_bound(1024, k)
        require(bound == Fraction(k+1, 1025), "binomial integration")
        rows.append(dict(level_pct=pct, limit=k, crossing_probability=float(gates.cdf(1024, k, pct/100)),
                         upper_fraction=str(bound), upper=float(bound)))
    exact_power = gates.cdf(1000, 38, marginal_bound(1024, 37))
    return dict(disclaimer=NOTICE, meaning="analytic under i.i.d. simulation only",
                initial=base, expected_probability=rows, per_policy_power_lower=float(exact_power),
                risk_gate_power_lower=float(max(0, 2*exact_power-1)))


def up(x):
    return ceil(float(x)*GRID)


def down(x):
    return floor(float(x)*GRID)


def upper_ticks(b, key, prices):
    """Integer upper bound in ticks of 1e-7 thousand VND for the reconstructed LP.

    Take nonnegative dyadic prices. Enlarge every resource RHS by precisely 1e-7.
    Floors on resource usage and ceilings on the objective coefficients are outward.
    """
    require(len(prices) == 15 and all(gates.finite(p) and p >= 0 for p in prices), "prices")
    p = [down(v) for v in prices]
    cold, hot = capital_pair(b, key)
    all_totals = sum(p[:4])
    rhs = (int(C)*(all_totals+p[8]) + int(R)*(sum(p[4:8])+sum(p[9:13]))
           + int(EL)*p[13] + REVIEWS*p[14])
    rents = {}
    for j, i in enumerate(b.ident.tolist()):
        zone = int(b.zone[j])
        used = ((all_totals-p[zone])*down(cold[j])
                + (p[zone]+p[4+zone])*down(hot[j])
                + (p[8]+p[9+zone])*down(b.capital[j])
                + p[13]*down(b.loss[j]) + (p[14]*GRID if b.delta[j] == 0 else 0))
        margin = GRID*(50*up(b.net[j])+up(b.capital[j])) - 50*used
        rents[i] = max(0, rents.get(i, 0), margin)
    denominator = 50*GRID*GRID
    scaled = TICK*(sum(rents.values()) + 50*GRID*rhs - int(C)*GRID*GRID)
    scaled += 50*GRID*sum(p)  # price of the 1/TICK tolerance on every resource
    return -((-scaled)//denominator)


def check_ticks(b, plans):
    maximum, corrections, increases = 0., [], []
    from .book import validate_grid
    validate_grid(b, plans)
    for key, plan in zip(STEPS, plans, strict=True):
        bound = upper_ticks(b, key, plan["prices"])
        selected = plan["picks"]
        top = sum(50*up(b.net[j])+up(b.capital[j]) for j in selected) - int(C)*GRID
        require(bound * (50*GRID) >= top*TICK, "outward bound below reconstituted plan")
        diff = bound / TICK - plan["upper_k"]
        corrections.append(diff)
        increases.append(bound/TICK - plan["plan_value_k"])
        maximum = max(maximum, fsum(plan["prices"])/TICK)
    return dict(checked=len(plans), max_tolerance_cost_k=round(maximum, 12),
                max_difference_k=round(max(corrections), 12),
                min_difference_k=round(min(corrections), 12),
                largest_gap_k=round(max(increases), 7))
