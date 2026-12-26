"""Local engineering checks, separate from the reviewer tests."""
import itertools
import json

import numpy as np
import pytest

from retail_lab.world import make_world
from . import audit, model


def _enumerate(values, cost, cap, budget):
    """Enumeration considers the explicit no-action alternative at every customer."""
    maximum = 0
    for choice in itertools.product(range(-1, len(cap)), repeat=len(values)):
        if any(choice.count(j) > c for j, c in enumerate(cap)):
            continue
        chosen = [(i, j) for i, j in enumerate(choice) if j != -1]
        if sum(cost[x] for x in chosen) <= budget:
            maximum = max(maximum, sum(values[x] for x in chosen))
    return maximum


def test_exact_and_dual_bracket():
    r = np.random.default_rng(418)
    for _ in range(15):
        v = r.integers(-30, 500, (5, 3))
        cost = r.integers(0, 5, v.shape)
        limits = r.integers(0, 3, 3)
        amount = r.integers(1, 9)
        d = model.from_matrix(v, limits, cost, amount)
        best = _enumerate(v, cost, limits, amount)
        answer = model.solve(d, {})
        assert answer["status"] == "OPTIMAL" and answer["objective"] == best
        for k in (0, 1):
            heuristic = model.solve(d, {"milp_edges": 0, "top_k": k})
            assert heuristic["objective"] <= best <= heuristic["bound"] + 1e-8
            assert not audit.check(d, heuristic, {})
        wider = model.from_matrix(v, limits + [1, 0, 0], cost, amount + 1)
        assert model.solve(wider, {})["objective"] >= best


def test_gold_cutoff_and_time_limit():
    d = model.from_matrix([[100, 95], [90, 10], [65, 40]], [1, 2])
    assert model.greedy(d, {})["objective"] == 150
    assert model.solve(d, {})["objective"] == 225
    cut = model.solve(d, {"top_k": 1})
    assert cut["objective"] == 100 and cut["status"] == "FEASIBLE"
    assert cut["bound"] >= 225
    timeout = model.solve(d, {"seconds": 0})
    assert timeout["status"] == "TIME_LIMIT_FEASIBLE"
    assert not audit.check(d, timeout, {})


@pytest.mark.parametrize("n,cfg", [(0, {}), (59, {"cash_per_client": 0}),
                                   (59, {"contact_limit": 0}), (59, {"response_scale": 0})])
def test_empty(n, cfg):
    world, hidden = make_world(n, 721)
    data = model.generate(world, cfg)
    for policy in (model.solve, model.baseline, model.greedy):
        decision = policy(data, cfg)
        assert decision["rows"] == []
        assert model.evaluate(data, decision, hidden, cfg)["kpi"] == 0
        assert not audit.check(data, decision, cfg)


def test_altered_file(tmp_path):
    world, hidden = make_world(257, 6)
    d = model.generate(world, {})
    plan = model.solve(d, {})
    assert plan["rows"]
    path = tmp_path / "action.json"
    path.write_text(json.dumps(plan), encoding="utf8")
    loaded = json.loads(path.read_text(encoding="utf8"))
    assert not audit.check(d, loaded, {})
    loaded["rows"].append(loaded["rows"][0])
    path.write_text(json.dumps(loaded), encoding="utf8")
    assert "duplicate customer" in audit.check(d, json.loads(path.read_text(encoding="utf8")), {})
    j = plan["rows"][0]["offer"]
    d["value"][j] += 20
    assert "net value inconsistent" in audit.check(d, plan, {})


def test_invalid_dimensions_units_days_and_ids():
    with pytest.raises(ValueError):
        model.from_matrix([[5, 1]], [1])
    with pytest.raises(ValueError):
        model.from_offers([dict(id=5, channel=0, value=1, day=30, cost=0)], [3], 0)
    d = model.from_matrix([[8], [2]], [2], [[.5], [.5000009]], 1.)
    assert model.solve(d, {})["objective"] == 8
    world, _ = make_world(8, 721)
    world["id"][0] = 1
    with pytest.raises(ValueError):
        model.generate(world, {})
