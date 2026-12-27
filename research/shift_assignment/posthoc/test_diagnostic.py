"""Check post-hoc probability calculations against direct schedule replay."""

from fractions import Fraction
from itertools import product

from . import derive
from .. import api, market


def _flip():
    p, _ = market.golden("spill")
    p["jobs"][0].update(due=25, value=100000)
    p["jobs"][1].update(due=50, value=105000)
    return p


def test_reviewer_flip():
    p = _flip()
    old, new = [[1, 0]], [[0, 1]]
    assert derive.expectation(p, new) - derive.expectation(p, old) == 1160
    d, count = derive.contrasts(p, old, new)
    assert count == 3 and d == {-45000: Fraction(1, 5), -2000: Fraction(3, 5),
                                40000: Fraction(1, 5)}
    assert derive._mean(d) == -2200


def test_both_regions_use_their_own_noise_and_same_shock_per_route():
    p = _flip()
    p["jobs"] += [dict(q, id=q["id"] + 2, region=1) for q in p["jobs"]]
    p["staff"].append(dict(region=1, skills=[0]))
    p["prior"].append([3, 2])
    old, new = [[1, 0], [3, 2]], [[0, 1], [2, 3]]
    d, paths = derive.contrasts(p, old, new)
    assert paths == 6
    raw = []
    for x, y in product((-5, 0, 0, 0, 5), repeat=2):
        times = [25+x, 30+x, 25+y, 30+y]
        scored = api.score(p, times, {"x": dict(routes=old), "y": dict(routes=new)})
        raw.append(scored["y"]["score"] - scored["x"]["score"])
    assert d == {x: Fraction(raw.count(x), len(raw)) for x in raw}


def test_active_is_conditioned_separately():
    p, _ = market.golden("locked")
    p["absent"] = []
    p["jobs"][1]["due"] = 40
    old, new = [[1], []], [[], [1]]
    observed = []
    for a, b in product([20, 20, 20, 25], [15, 20, 20, 20, 25]):
        pair = api.score(p, [a, b, 40], {"x": dict(routes=old), "y": dict(routes=new)})
        observed.append(pair["y"]["score"] - pair["x"]["score"])
    assert derive.contrasts(p, old, new)[0] == {
        delta: Fraction(observed.count(delta), len(observed)) for delta in observed
    }
