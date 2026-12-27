"""Boundary, finite-population and mathematical counterexample tests, no future draw."""

from fractions import Fraction
from itertools import permutations, product
from math import comb, exp
from statistics import NormalDist

import numpy as np
import pytest
from scipy.integrate import quad

from . import bounds, gates
from .book import book, capital_pair, certificate, STEPS, utilization
from .noise import choose, tail, worst


@pytest.mark.parametrize("n,k,delta", [(100, 1, .05), (1024, 37, .025), (1000, 38, .05)])
def test_integer_boundary(n, k, delta):
    # One independent direct binomial computation, without the recurrence.
    direct = Fraction(sum(comb(n, i)*19**(n-i) for i in range(k+1)), 20**n)
    assert gates.cutoff(n, .05, delta) == k
    assert gates.cdf(n, k) == direct <= Fraction(str(delta)) < gates.cdf(n, k+1)
    if delta == .05:
        assert gates.upper95(n, k) < .05 < gates.upper95(n, k+1)


def test_integrated_tail_marginal_bound():
    exact = bounds.marginal_bound(1024, 37)
    assert exact == Fraction(38, 1025)
    assert bounds.marginal_bound(7, -1) == 0
    assert bounds.marginal_bound(7, 7) == 1
    assert gates.cdf(1024, 37) * 2 < Fraction(1, 20)


def test_nonmonotone_first_rejection_with_shared_samples():
    # Each symbol has probability 1/4. Candidate failure sets need not be nested.
    failure = [{0, 1, 2}, {0}, {2, 3}]
    rewards = [100, 30, 300]
    m, k = 3, 1
    for indices in permutations(range(3)):
        risks = []
        for outcomes in product(range(4), repeat=m):
            selected = (0, 0)
            for j in indices:
                if sum(outcome in failure[j] for outcome in outcomes) > k:
                    break
                selected = max(selected, (rewards[j], len(failure[j])))
            risks.append(Fraction(selected[1], 4))
        for threshold in (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)):
            actual = Fraction(sum(p >= threshold for p in risks), len(risks))
            assert actual <= gates.cdf(m, k, threshold)
        assert sum(risks)/len(risks) <= bounds.marginal_bound(m, k)


def test_skipping_a_failure_invalidates_bound():
    # Four independent half-risk candidates, two Bernoulli observations per candidate.
    # If the selector can resume after failure, it picks an unsafe candidate
    # whenever at least one of the four has two observed zeros.
    jump_risk = Fraction(1, 2)*(1 - Fraction(3, 4)**4)
    assert jump_risk > bounds.marginal_bound(2, 0) == Fraction(1, 3)
    assert Fraction(1, 2)*Fraction(1, 4) < Fraction(1, 3)


def test_family_cutoffs_ties_and_first_stop():
    plans = [dict(key=key, plan_value_k=10., picks=[j]) for j, key in enumerate(STEPS)]
    counts = [0, 37, 38] + [0]*19 + [38] + [0]*20
    plans[3]["plan_value_k"] = 100.
    trace, selected = choose(plans, counts)
    assert trace["scalar"]["counts"] == [37, 38]
    assert trace["conditional"]["counts"] == [38]
    assert selected == {"scalar": [1], "conditional": [0]}
    assert [gates.cutoff(1024, level/100) for level in (2, 3, 4, 5)] == [11, 19, 28, 37]
    with pytest.raises(ValueError):
        choose(plans, [False, *counts[1:]])


def test_exact_intersection_and_gate_order():
    def data(a, b, varied=True):
        return [(int(i < a), int(i < b), (1., 1., float(i % 2 if varied else 1)))
                for i in range(1000)]
    assert gates.two_gates(data(38, 38))["passes"] is True
    assert gates.two_gates(data(0, 38, False))["gate2"] is False
    for a, b in ((39, 0), (0, 39), (39, 39)):
        r = gates.two_gates(data(a, b))
        assert not r["passes"] and r["gate2"] is None
        assert r["effect"]["p"] is None and r["effect"]["lower95"] is None
    assert gates.critical(999) == pytest.approx(1.6463803454, abs=1e-9)


def test_rare_tail_can_make_the_t_test_anticonservative():
    # P(U=0.9)=P(U=1.1)=0.4995, P(U=-999)=0.001. Exactly zero mean.
    assert 999*(9+11) - 2*999*10 == 0
    assert .999**1000 - 2*.4995**1000 > .36
    # If the rare observation is absent and the variance is positive,
    # the smallest mean and largest possible standard deviation suffice.
    assert .9 - gates.critical(999)*.1/(999**.5) > 0


def test_pathwise_envelope_and_wrong_recentering():
    for z in (-4., -.1, 0., .1, 4.):
        for sigma in np.linspace(.095, .15, 19):
            assert exp(sigma*z) <= exp(max(.095*z, .15*z))
    z = .12
    drift = lambda sigma: sigma*z-sigma**2/2
    assert drift(.12) > max(drift(.095), drift(.15))


def test_joint_region_loss_and_tail_mass():
    low = np.array([[[5., 6., 4., 2.]]])
    high = np.array([[[5., 9., 4., 2.]]])
    e, total, isolated = worst((low, high), cap=30., region_cap=6., position=np.array([0]))
    assert e.item() == 3 and total.item() == 20 and isolated.item() == 0
    e, _, _ = worst((low, high), cap=18., region_cap=6.)
    assert e.item() == 3  # max(2,3), not sum and not a regional average
    assert tail([10., 1.] + [0.]*28) == pytest.approx(7.)


def test_clipped_mean_independent_integral():
    phi = NormalDist().pdf
    for a, shift in ((0., .1), (.31, .30), (.84, .19), (1.45, .20), (4., .1)):
        def integrand(z):
            draw = exp(shift-.27**2/2+.27*z)
            return phi(z)*min(1., a*min(2., max(.3, draw)))
        expected, _ = quad(integrand, -10, 10, epsabs=1e-11, epsrel=1e-11)
        assert float(utilization(a, shift)) == pytest.approx(expected, abs=1e-9)


def test_development_only_and_invalid_dual():
    with pytest.raises(ValueError):
        book(4200)
    b = book(4201)
    key = "d=0.27"
    upper = capital_pair(b, key)[1]
    assert np.all(upper >= b.capital - 1e-8)
    bad = dict(key=key, status="FEASIBLE", picks=[], plan_value_k=-3300.,
               upper_k=3300., prices=[False] + [0.]*14)
    with pytest.raises(ValueError, match="price"):
        certificate(b, bad, key)
    bad["prices"][0] = -1.
    with pytest.raises(ValueError, match="price"):
        certificate(b, bad, key)
