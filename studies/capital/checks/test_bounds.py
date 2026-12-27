"""Check Jensen analysis by complete enumeration and the frozen summary by replay."""
from itertools import product
import json
from statistics import mean, stdev

import pytest

from studies.capital.checks.approximation import gap_bound, pieces
from studies.capital.experiment import HERE, sources, COARSE, DENSE
from studies.capital.policy import COMMON


def test_all_states_against_analytic_bound():
    # Four independent two-point marginal distributions with equal probabilities.
    support = [[4., 10.], [2., 8.], [5., 7.], [2., 4.]]
    means = list(map(mean, support))
    variances = [(b-a)**2/4 for a, b in support]
    for c in (18., 23., 26., 33.):
        for r in (5., 6., 8., 10.):
            def loss(k):
                return max(sum(k)-c, sum(max(x-r, 0.) for x in k))

            costs = []
            for k in product(*support):
                assert max(pieces(k, c, r))[0] == loss(k)
                costs.append(loss(k))
            error = mean(costs) - loss(means)
            assert 0 <= error <= gap_bound(means, variances, c, r) + 1e-10
            assert gap_bound(means, [0.]*4, c, r) == 0.


def test_equal_moments_do_not_fix_tail():
    for grid in (COMMON, COARSE, DENSE):
        assert sum(w for x, w in grid) == pytest.approx(1.)
        assert sum(w*x for x, w in grid) == pytest.approx(1.04)
        assert sum(w*(x-1.04)**2 for x, w in grid) == pytest.approx(.0096)


def test_saved_development_evidence():
    d = json.loads((HERE / "development.json").read_text(encoding="utf8"))
    actual = sources()
    assert all(actual[path] == digest for path, digest in d["source_hashes"].items())
    assert [p["seed"] for p in d["trace"]] == list(range(3301,3331))
    for sc in ("base", "shift"):
        groups = d["scenarios"][sc]
        for method in ("reference", "baseline", "tier"):
            delta = []
            for pair in d["trace"]:
                for m in ("candidate", method):
                    score, net, fee, total, region, reserve = pair[sc][m]
                    assert score == pytest.approx(net-fee-max(total, region), abs=1e-7)
                    assert fee == pytest.approx(33*reserve, abs=2e-7)
                delta.append(pair[sc]["candidate"][0]-pair[sc][method][0])
            result = groups["paired"][method]
            assert result["mean"] == pytest.approx(mean(delta), abs=1e-7)
            assert result["sd"] == pytest.approx(stdev(delta), abs=1e-7)
            assert result["wtl"] == [sum(x > 0 for x in delta), 0, sum(x < 0 for x in delta)]
