"""Independent calendar enumeration, model invariants and adversarial saved records."""

import copy
import itertools
import json

import numpy as np
import pytest

from retail_lab.engine import config
from retail_lab.world import make_world

from . import audit, model


def _enumerate(data):
    """Enumerate all targets, including booked visits arriving at a full machine."""
    n = len(data["ids"])
    h = len(data["forecast"][0])
    choices = [range(cap + 1) for cap in data["capacities"] for _ in range(h)]
    best = None
    for schedule in itertools.product(*choices):
        trips = sum(value != 0 for value in schedule)
        if trips > data["visits"]:
            continue
        cost = data["trip_cost"] * trips
        for i in range(n):
            balance = data["initial"][i]
            for t in range(h):
                balance = max(balance, schedule[i * h + t])
                paid = min(balance, data["forecast"][i][t])
                short = data["forecast"][i][t] - paid
                balance -= paid
                cost += short * data["penalty"] + balance * data["holding"]
            cost += data["penalty"] * max(0, data["terminal"][i] - balance)
        if best is None or (cost, trips) < best:
            best = cost, trips
    return best


def test_hand_example_and_execution_shortfall():
    d = model.from_forecast([[1, 4]], [2], [5], 1, trip_cost=3, penalty=6)
    plan = model.solve(d, {})
    assert plan["rows"] == [{"id": 0, "day": 1, "target": 4}]
    assert plan["status"] == "OPTIMAL" and plan["objective"] == plan["bound"] == -4
    other = model.baseline(d, {})
    assert other["objective"] == -5 and other["rows"][0]["day"] == 1
    assert model.replay(d, {"rows": []}, d["forecast"])["kpi"] == -19
    assert model.replay(d, plan, [[1, 5]])["kpi"] == -10
    assert model.replay(d, other, [[1, 5]])["kpi"] == -4
    explanation = model.explain(d, plan, {})
    assert "4 bó" in explanation["selected"] and "+15" in explanation["rejected"]


def test_small_instances_and_monotonicity():
    rng = np.random.default_rng(18216)
    for _ in range(32):
        capacities = rng.integers(0, 4, size=2)
        example = model.from_forecast(
            rng.integers(0, 5, size=(2, 3)),
            rng.integers(0, capacities + 1),
            capacities,
            rng.integers(0, 7),
            trip_cost=rng.integers(0, 15),
            penalty=rng.integers(0, 9),
            holding=rng.integers(0, 6),
            terminal=rng.integers(0, capacities + 1),
        )
        best, visits = _enumerate(example)
        plan = model.solve(example, {})
        assert (plan["objective"], len(plan["rows"])) == (-best, visits)
        assert not audit.check(example, plan, {})
        assert model.baseline(example, {})["objective"] <= -best
        assert model.buffered(example, {})["objective"] <= -best
        for relaxed in [
            dict(example, visits=example["visits"] + 1),
            dict(example, capacities=[x + 1 for x in example["capacities"]]),
        ]:
            assert model.solve(relaxed, {})["objective"] >= -best


def test_terminal_penalty_and_just_profitable_visit():
    d = model.from_forecast([[0]], [0], [3], 1, terminal=[2], holding=3, penalty=5, trip_cost=4)
    # Two extra bundles avoid 10 in penalties but cost 6 holding and 4 for the trip.
    assert model.solve(d, {})["rows"] == []
    p = model.solve(dict(d, trip_cost=3), {})
    assert p["objective"] == -9 and p["rows"] == [{"day": 0, "id": 0, "target": 2}]
    same = model.solve(dict(d, penalty=3, trip_cost=0), {})
    assert not same["rows"]


def test_total_budget_and_no_free_refill():
    d = model.from_forecast([[4], [2]], [0, 0], [4, 4], 1, trip_cost=0, ids=[90, 1])
    assert model.solve(d, {})["rows"] == [{"id": 90, "day": 0, "target": 4}]
    assert model.solve(dict(d, visits=0), {})["objective"] == -72
    empty = model.from_forecast([], [], [], 0)
    no_space = model.from_forecast([[9]], [0], [0], 5)
    for f in (model.solve, model.baseline, model.buffered):
        assert not audit.check(empty, f(empty, {}), {})
        assert f(no_space, {})["objective"] == -108
        assert not audit.check(no_space, f(no_space, {}), {})
    tie = model.from_forecast([[1], [1]], [0, 0], [1, 1], 1, trip_cost=0, ids=[99, 9])
    assert model.solve(tie, {})["rows"] == [{"id": 9, "day": 0, "target": 1}]


def test_nonanticipation_and_conservation():
    d = model.from_forecast([[5, 2, 4]], [3], [5], 3, trip_cost=7, terminal=[1])
    p = {"rows": [{"id": 0, "day": 1, "target": 2}]}
    # A low first-day withdrawal leaves more than the scheduled target. No cash is taken out.
    score = model.replay(d, p, [[0, 1, 2]])
    assert score["empty_trips"] == 1 and score["transport_k"] == 7
    assert score["delivered_bundles"] == score["shortage_bundles"] == 0
    assert score["final_bundles"] == 0 and score["idle_bundle_days"] == 5
    assert score["terminal_shortfall_bundles"] == 1 and score["kpi"] == -24
    assert model.replay(d, p, [[0, 0, 0]])["fill_rate"] is None
    with pytest.raises(ValueError):
        model.replay(d, p, [[-1, 0, 0]])
    with pytest.raises(ValueError):
        model.replay(d, p, [[1]])
    with pytest.raises(ValueError):
        model.replay(d, {"rows": p["rows"] * 2}, [[1, 1, 1]])


def test_persisted_records_and_false_optimality(tmp_path):
    d = model.from_forecast([[1, 4]], [2], [5], 2, trip_cost=3, penalty=6)
    decision = model.solve(d, {})
    saved = tmp_path / "decision.json"
    saved.write_text(json.dumps(decision), encoding="utf-8")
    load = json.loads(saved.read_text(encoding="utf-8"))
    assert not audit.check(d, load, {})
    first = load["rows"][0]
    for wrong in [
        dict(load, rows=load["rows"] * 2),
        dict(load, objective=0),
        dict(load, bound=None),
        dict(load, gap=-1),
        dict(load, status="INFEASIBLE"),
        dict(load, rows=[], objective=-19, bound=-19),  # feasible, correctly priced, not optimal
        *(
            dict(load, rows=[dict(first, **{k: x})])
            for k, x in [
                ("id", 1),
                ("id", False),
                ("day", -1),
                ("day", 2),
                ("target", 0),
                ("target", 6),
                ("day", 1.0),
                ("target", "4"),
                ("target", 2.1),
            ]
        ),
    ]:
        saved.write_text(json.dumps(wrong), encoding="utf-8")
        assert audit.check(d, json.loads(saved.read_text(encoding="utf-8")), {})
    assert audit.check(dict(d, visits=0), decision, {})
    assert audit.check(dict(d, initial=[9]), decision, {})


def test_invalid_adapter_data():
    for override in [
        {"visits": -1},
        {"capacities": [2, -1]},
        {"terminal": [3, 9]},
        {"initial": [4, 0]},
        {"initial": []},
        {"forecast": [[1], [1, 2]]},
        {"forecast": [[], []]},
        {"forecast": [[-1], [0]]},
        {"holding": float("nan")},
        {"trip_cost": -5},
        {"ids": [1, 1]},
        {"ids": [0, True]},
        {"penalty": 0.1},
    ]:
        kwargs = dict(forecast=[[2], [1]], initial=[0, 0], capacities=[3, 3], visits=1)
        with pytest.raises(ValueError):
            model.from_forecast(**{**kwargs, **override})
    with pytest.raises(ValueError):
        model.solve({}, {})


def test_simulation_cutoff_and_common_random_numbers():
    c = config(model, "smoke")
    w, truth = make_world(c["n"], 42)
    d = model.generate(w, c)
    saved = json.dumps(d)
    assert "rng" not in d and len(d["history"][0]) == 42 and d["cutoff"] == -1
    periods = [model.baseline, model.buffered, model.solve]
    decisions = [f(d, c) for f in periods]
    scores = [model.evaluate(d, p, copy.deepcopy(truth), c) for p in decisions]
    assert len({s["demand_bundles"] for s in scores}) == 1
    for plan, score in zip(decisions, scores):
        assert not audit.check(d, plan, c)
        assert score["demand_bundles"] + score["final_bundles"] == (
            score["shortage_bundles"] + score["delivered_bundles"] + sum(d["initial"])
        )
        assert score["kpi"] == -sum(
            score[k] for k in ("transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k")
        )
    assert json.dumps(d) == saved
    # Future shock does not enter generation or planning.
    changed = dict(c, stress_pct=0)
    new = model.generate(make_world(c["n"], 42)[0], changed)
    assert d == new and model.solve(new, changed) == decisions[-1]
    assert model.evaluate(new, decisions[-1], copy.deepcopy(truth), changed)["demand_bundles"] == 0
    # Altering the forecast must not alter the scenario against which it is scored.
    forged = copy.deepcopy(d)
    forged["forecast"][0][0] += 800
    assert audit.check(forged, decisions[-1], c)
    assert (
        model.evaluate(forged, decisions[-1], copy.deepcopy(truth), c)["kpi"] == scores[-1]["kpi"]
    )
    assert audit.check(dict(d, cutoff=1), decisions[-1], c)
    assert audit.check(d, decisions[-1], dict(c, trip_cost=c["trip_cost"] + 1))


def test_shuffle_is_irrelevant():
    d = model.from_forecast([[3, 2], [0, 3]], [1, 2], [4, 3], 2, trip_cost=1)
    reverse = {k: v[::-1] if isinstance(v, list) else v for k, v in d.items()}
    for f in (model.baseline, model.buffered, model.solve):
        plan = f(d, {})
        assert f(reverse, {}) == plan
        assert not audit.check(reverse, plan, {})
        assert model.replay(reverse, plan, reverse["forecast"])["kpi"] == plan["objective"]
