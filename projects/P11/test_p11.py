"""P11 regression suite. Enumerate a tiny plan and rebuild daily balances."""

import itertools
import json

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model


def plain(data):
    return json.loads(json.dumps(data, default=lambda v: v.tolist()))


def test_enumeration_and_budget_steps():
    w, _ = make_world(7, 47)
    w["consent"][:] = True
    w["recent"][:] = 0
    data = plain(model.generate(w, {}))
    candidates = [None] + list(itertools.product((1, 2), (15, 30, 45)))
    costs = [
        [(0.0, 0) if j is None else audit.ledger(data, i, *j, {})[:2] for j in candidates]
        for i in range(4)
    ]
    feasible = [
        (sum(a for a, b in choice), sum(b for a, b in choice))
        for choice in itertools.product(*costs)
    ]
    last = 0.0
    for total in (0, 14, 15, 16, 60, 71, 128, 360):
        cfg = {"budget_per_household": total / 4}
        best = max(score for score, cost in feasible if cost <= total)
        plan = model.solve(data, cfg)
        assert not audit.check(data, plan, cfg)
        assert plan["objective"] == pytest.approx(best)
        assert plan["objective"] >= last - 1.0e-9
        last = plan["objective"]


@pytest.mark.parametrize("seed", [1, 3, 17, 47])
def test_dual_upper_bound(seed):
    w, _ = make_world(130, seed)
    data = plain(model.generate(w, {}))
    cfg = {"budget_per_household": 9.0}
    exact = model.solve(data, cfg)
    cheap = model.solve(data, {**cfg, "dp_cells": 0})
    assert cheap["status"] == "FEASIBLE" and cheap["method"] == "dual"
    assert not audit.check(data, cheap, cfg)
    assert cheap["objective"] <= exact["objective"] + 1e-7
    assert exact["objective"] <= cheap["bound"] + 1e-7


def test_day_recurrence_and_realized_rollout():
    w, t = make_world(150, 12)
    cfg = {"season": 1.92, "persistence": 0.8, "funding_rate": 6.2}
    data = plain(model.generate(w, cfg))
    for fn in (model.baseline, model.greedy, model.solve):
        decision = fn(data, cfg)
        assert not audit.check(data, decision, cfg)
        result = model.evaluate(data, decision, t, cfg)
        ledger = [
            audit.ledger(data, row["household"], row["package"], row["days"], cfg, t)
            for row in decision["rows"]
        ]
        assert result["kpi"] == pytest.approx(sum(r[0] for r in ledger))
        assert result["avg_daily_gross_k"] == pytest.approx(sum(r[2] for r in ledger))
        assert result["avg_daily_net_k"] == pytest.approx(sum(r[3] for r in ledger))
        assert 0 <= result["new_active_day90"] <= result["new_active"] <= result["active"]
        assert result["active_day90"] <= result["active"]


def test_internal_transfers_only():
    w, t = make_world(22, 1)
    w["consent"][:] = True
    w["recent"][:] = 0
    data = model.generate(w, {})
    data["internal"][:] = 1
    t["sensitivity"][:] = 1.0
    baseline = model.baseline(data, {})
    result = model.evaluate(data, baseline, t, {})
    assert result["avg_daily_net_k"] == 0
    assert result["avg_daily_gross_k"] > 0
    assert result["kpi"] == -baseline["spent"]
    assert model.solve(data, {})["rows"] == []


def test_prohibit_duplicate_household_or_forged_charge(tmp_path):
    w, _ = make_world(10, 32)
    w["consent"][:] = True
    w["recent"][:] = 0
    data = plain(model.generate(w, {}))
    plan = model.baseline(data, {})
    out = tmp_path / "baseline.json"
    out.write_text(json.dumps(plan))
    assert not audit.check(data, json.loads(out.read_text()), {})
    assert audit.check(data, {**plan, "spent": plan["spent"] + 1}, {})
    assert audit.check(data, {**plan, "objective": plan["objective"] - 1}, {})
    plan["rows"][1] = plan["rows"][0].copy()
    out.write_text(json.dumps(plan))
    assert audit.check(data, json.loads(out.read_text()), {})
    assert audit.check({**data, "consent": [False] * 5}, model.baseline(data, {}), {})


def test_missing_households_and_invalid_configuration():
    for n in (0, 3):
        w, t = make_world(n, 3)
        w["consent"][:] = False
        data = plain(model.generate(w, {}))
        d = model.solve(data, {})
        assert not audit.check(data, d, {})
        assert d["rows"] == []
        assert model.evaluate(data, d, t, {})["cost_per_active_k"] is None
    with pytest.raises(ValueError):
        model.generate(w, {"unit_k": 0})
    with pytest.raises(ValueError):
        model.generate(w, {"dp_cells": -1})
    w["activity"][0] = np.nan
    with pytest.raises(ValueError):
        model.generate(w, {})


def test_household_order_future_independence():
    w, t = make_world(29, 53)
    data = model.generate(w, {})
    w = {k: (v if k == "rng" else v[::-1]) for k, v in w.items()}
    w["hidden"] = t["demand"]
    observed = model.generate(w, {})
    assert plain(observed) == plain(data)
    assert model.solve(data, {}) == model.solve(observed, {})
