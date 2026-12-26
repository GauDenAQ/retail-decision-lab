"""Exhaustive, open-loop inventory oracle on imaginary machine labels."""
from itertools import product
from random import Random

import pytest

from tests.extended.review import check_contract, persist, plain


def test_blind_smoke_p13(tmp_path):
    check_contract("P13", tmp_path)


def ledger(d, targets, demand):
    inventory = d["initial"].copy()
    shortage = idle = trips = 0
    for t in range(len(demand[0])):
        for i, name in enumerate(d["ids"]):
            target = targets.get((name, t))
            if target is not None:
                assert 0 < target <= d["capacities"][i]
                trips += 1
                inventory[i] += max(0, target - inventory[i])
            paid = min(inventory[i], demand[i][t])
            inventory[i] -= paid
            shortage += demand[i][t] - paid
            idle += inventory[i]
    deficit = sum(max(0, floor - left) for floor, left in zip(d["terminal"], inventory))
    return -(d["trip_cost"] * trips + d["holding"] * idle + d["penalty"] * (shortage + deficit))


def enumerate_schedules(d):
    slots = [(name, t) for name in d["ids"] for t in range(len(d["forecast"][0]))]
    caps = dict(zip(d["ids"], d["capacities"]))
    best = {}
    for schedule in product(*(range(caps[name] + 1) for name, _ in slots)):
        plan = {slot: target for slot, target in zip(slots, schedule) if target}
        value = ledger(d, plan, d["forecast"])
        count = len(plan)
        best[count] = max(best.get(count, value), value)
    return best


def mapping(decision):
    rows = decision["rows"]
    plan = {(r["id"], r["day"]): r["target"] for r in rows}
    assert len(plan) == len(rows)
    return plan


def test_exact_enumeration_at_every_visit_budget():
    from projects.P13 import model, audit

    rng = Random(827433)
    for _ in range(14):
        caps = [rng.randint(1, 3), rng.randint(1, 3)]
        forecast = [[rng.randrange(5) for day in range(3)] for m in range(2)]
        args = dict(forecast=forecast, initial=[rng.randrange(c + 1) for c in caps],
                    capacities=caps, terminal=[rng.randrange(c + 1) for c in caps],
                    trip_cost=rng.randrange(7), penalty=rng.randrange(8), holding=rng.randrange(5),
                    ids=[80, 17])
        oracle = enumerate_schedules(args)
        previous = float("-inf")
        for budget in range(7):
            data = model.from_forecast(visits=budget, **args)
            expected = max(v for trips, v in oracle.items() if trips <= budget)
            decision = model.solve(data, {})
            assert decision["status"] == "OPTIMAL"
            targets = mapping(decision)
            assert len(targets) <= budget
            assert ledger(args, targets, forecast) == decision["objective"] == expected >= previous
            assert not audit.check(plain(data), plain(decision), {})
            previous = expected


def test_demand_reversal_and_terminal_value(tmp_path):
    from projects.P13 import model, audit

    d = model.from_forecast([[1, 2, 1]], [1], [6], 1, trip_cost=4, holding=2, penalty=10)
    planned, periodic = model.solve(d, {}), model.baseline(d, {})
    assert mapping(planned) == {(0, 1): 3}
    assert planned["objective"] == -6 and periodic["objective"] == -18
    adverse = [[1, 2, 4]]
    cards = []
    for proposal in (planned, periodic):
        outcome = model.replay(d, proposal, adverse)
        assert outcome["kpi"] == ledger(d, mapping(proposal), adverse)
        cards.append(outcome)
    assert cards[0]["kpi"] == -36 and cards[1]["kpi"] == -12
    assert cards[0]["shortage_bundles"] == 3 and cards[0]["machine_days_short"] == 1
    assert cards[1]["shortage_bundles"] == 0
    assert planned == model.solve(d, {})
    assert not audit.check(d, planned, {})
    persist(tmp_path, "demand_reversal.json", dict(plans=[planned, periodic], hidden=adverse, scores=cards))
    forged = dict(periodic, status="OPTIMAL", bound=periodic["objective"], gap=0.)
    assert audit.check(d, persist(tmp_path, "false_optimum.json", forged), {})
    floor = model.from_forecast([[2, 0]], [1], [3], 1, trip_cost=4, holding=1, penalty=10,
                                terminal=[1])
    optimum = model.solve(floor, {})
    assert optimum["objective"] == -6 and mapping(optimum) == {(0, 0): 3}


def test_charge_for_unused_trip_and_stock_conservation():
    from projects.P13 import model

    d = model.from_forecast([[1, 1]], [4], [6], 1, trip_cost=7, holding=2, penalty=3, terminal=[3])
    rows = [dict(id=0, day=0, target=2)]
    card = model.replay(d, dict(rows=rows), [[1, 1]])
    assert card["delivered_bundles"] == 0 and card["empty_trips"] == 1
    assert card["terminal_shortfall_bundles"] == 1 and card["final_bundles"] == 2
    assert card["kpi"] == -20 and card["average_idle_k"] == 12500
    assert card["transport_k"] == 7 and card["holding_k"] == 10
    no_access = model.from_forecast([[0, 5]], [0], [0], 5)
    for method in (model.solve, model.baseline, model.buffered):
        plan = method(no_access, {})
        assert plan["rows"] == [] and plan["objective"] == -60


@pytest.mark.parametrize("field,value", [("target", 7), ("target", 0), ("day", 3), ("id", -1)])
def test_appointment_tampering(field, value, tmp_path):
    from projects.P13 import audit, model

    d = model.from_forecast([[1, 2, 1]], [1], [6], 1, trip_cost=4, holding=2, penalty=10)
    decision = model.solve(d, {})
    decision["rows"][0][field] = value
    assert audit.check(d, persist(tmp_path, f"wrong_{field}_{value}.json", decision), {})
    with pytest.raises(ValueError):
        model.replay(d, decision, d["forecast"])


def test_forecast_is_not_its_own_holdout():
    from copy import deepcopy
    from projects.P13 import model, audit
    from retail_lab.world import make_world
    from retail_lab.engine import config

    cfg = config(model, "smoke")
    world, truth = make_world(cfg["n"], 411159)
    original = model.generate(world, cfg)
    plan = model.solve(original, cfg)
    score = model.evaluate(original, plan, deepcopy(truth), cfg)
    edited = deepcopy(original)
    edited["forecast"] = [[9000] * len(row) for row in original["forecast"]]
    # The validator rejects the changed input. The scorer must still produce the
    # same physical demand for a locked schedule and identical hidden randomness.
    assert audit.check(plain(edited), plain(plan), cfg)
    second = model.evaluate(edited, plan, deepcopy(truth), cfg)
    for name in ("kpi", "demand_bundles", "final_bundles", "shortage_bundles", "constant_mae"):
        assert second[name] == score[name]
    assert second["forecast_mae"] > score["forecast_mae"]
    assert model.solve(original, dict(cfg, stress_pct=300))["rows"] == plan["rows"]


def test_application_rejects_altered_files_p13(tmp_path):
    from tests.extended.review import check_runner
    check_runner("P13", tmp_path)
