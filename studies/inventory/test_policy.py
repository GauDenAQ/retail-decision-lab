"""Small exact witnesses and structural properties of the proposed policy."""

from itertools import product

import numpy as np
import pytest

from projects.P13 import model
from .audit import ledger
from .forecast import fit, rolling
from .policy import INF, _leftovers, menus, plan, reprice, select
from .spec import instance


def rows(targets, i=0):
    return [dict(id=i, day=t, target=y) for t, y in enumerate(targets) if y]


def brute(profile, paths, initial, end, f, h, p, reset=False):
    """Scalar enumeration reference. No optimizer, histogram or P13 scoring calls."""
    cost = 0
    for path in paths:
        stock = initial
        for want, target in zip(path, profile):
            if target:
                cost += f
                stock = target if reset else max(stock, target)
            if want > stock:
                cost += p * (want - stock)
                stock = 0
            else:
                stock -= want
            cost += h * stock
        cost += p * max(0, end - stock)
    return cost


def test_enumerate_all_seven_calendars():
    d = model.from_forecast([[0, 1]], [0], [3], 1, trip_cost=1, holding=1, penalty=4)
    scenarios = [[0, 1], [0, 3]]
    options = [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3)]
    values = [brute(q, scenarios, 0, 0, 1, 1, 4) / 2 for q in options]
    assert values == [8, 6, 5.5, 5, 5, 3.5, 2]
    assert select(d, np.array([scenarios]), []) == rows((0, 3))


def test_real_carry_reverses_a_reset_solution():
    d = model.from_forecast([[0, 0, 0]], [0], [3], 2, trip_cost=1, holding=1, penalty=5)
    paths = np.array([[[0, 0, 0], [2, 0, 1]]])
    alternatives = [model.solve(d, {})["rows"], model.buffered(d, {})["rows"]]
    chosen = select(d, paths, alternatives)
    assert chosen == rows((2, 1, 0))
    args = (paths[0].tolist(), 0, 0, 1, 1, 5)
    assert brute((2, 1, 0), *args, reset=True) == 9
    assert brute((2, 1, 0), *args) == 11
    all_costs = [(brute(q, *args), q) for q in product(range(4), repeat=3) if 0 in q]
    assert len(all_costs) == 37
    assert min(all_costs) == (10, (2, 0, 1))
    assert select(d, paths, [rows((2, 0, 1))]) == rows((2, 0, 1))


@pytest.mark.parametrize("f,h,p", [(2, 1, 5), (0, 0, 0), (4, 0, 6), (1, 2, 0), (0, 5, 1)])
def test_exact_reset_frontier_and_repricing(f, h, p):
    paths = np.array([[[1, 0, 3], [0, 4, 1], [3, 2, 1]],
                      [[2, 2, 0], [1, 0, 1], [0, 1, 1]]])
    for cap in (1, 2, 3):
        d = model.from_forecast([[0]*3]*2, [cap, 0], [cap]*2, 4, terminal=[0, cap],
                                trip_cost=f, holding=h, penalty=p)
        choices, costs = menus(d, paths)
        exact = reprice(d, paths, choices)
        for i in range(2):
            args = (paths[i].tolist(), d["initial"][i], d["terminal"][i], f, h, p)
            for k in range(4):
                pool = [v for v in product(range(cap+1), repeat=3) if v.count(0) == 3-k]
                assert costs[i, k] == min(brute(v, *args, reset=True) for v in pool)
                chosen = tuple(choices[i, k].tolist())
                assert chosen in pool
                assert brute(chosen, *args, reset=True) == costs[i, k]
                assert brute(chosen, *args) == exact[i, k]


def test_trip_allocation_by_complete_cartesian_product():
    paths = np.array([[[0, 0, 2], [1, 3, 2]], [[0, 1, 3], [3, 2, 1]]])
    d = model.from_forecast([[1]*3]*2, [1, 0], [3, 2], 6, terminal=[1, 2],
                            trip_cost=2, holding=1, penalty=6)
    choices, _ = menus(d, paths)
    previous = INF
    for limit in range(7):
        d["visits"] = limit
        optimal = min(sum(brute(choices[i, k].tolist(), paths[i].tolist(),
                                d["initial"][i], d["terminal"][i], 2, 1, 6)
                          for i, k in enumerate(counts))
                      for counts in product(range(4), repeat=2) if sum(counts) <= limit)
        answer = select(d, paths, [])
        paid = sum(-ledger(d, answer, r)["score"] for r in paths.transpose(1, 0, 2).tolist())
        assert paid == optimal <= previous
        assert len(answer) <= limit
        previous = optimal


def test_unused_trip_and_terminal_deficit():
    d = model.from_forecast([[0, 0]], [4], [5], 1, terminal=[3],
                            trip_cost=7, holding=2, penalty=3)
    book = rows((2, 0))
    result = ledger(d, book, [[1, 1]])
    assert result["empty_trips"] == 1 and result["delivered_bundles"] == 0
    assert result["final_bundles"] == 2 and result["terminal_shortfall_bundles"] == 1
    assert result["score"] == -20
    assert ledger(d, [], [[0, 0]])["fill_rate"] is None
    d["visits"] = 0
    assert select(d, np.array([[[6, 6]]]), []) == []
    d = model.from_forecast([[1]], [0], [0], 1)
    assert select(d, np.array([[[6]]]), []) == []


def test_histogram_clipping_at_max_capacity():
    volumes = np.array([[0, 2, 3, 4, 999], [0, 0, 0, 12, 2]])
    for width in range(2, 9):
        expected = [[sum(max(y - x, 0) for x in r) for y in range(width)] for r in volumes]
        assert _leftovers(volumes, width).tolist() == expected


def test_rolling_is_strictly_forward_with_report_delay():
    past = np.tile(np.arange(42) % 7, (3, 1))
    old = rolling(past)
    for j, origin in enumerate((21, 28, 35)):
        edited = past.copy()
        edited[:, origin - 3:] += 100
        assert np.array_equal(old[:, :7*(j+1)], rolling(edited)[:, :7*(j+1)])


def test_missing_is_not_zero_and_dispersion_is_individual():
    steady = np.full(42, 4)
    volatile = steady.copy()
    volatile[21:35:2] = 0
    volatile[22:35:2] = 8
    learned = fit([steady, volatile])
    pooled = fit([steady, volatile], individual=False)
    assert learned.scale[0] < learned.scale[1]
    assert pooled.scale[0] == pooled.scale[1]
    assert np.array_equal(learned.mean, pooled.mean)
    assert not np.array_equal(learned.paths, pooled.paths)
    missing = fit([steady, [-1]*42, [0]*42])
    assert np.all(missing.mean[1] > 0) and not missing.mean[2].any()
    assert not fit([[-1]*42]).paths.any()
    assert np.all(fit([steady]).paths == 4)


@pytest.mark.parametrize("bad", [[], None, [[0]*41], [[-2]*42], [[0.5]*42], [[False]*42],
                                  [[None]*42], [[10_001]*42], [[0]*42, [0]]])
def test_invalid_training_inputs(bad):
    with pytest.raises(ValueError):
        fit(bad)


def test_permutation_immutability_and_input_boundary():
    data, _ = instance(3502)
    d = {k: (v[:4] if type(v) is list else v) for k, v in data.items()}
    d["visits"] = 12
    flipped = {k: (v[::-1] if type(v) is list else v) for k, v in d.items()}
    result = plan(d)
    assert result == plan(flipped)
    assert d["history"] == data["history"][:4]
    for bad in (dict(d, seed=3502), dict(d, scenario="base"), dict(d, truth={}),
                dict(d, ids=[0]*4), dict(d, cutoff=0), dict(d, history=[]),
                dict(d, visits=-1), dict(d, history=None), dict(d, capacities=[0]*4)):
        with pytest.raises(ValueError):
            plan(bad)
    for key in d:
        with pytest.raises(ValueError):
            plan({k: v for k, v in d.items() if k != key})
    assert plan(dict(d, visits=0)) == {"baseline": [], "reference": [], "candidate": []}
