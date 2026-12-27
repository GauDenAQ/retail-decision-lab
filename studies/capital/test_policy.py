"""Hand-constructed optimization instances, independent enumeration and approximation failures."""
from itertools import combinations
from math import isfinite

import pytest

from .policy import Portfolio


def offer(i, k, v, action="low", r=0):
    return dict(id=i, action=action, region=r, capital=k, net=v, loss=k/10, u=.5, q=.5)


def portfolio(offers, c=10., r=10., el=10., reviews=0):
    return dict(offers=offers, capital_cap=c, region_cap=r, loss_cap=el, reviews=reviews)


def exhaustive(data):
    """Brute force all binary vectors, direct EADs and shortages without any LP calls."""
    rows = data["offers"]
    result = {}
    for n in range(len(rows)+1):
        for js in combinations(range(len(rows)), n):
            chosen = [rows[j] for j in js]
            k = sum(x["capital"] for x in chosen)
            if (len(set(x["id"] for x in chosen)) != n or k > data["capital_cap"]
                    or sum(x["loss"] for x in chosen) > data["loss_cap"]
                    or sum(x["action"] == "review" for x in chosen) > data["reviews"]):
                continue
            if any(sum(x["capital"] for x in chosen if x["region"] == r) > data["region_cap"]
                   for r in range(4)):
                continue
            value = sum(x["net"] for x in chosen) - (data["capital_cap"] - k)/50
            for f, w in zip([84, 94, 104, 114, 124], [6, 24, 40, 24, 6]):
                region = [0.] * 4
                for x in chosen:
                    if x["action"] == "review":
                        continue
                    u, q = x["u"], x["q"]
                    change = x["capital"] / (.12 * (.31 + .69*u*q))
                    for private in [.6, 1., 1., 1., 1.4]:
                        drawn = q * change * min(u*f/100*private, 1.)
                        region[x["region"]] += .12 * (drawn + .31*(change-drawn))/5
                local = sum(max(0., c-data["region_cap"]) for c in region)
                value -= w/100 * max(local, sum(region)-data["capital_cap"])
            result[js] = value
    return result


def test_all_tiny_scores_bound_and_monotone_optimum():
    rows = [offer(0, 4, 8), dict(offer(0, 7, 12, "high"), u=.83),
            offer(1, 3, 5), offer(2, 3, 6, r=1), offer(3, 0, 2, "review"),
            offer(4, 0, 3, "review"), offer(5, 4, 4, r=2)]
    last = -float("inf")
    for r in (0, 2, 3, 4, 5, 6, 7, 8, 9, 10):
        d = portfolio(rows, r=r, el=1., reviews=1)
        values = exhaustive(d)
        p = Portfolio(d)
        plan = p.solve()
        for js, val in values.items():
            assert p.score(js) == pytest.approx(val, abs=1e-10)
        optimal = max(values.values())
        assert optimal >= last - 1e-9
        last = optimal
        assert plan.value == pytest.approx(values[tuple(plan.picks)])
        assert plan.value <= optimal + 1e-7 <= plan.bound + 2e-7
        assert plan.repaired_value + 1e-9 >= plan.floor_value


def test_approximation_counterexample_and_alternative():
    d = portfolio([offer(0, 6, 8), offer(1, 5, 6.5), offer(2, 5, 6.5)])
    values = exhaustive(d)
    assert set(values) == {(), (0,), (1,), (2,), (1, 2)}
    assert max(values, key=values.get) == (1, 2)
    p = Portfolio(d)
    local = p.solve()
    assert local.picks == [0] and local.value == pytest.approx(7.92)
    assert local.value < max(values.values()) < local.bound
    assert p.solve([[1, 2]]).value == pytest.approx(max(values.values()))


def test_buffer_can_hurt_in_calm_conditions():
    d = portfolio([offer(0, 100, 20, "high"), offer(0, 95, 19.9)], 100, 100)
    vals = exhaustive(d)
    assert vals[(1,)] > vals[(0,)]
    p = Portfolio(d)
    sol = p.solve()
    assert sol.value == pytest.approx(max(vals.values()))
    assert sol.picks == [1]
    # No shock: no shortfall, the smaller allocation also pays the holding fee.
    calm = Portfolio(d, ((1., 1.),), ((1., 1.),))
    assert calm.score([0]) == pytest.approx(20.)
    assert calm.score(sol.picks) == pytest.approx(19.8)


def test_zero_empty_negative_ties_and_timeout():
    assert Portfolio(portfolio([])).solve().picks == []
    assert Portfolio(portfolio([offer(2, 10, -1)])).solve().picks == []
    tied = [offer(1, 10, 5), offer(2, 10, 5)]
    assert len(Portfolio(portfolio(tied)).solve().picks) == 1
    assert Portfolio(portfolio(tied, c=0.)).solve().picks == []
    reviews = portfolio([offer(1, 0, 2, "review")], c=0., reviews=1)
    assert Portfolio(reviews).solve().picks == [0]
    p = Portfolio(portfolio(tied))
    plan = p.solve([[1], [0, 1]], seconds=0)
    assert plan.status == "TIME_LIMIT_FEASIBLE" and plan.prices is None
    assert plan.picks == [1] and isfinite(p.score(plan.picks))


def test_exact_boundaries_and_one_unit_over():
    rows = [offer(0, 5, 4), offer(1, 5, 6, r=1)]
    d = portfolio(rows, c=10, r=5, el=1)
    assert isfinite(Portfolio(d).score([0, 1]))
    for key in ("capital_cap", "region_cap", "loss_cap"):
        assert not isfinite(Portfolio(dict(d, **{key: d[key]-1})).score([0, 1]))
    assert not isfinite(Portfolio(d).score([0, 0]))


def test_reject_bad_data():
    x = offer(1, 2, 1)
    with pytest.raises(KeyError):
        Portfolio({})
    for rows in ([x, x], [dict(x, q=2.)], [dict(x, action="other")],
                 [dict(x, loss=float("nan"))], [dict(x, capital=-1.)],
                 [dict(x, region=4)], [dict(x, u=0.)], [dict(x, id=True)]):
        with pytest.raises(ValueError):
            Portfolio(portfolio(rows))
    for d in (portfolio([x], c=-1), portfolio([x], reviews=.1)):
        with pytest.raises(ValueError):
            Portfolio(d)
    del x["q"]
    with pytest.raises(KeyError):
        Portfolio(portfolio([x]))
    with pytest.raises(ValueError):
        Portfolio(portfolio([]), common=((1., .8),))

