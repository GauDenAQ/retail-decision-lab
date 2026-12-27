"""Small independent golden cases, boundary tests and registered-development checks."""

from itertools import product
from types import SimpleNamespace

import numpy as np
import pytest

from projects.P13 import model

from . import opening, oracle, policy, report, study
from .runner import RULES


def replay(stock, plan, steps):
    short = held = 0
    for target, d in zip(plan, steps):
        available = max(int(stock), int(target))
        short += max(0, int(d)-available)
        stock = max(0, available-int(d))
        held += stock
    return short, held


@pytest.mark.parametrize("initial", [(0, 0), (1, 2), (2, 3)])
@pytest.mark.parametrize("requests", [((3, 0, 1), (2, 4, 1)), ((0, 0, 0), (0, 0, 0)),
                                      ((1, 0, 2), (0, 2, 0)), ((1, 2, 3), (1, 2, 2))])
def test_clairvoyant_all_integer_appointments(initial, requests):
    capacities = [2, 3]
    outcomes = []
    for s, c, d in zip(initial, capacities, requests):
        outcomes.append([(sum(v > 0 for v in plan), replay(s, plan, d)[0])
                         for plan in product(range(c+1), repeat=3)])
    exhaustive = [min(x+y for (i,x), (j,y) in product(*outcomes) if i+j <= quota) for quota in range(7)]
    assert oracle.profile(initial, capacities, requests).tolist() == exhaustive


def test_failure_regardless_of_quota_and_locked_prefix():
    p = dict(initial=[0], capacities=[3], visits=3)
    impossible = oracle.evaluate(p, np.array([[5, 0, 0]]), np.zeros((1, 0), dtype=int))
    assert not impossible["attainable"] and impossible["physical_lost"] == 2
    assert impossible["least_total_visits"] is None
    early = np.array([[1, 0, 2]])
    free = oracle.evaluate(p, early, np.zeros((1, 0), dtype=int))
    fixed = oracle.evaluate(p, early, np.array([[0]]))
    assert free["attainable"] and free["least_total_visits"] == 1
    assert fixed["least_total_visits"] is None


def test_minimum_count_can_exceed_quota():
    p = dict(initial=[0], capacities=[3], visits=1)
    limit = oracle.evaluate(p, np.array([[1, 1, 2]]), np.zeros((1, 0), dtype=int))
    assert not limit["attainable"] and limit["least_total_visits"] == 2
    assert limit["physical_lost"] == 0 and limit["gap"] == 1


def test_demand_crossover_requires_inventory_debt():
    # If quiet demand happens to exceed surge on day 7 the naive positive gap
    # on day 8 can be covered by leftovers in the surge case.
    q = np.zeros((1, 14), dtype=int)
    r = q.copy()
    q[0, 7], r[0, 8] = 2, 2
    bound = oracle.common_prefix(q, r, [3])
    assert bound["inventory_plus_lost"] == 0
    target = np.zeros_like(q)
    target[0, 7] = 2
    assert oracle.segment({"initial": [0]}, target, q)[0] == 0
    assert oracle.segment({"initial": [0]}, target, r)[1] == 0
    q[0, 2] = 1
    with pytest.raises(ValueError):
        oracle.common_prefix(q, r, [3])


def test_all_small_cross_world_paths():
    # Exhaust the withdrawal and target values in {0,1} over the shared three-day block.
    paths = list(product(range(2), repeat=3))
    for left, right in product(paths, repeat=2):
        q = np.array([[0]*7 + list(left) + [0]*4])
        r = np.array([[0]*7 + list(right) + [0]*4])
        b = oracle.common_prefix(q, r, [1])
        for plan in paths:
            idle = replay(0, plan, left)[1]
            lost = replay(0, plan, right)[0]
            assert idle+lost >= b["inventory_plus_lost"]
            if lost == 0:
                assert idle >= b["min_idle_if_met"]


@pytest.mark.parametrize("premium", [30, 72, 180])
def test_finite_menu_exact_on_two_machines(premium):
    # Deliberately include a target below carried stock and a tie.
    past = np.array([[[0, 2, 3, 0], [1, 1, 2, 0]], [[2, 1, 1, 0], [2, 3, 1, 2]]])
    past = np.tile(past, (1, 64, 1))
    forecast = SimpleNamespace(paths=past, mean=past.mean(axis=1))
    p = model.from_forecast([[1]*4]*2, [3, 1], [3, 4], 2)
    ref = [dict(id=0, day=0, target=1), dict(id=1, day=3, target=4)]
    old = model._book(p, ref)
    menu = list(opening.calendars(past, [3, 4], old))
    assert len(menu) == 137
    quiet = opening.reduced_paths(forecast)
    def price(i, plan):
        cost = sum(v>0 for v in plan)*25*256
        for scenarios, unit in ((past, premium), (quiet, 12)):
            for demand in scenarios[i]:
                lost, held = replay(p["initial"][i], plan, demand)
                cost += lost*unit + held
        return int(cost)
    values = [{tuple(q[i]): price(i, q[i]) for q in menu} for i in range(2)]
    optimum = min(values[0][x]+values[1][y] for x, y in product(*values)
                  if sum(v>0 for v in x+y) <= len(ref))
    selected, estimate, old_price = opening.plan(p, forecast, ref, premium)
    booked = model._book(p, selected)
    assert estimate == optimum == sum(price(i, booked[i]) for i in range(2))
    assert old_price == sum(price(i, old[i]) for i in range(2)) and optimum <= old_price


def test_restock_can_never_remove_bundles():
    costs = opening.losses([4], np.array([[1,0,0,0]]), np.zeros((1,1,4), dtype=int), 30)
    assert costs[0] == 16


def test_no_external_cohort_or_unknown_policy():
    seeds, _, _ = study.dataset()
    assert len(set(seeds)) == 32 and len(RULES) == len({r.name for r in RULES}) == 21
    with pytest.raises(ValueError):
        study.prepare(None)
    with pytest.raises(ValueError):
        policy.Rule("season", 72, 150)


def test_hidden_demand_after_stockout_and_future_do_not_change_old_decisions():
    seed = study.dataset()[0][0]
    data, _, forecast, reference = study.prepare(seed)
    rule = policy.Rule("menu", 72, 150)
    opening_plan = policy.open_plan(data, forecast, reference, rule)
    targets = study.targets(data, opening_plan)
    stock = np.array(data["initial"])
    a = np.zeros((180, 14), dtype=int)
    b = np.zeros_like(a)
    a[:, 0] = np.maximum(stock, targets[:, 0])
    b[:, 0] = a[:, 0]+15
    b[:, 7:] = 30
    rows0, marks0 = study.simulate(data, forecast, opening_plan, rule, a)
    rows1, marks1 = study.simulate(data, forecast, opening_plan, rule, b)
    assert marks0[:3] == marks1[:3]
    assert np.array_equal(study.targets(data,rows0)[:, :10], study.targets(data,rows1)[:, :10])


def test_cache_respects_different_search_prices():
    seed = study.dataset()[0][0]
    rules = [policy.Rule("block", p, 150) for p in (30,72)]
    _, _, _, result = study.paired(seed, rules)
    data, _, forecast, ref = study.prepare(seed)
    for rule in rules:
        standalone = policy.open_plan(data, forecast, ref, rule)
        assert result[rule.name]["base"]["trace"][0]["proposal"] == study.spec.digest(standalone)


def test_economic_break_even_both_directions():
    left = dict(direct_k=150, operating_k=162, full_k=174, shortage_bundles=1, met=True,
                fill_rate=.99, below90=1, lost4=0)
    right = dict(direct_k=110, operating_k=170, full_k=170, shortage_bundles=5, met=False,
                 fill_rate=.95, below90=2, lost4=3)
    point = report.pair([left], [right])
    assert point["threshold_k_per_bundle"] == 10 and point["relation"] == "above"
    assert point["cost_delta_k"] == -8 and point["full_delta_k"] == 4
    assert report.pair([right], [left])["relation"] == "below"
    assert report.pair([left], [left])["threshold_k_per_bundle"] is None
