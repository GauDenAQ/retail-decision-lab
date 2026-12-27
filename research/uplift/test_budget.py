"""Brute-force certificates and non-greedy edge cases on synthetic scores."""

from itertools import product
from types import SimpleNamespace

import numpy as np
import pytest

from .allocate import best_value, feasible, optimize, ratio, risk
from .explain import explain, frontier


def exhaustive(values, budget):
    answer = 0
    for p in product((0, 1, 2), repeat=len(values)):
        if sum(4 if a == 1 else 12 if a == 2 else 0 for a in p) <= budget:
            answer = max(answer, sum(values[i, a - 1] for i, a in enumerate(p) if a))
    return answer


def test_budget_envelope_monotone_and_matches_enumeration():
    rng = np.random.default_rng(8807)
    for n in range(7):
        ids = rng.permutation(n)
        raw = rng.normal(1, 4, (n, 2))
        integer = np.rint(raw * 1000).astype(int)
        floor = 0
        for budget in (0, 3, 4, 7, 8, 11, 12, 15, 20, 40, 100):
            chosen, total = optimize(ids, raw, budget)
            assert feasible(chosen, n, budget) <= budget
            assert total == exhaustive(integer, budget)
            assert total >= floor
            floor = total
            assert best_value(raw, budget) == pytest.approx(exhaustive(raw, budget))
            unrounded = sum(raw[i, a - 1] for i, a in enumerate(chosen) if a)
            assert abs(1000 * unrounded - total) <= 0.5 * n + 1e-8


def test_round_half_even_and_ties():
    ids = np.array([5, 4])
    for both, award in ((0.0005, 0), (0.0015, 2), (0.0025, 2)):
        actions, total = optimize(ids, np.full((2, 2), both), 4)
        assert total == award
        assert actions.tolist() == [0, int(award > 0)]
    assert optimize(np.array([0]), np.array([[1.0, 1.0]]), 12)[0].tolist() == [1]
    assert not optimize(ids, -np.ones((2, 2)), 20)[0].any()


def test_expensive_arm_can_dominate_best_ratio_and_risk_priority():
    # Same client. 5/4 exceeds 12/12, but choosing 5 blocks the larger gain.
    x = SimpleNamespace(uid=np.arange(2), count=2, budget=12)
    values = np.array([[5.0, 12.0], [-1.0, -2.0]])
    assert ratio(x, values).tolist() == [1, 0]
    assert risk(x, np.array([[0.30, 0.39, 0.54], [0.01, 0.04, 0.11]])).tolist() == [1, 1]
    actions, optimum = optimize(x.uid, values, 12)
    assert (actions.tolist(), optimum) == ([2, 0], 12000)


def test_no_double_use_of_own_low_cost_alternative():
    # Mutating the DP table for arm 1 before arm 2 would report 13 rather than 10.
    one = np.array([[3.0, 10.0]])
    assert optimize(np.array([50]), one, 16)[1] == 10000
    # Keep another person to make 4 units reachable after the cap min(3*n,B/4).
    assert optimize(np.array([50, 60]), np.array([[3.0, 10.0], [0.0, 0.0]]), 16)[1] == 10000


@pytest.mark.parametrize("budget", [False, -1, 3.7])
def test_invalid_quota(budget):
    with pytest.raises(ValueError):
        optimize(np.arange(2), np.ones((2, 2)), budget)


def test_invalid_scores_identity_and_action():
    with pytest.raises(ValueError):
        optimize(np.array([1, 1]), np.ones((2, 2)), 12)
    with pytest.raises(ValueError):
        optimize(np.arange(2), np.array([[0.0, np.inf], [np.nan, 2.0]]), 12)
    for a in (np.array([1.0, 1.0]), np.array([True, False]), np.array([2, 2]), np.array([0, 3])):
        with pytest.raises(ValueError):
            feasible(a, 2, 12)


def test_forced_choice_explanations():
    examples = explain(8801)["examples"]
    assert len(examples) == 2
    accepted, rejected = examples
    assert accepted["selected"] in (1, 2) and rejected["selected"] == 0
    for client in examples:
        assert client["options"][client["selected"]]["portfolio_loss_if_forced_vnd"] == 0
        assert all(o["portfolio_loss_if_forced_vnd"] >= 0 for o in client["options"])
    assert max(o["own_net_vnd"] for o in rejected["options"]) > 0


def test_exploratory_frontier_has_frozen_models_and_no_budget_overrun():
    rows = frontier(8801)["results"]
    for model in ("T", "R"):
        table = [v for v in rows if v["method"] == model]
        assert [v["budget_k"] for v in table] == [0, 768, 1536, 3072, 6144]
        optimum = [v["forecast_vnd"] for v in table]
        assert sorted(optimum) == optimum
        for q in table:
            assert q["cost_k"] == 4 * q["online"] + 12 * q["assisted"] <= q["budget_k"]
            assert q["score_k"]["null"] == -q["cost_k"]
    with pytest.raises(ValueError):
        frontier(1)
