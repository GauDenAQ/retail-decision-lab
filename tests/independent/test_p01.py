"""P01. Reference enumeration uses no optimizer, financial model or production validator."""
from itertools import product
from math import fsum
import random

import pytest


GOLD = ((100, 95), (90, 10), (65, 40))
CAPACITY = (1, 2)
CYCLE = ((11, 10, -5), (-3, 9, 8), (10, -4, 3))
COSTS = ((2, 3, 1), (3, 2, 3), (3, 2, 1))


def enumerate_tiny(values, caps, costs=None, budget=float("inf")):
    """Enumerate one channel per customer or -1 for no contact. Return *all* optima."""
    assert all(len(row) == len(caps) for row in values)
    assert all(c >= 0 for c in caps) and budget >= 0
    assert (len(caps) + 1) ** len(values) <= 100_000
    best, choices = 0, []
    for choice in product(range(-1, len(caps)), repeat=len(values)):
        if any(choice.count(channel) > cap for channel, cap in enumerate(caps)):
            continue
        picks = [(i, k) for i, k in enumerate(choice) if k >= 0]
        if costs is not None and fsum(costs[i][k] for i, k in picks) > budget:
            continue
        total = fsum(values[i][k] for i, k in picks)
        if total > best:
            best, choices = total, []
        if total == best:
            choices.append(choice)
    return best, choices


def local_greedy(values, caps):
    available = list(caps)
    picks = {}
    for value, i, k in sorted(((-v, i, k) for i, row in enumerate(values)
                                for k, v in enumerate(row) if v > 0)):
        if available[k] > 0 and i not in picks:
            picks[i] = -value
            available[k] -= 1
    return fsum(picks.values())


def test_gold_without_solver():
    assert local_greedy(GOLD, CAPACITY) == 150
    assert enumerate_tiny(GOLD, CAPACITY) == (225, [(1, 0, 1)])
    assert enumerate_tiny(GOLD, (0, 2)) == (135, [(1, -1, 1)])
    assert enumerate_tiny(GOLD, (2, 2)) == (250, [(1, 0, 0)])
    assert enumerate_tiny(GOLD, (3, 2)) == (255, [(0, 0, 0)])
    assert enumerate_tiny(GOLD, (0, 0)) == (0, [(-1, -1, -1)])
    assert enumerate_tiny(((-2, -1), (-1, -2)), (1, 1)) == (0, [(-1, -1)])


def test_unseen_cycle_and_budget():
    # Each greedy pick displaces a customer with no comparable alternative.
    assert local_greedy(CYCLE, (1, 1, 1)) == 23
    assert enumerate_tiny(CYCLE, (1, 1, 1)) == (28, [(1, 2, 0)])
    assert enumerate_tiny(CYCLE, (1, 1, 1), COSTS, 5) == (23, [(0, 1, 2)])
    assert enumerate_tiny(CYCLE, (1, 1, 1), COSTS, 9) == (28, [(1, 2, 0)])


def assert_picks(decision, values, capacities, costs=None, budget=float("inf")):
    picks = [-1] * len(values)
    for row in decision["rows"]:
        i = row["id"]
        k = row["channel"]
        assert 0 <= i < len(values) and 0 <= k < len(capacities) and picks[i] == -1
        picks[i] = k
    assert all(picks.count(k) <= cap for k, cap in enumerate(capacities))
    chosen = [(i, k) for i, k in enumerate(picks) if k >= 0]
    if costs is not None:
        assert fsum(costs[i][k] for i, k in chosen) <= budget
    actual = fsum(values[i][k] for i, k in chosen)
    assert decision["objective"] == pytest.approx(actual)
    return tuple(picks)


def test_p01_submitted_code_vs_enumeration(tmp_path):
    from projects.P01 import model, audit
    from .checks import persisted
    for rounds in range(4):
        for texts in range(4):
            caps = (rounds, texts)
            data = model.from_matrix(GOLD, caps)
            expected, choices = enumerate_tiny(GOLD, caps)
            result = model.solve(data, {})
            assert result["status"] == "OPTIMAL"
            assert assert_picks(result, GOLD, caps) in choices
            assert result["objective"] == expected
            if caps == CAPACITY:
                greedy = model.greedy(data, {})
                assert greedy["objective"] == 150
                assert_picks(greedy, GOLD, caps)
                saved_data = persisted(tmp_path, "gold_input.json", data)
                for name, decision in [("optimal", result), ("greedy", greedy)]:
                    saved = persisted(tmp_path, "gold_" + name + ".json", decision)
                    assert audit.check(saved_data, saved, {}) == []
                forged = dict(result, rows=result["rows"] + [result["rows"][0]])
                forged["objective"] += GOLD[forged["rows"][0]["id"]][forged["rows"][0]["channel"]]
                altered = persisted(tmp_path, "gold_forged.json", forged)
                assert audit.check(saved_data, altered, {})


@pytest.mark.parametrize("seed", [5309, 7357])
def test_random_knapsack_bound_and_monotonicity(seed):
    from projects.P01 import model
    rng = random.Random(seed)
    for _ in range(8):
        n = rng.randint(2, 5)
        k = rng.randint(1, 3)
        values = [[rng.randint(-2, 15) for _ in range(k)] for _ in range(n)]
        costs = [[rng.randint(0, 4) for _ in range(k)] for _ in range(n)]
        caps = [rng.randint(0, n) for _ in range(k)]
        previous = 0
        for budget in (0, 1, 4, 5, 4 * n):
            data = model.from_matrix(values, caps, costs, budget)
            expected, choices = enumerate_tiny(values, caps, costs, budget)
            actual = model.solve(data, {})
            assert actual["status"] == "OPTIMAL"
            assert actual["objective"] == expected >= previous
            assert assert_picks(actual, values, caps, costs, budget) in choices
            previous = expected
        # Force dual relaxation and restricted top-k on small problems with known bounds.
        for cfg in [{"milp_edges": 0}, {"top_k": 1}, {"top_k": 1, "milp_edges": 0}]:
            relaxed = model.solve(data, cfg)
            assert_picks(relaxed, values, caps, costs, budget)
            assert relaxed["objective"] <= expected
            assert relaxed["bound"] >= expected - 1e-7
            if relaxed["status"] == "OPTIMAL":
                assert relaxed["objective"] == expected


def test_reordering_exclusions_and_no_contact():
    from projects.P01 import model
    eligible = [dict(id=i, channel=k, value=v, cost=COSTS[i][k], product=1, day=29)
                for i, row in enumerate(CYCLE) for k, v in enumerate(row)]
    prohibited = [dict(id=1, channel=1, value=100, cost=0, eligible=False),
                  dict(id=1, channel=0, value=-1, cost=0)]
    for i in range(5):
        offers = eligible + prohibited
        random.Random(i).shuffle(offers)
        data = model.from_offers(offers, [1, 1, 1], 9)
        actual = model.solve(data, {})
        assert actual["objective"] == 28
        assert assert_picks(actual, CYCLE, (1, 1, 1), COSTS, 9) == (1, 2, 0)
        assert all(offers[row["offer"]].get("eligible", True) for row in actual["rows"])
    for values in [((-1, -3), (-2, -2)), ((0, 0), (0, 0))]:
        nothing = model.solve(model.from_matrix(values, (2, 2)), {})
        assert nothing["objective"] == 0 and not nothing["rows"]


def test_timing_out_pruning_loss_neither_can_claim_optimality():
    from projects.P01 import model
    data = model.from_matrix(GOLD, CAPACITY)
    for cfg in ({"seconds": 0}, {"top_k": 1}):
        actual = model.solve(data, cfg)
        assert_picks(actual, GOLD, CAPACITY)
        assert actual["objective"] < 225
        assert actual["status"] in {"FEASIBLE", "TIME_LIMIT_FEASIBLE"}
        if actual.get("bound") is not None:
            assert actual["bound"] >= 225


@pytest.mark.parametrize("day", [30, 999])
def test_adapter_rejects_outside_period(day):
    from projects.P01 import model
    offer = dict(id=1, channel=0, value=1, cost=0, day=day)
    with pytest.raises(ValueError):
        offers = model.from_offers([offer], [1], 0)
        model.solve(offers, {})


def test_milp_tolerance_is_not_a_budget_increase():
    from projects.P01 import model
    # Very small overrun, below the default integer feasibility tolerance of HiGHS.
    values, capacities = [[8], [2]], [2]
    costs, budget = [[.5], [.5000009]], 1.
    data = model.from_matrix(values, capacities, costs, budget)
    answer = model.solve(data, {})
    assert_picks(answer, values, capacities, costs, budget)
    if answer["status"] == "OPTIMAL":
        assert answer["objective"] == 8


def test_simulation_cash_booking_eligibility_and_hidden_response(tmp_path):
    """Score the chosen offers from public fields and two independent future scenarios."""
    import numpy as np
    from projects.P01 import model
    from .checks import persisted, plain
    n = 17
    rng = np.random.default_rng(321)
    world = dict(id=np.arange(n), consent=np.arange(n) != 5,
                 recent=np.where(np.arange(n) == 11, 2, 0),
                 digital=rng.uniform(.4, .8, n), activity=rng.uniform(.3, .7, n),
                 income=np.full(n, 18000.), balance=rng.uniform(30000, 45000, n),
                 spend=np.full(n, 6000.), risk=np.full(n, .03))
    data = model.generate(world, {})
    order = rng.permutation(n)
    permuted = model.generate({k: v[order] for k, v in world.items()}, {})
    assert plain(data) == plain(permuted)
    assert {5, 11}.isdisjoint(data["id"])
    answer = model.solve(data, {})
    assert answer["rows"]
    assert all(r["id"] not in {5, 11} for r in answer["rows"])
    saved = persisted(tmp_path, "cashbook.json", answer)
    ledger = []
    for r in saved["rows"]:
        j = r["offer"]
        base = data["base"][j]
        p = data["product"][j]
        fee = data["fees"][r["channel"]]
        gift = data["gift"][p]
        predicted = data["response"][j]
        gross = (predicted - base) * data["margin"][p]
        net = gross * (1. - .03 - data["shift_share"]) - fee - predicted * gift
        assert data["value"][j] == pytest.approx(net)
        ledger.append((net, fee + gift, fee + predicted * gift))
    neutral = {k: np.ones(n) for k in ("demand", "sensitivity", "default")}
    result = model.evaluate(data, saved, neutral, {})
    assert result["kpi"] == pytest.approx(fsum(x[0] for x in ledger))
    assert result["committed_k"] == pytest.approx(fsum(x[1] for x in ledger))
    assert result["expected_cost_k"] == pytest.approx(fsum(x[2] for x in ledger))
    assert result["expected_cost_k"] <= result["committed_k"] <= data["budget"] + 1e-9
    bad = dict(neutral, sensitivity=np.full(n, .3), default=np.full(n, 2.))
    assert model.evaluate(data, saved, bad, {})["kpi"] < result["kpi"]
    assert model.solve(data, {})["rows"] == answer["rows"]
    no_consent = model.generate({**world, "consent": np.zeros(n, bool)}, {})
    assert not model.solve(no_consent, {})["rows"]
