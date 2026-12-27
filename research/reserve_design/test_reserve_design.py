"""Independent checks of events, the finite test, the planning approximation and saved rows."""
import json
from itertools import product
from math import comb, exp, fsum, log, pi, sqrt

import numpy as np
import pytest
from scipy.integrate import quad

from .design import CAL, EVAL, IDS, Plan, choose, cutoff, expected_use, loss_matrix, prefix
from .followup import EXTRA
from .study import CASES, DEV, FILE, NOTICE, probe, shocks, tail


def test_binomial_gate_exact_integer():
    # Under p=1/20 compare the CDF to 1/40 by integer multiplication.
    c = cutoff(CAL)
    mass = sum(comb(CAL, i)*19**(CAL-i) for i in range(c+1))
    assert 40*mass <= 20**CAL < 40*(mass + comb(CAL, c+1)*19**(CAL-c-1))
    assert cutoff(1) == -1
    assert prefix([c, c+1, 0]) == 1
    for bad in [-1, True, 0., CAL+1]:
        with pytest.raises(ValueError):
            prefix([bad])


def test_fixed_sequence_exhaustive():
    # Two disjoint events with p=.5. With n=2 and delta=.25 only count 0 passes.
    # Try a known safe plan, then two unsafe ones in fixed order.
    fixed, cherry = 0, 0
    for paths in product((0, 1), repeat=2):
        counts = [0, paths.count(0), paths.count(1)]
        fixed += prefix(counts, 2, .5, .25) > 1
        cherry += min(counts[1:]) == 0
    assert (fixed, cherry) == (1, 2)


def test_clipping_by_quadrature():
    for d, a in product((-.1, .1, .3), (0., .19, .5, .78, 1.2, 4.)):
        mu = d-.27**2/2
        def integrand(z):
            demand = min(2., max(.3, exp(mu+.27*z)))
            return min(1., a*demand)*exp(-z*z/2)/sqrt(2*pi)
        knots = [(log(v)-mu)/.27 for v in [.3, 2.] + ([1/a] if a else [])]
        gold = quad(integrand, -12, 12, points=knots, epsabs=1e-12)[0]
        assert abs(expected_use(a, d)-gold) < 1e-11


def test_region_only_and_repeated_draws():
    offers = [dict(id=i, region=i, action="low", limit=1000., u=.5, q=.6) for i in range(4)]
    data = dict(profiles=[dict(old=0.) for _ in offers], offers=offers,
                capital_cap=240., region_cap=70.)
    demand = np.array(list(product((.3, 1., 2.), repeat=4)))
    assert not loss_matrix(data, (), demand).any()
    local = loss_matrix(data, (0,), demand)
    assert local[40, 0] > 0 and not local[40, 1:].any()
    actual = loss_matrix(data, tuple(range(4)), demand)
    for i, row in enumerate(demand):
        for h in range(4):
            y = []
            for r, val in enumerate(row):
                drawn = 600*min(1., .5*val*(1.45 if h == r else 1.2))
                y.append(.12*(drawn + .31*(1000-drawn)))
            gold = max(sum(y)-240, sum(max(0., k-70.) for k in y))
            assert abs(actual[i, h]-gold) < 1e-10


def test_tail_mass_and_scope():
    assert tail([10, 0, 0, 0, 0], .3) == pytest.approx(10/1.5)
    assert tail([0]*19+[10]+[0]*20) == 5
    for seed in [min(DEV)-1, max(DEV)+1, True, 4201.]:
        with pytest.raises(ValueError):
            probe(seed)
        with pytest.raises(ValueError):
            shocks(seed, 1)


def test_selection_stops_on_failure_even_if_later_plan_appears_safe():
    data = dict(profiles=[dict(old=0.)], capital_cap=240., region_cap=70.,
                offers=[dict(id=0, region=0, action="low", limit=1000., u=.5, q=.6)])
    fallback = Plan("fallback", (), 0., 0.)
    unsafe = Plan("first", (0,), 100., 0.)
    later = Plan("later", (), 1., 0.)
    draws = np.full((CAL, 1), .3)
    draws[:38] = 1.
    paths = {k: [unsafe, later] for k in IDS}
    _, traces = choose(data, fallback, paths, draws)
    for trace in traces.values():
        assert trace["selected"] == "fallback" and trace["counts"] == [38]
    draws[37] = .3
    _, traces = choose(data, fallback, paths, draws)
    for trace in traces.values():
        assert trace["selected"] == "first" and trace["counts"] == [37, 0]


def test_envelope_coupling():
    # Draw a tiny sample via a scalar reconstruction of the two signs.
    for z, effect in product([-2., -.5, 0., .2, 1.], [-.8, .1, .4]):
        def multiplier(sd):
            return min(2., max(.3, exp(sd*z + effect)))
        upper = multiplier(.095 if z < 0 else .15)
        assert all(multiplier(i/1000) <= upper for i in range(95, 151))
    report = json.loads(EXTRA.read_text(encoding="utf8"))
    assert report["disclaimer"] == NOTICE and [r["seed"] for r in report["rows"]] == list(DEV)
    for key in IDS:
        counts = []
        for row in report["rows"]:
            arm = row["methods"][key]["risk"]
            assert max(arm["wider"], arm["union"]) <= arm["envelope"] <= EVAL
            counts.append(arm["envelope"])
        assert report["summary"]["methods"][key]["risk"]["envelope"] == pytest.approx(
            sum(counts)/(len(counts)*EVAL))


def test_stored_aggregates():
    data = json.loads(FILE.read_text(encoding="utf8"))
    assert data["disclaimer"] == NOTICE
    rows = data["rows"]
    assert [r["seed"] for r in rows] == list(DEV)
    assert data["cutoff"] == cutoff(CAL)
    for row in rows:
        for key in IDS:
            trace = row["paths"][key]
            n = trace["passed"]
            assert 0 <= n <= 21 and len(trace["counts"]) == min(21, n+1)
            assert all(0 <= x <= data["cutoff"] for x in trace["counts"][:n])
            if n < 21:
                assert data["cutoff"] < trace["counts"][-1] <= CAL
            assert trace["selected"] == "saturation" or trace["selected"] in [
                f"b={(36-i)/200:.3f}" if key == "scalar" else f"d={(30-i)/100:.2f}"
                for i in range(n)]
    for key, report in data["summary"]["methods"].items():
        arms = [r["methods"][key] for r in rows]
        assert all(0 <= a["risk"]["one"] <= a["risk"]["union"] <= EVAL for a in arms)
        k = sum(a["risk"]["union"] for a in arms)
        assert report["risk"]["union"] == pytest.approx(k/(30*EVAL))
        values = []
        for arm in arms:
            assert set(arm["worlds"]) == set(CASES)
            for scene in arm["worlds"].values():
                assert abs(scene["fee_k"]-33*scene["reserve_pct"]) < 1e-7
                values.append(scene["net_k"] - scene["fee_k"] - scene["shortfall_k"])
                assert abs(values[-1]-scene["score"]) < 1e-7
        assert abs(fsum(values)/90-report["score"]) < 1e-7
