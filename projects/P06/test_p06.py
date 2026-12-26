"""Boundary and accounting checks for the cashback menu."""

import json
from itertools import product

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model


def test_refund_and_threshold():
    grant = model.cashback_vnd
    assert grant(1010000, 10000, 1000000, 100, 15000) == 10000
    assert grant(1010000, 10001, 1000000, 100, 15000) == 0
    assert grant(1010000, 9999, 1000000, 100, 15000) == 10000
    assert grant(9999999, 100, 0, 100, 15000) == 15000
    assert grant(10000, 10500, 0, 100, 15000) == 0
    with pytest.raises(ValueError):
        grant(20, -1, 1, 50, 300)


def test_tiny_independent_search_over_integer_rewards():
    w, _ = make_world(8, 71)
    last = 0.0
    for fund in (0, 5, 15, 35, 60):
        d = model.generate(w, {"fund_per_card": fund})
        candidates = [None]
        if fund:
            candidates += [dict(d["flat"], cap=c * 1000) for c in range(1, min(fund, 35) + 1)]
            candidates += [
                dict(threshold=t, rate_bp=r, cap=c)
                for t, r, c in product(d["thresholds"], d["rates"], d["caps"])
                if c <= fund * 1000
            ]
        optimum = max(audit.settlement(d, q)["net_vnd"] for q in candidates)
        answer = model.solve(d, {})
        assert answer["objective"] == optimum / 1000
        assert not audit.check(d, answer, {})
        assert last <= answer["objective"]
        assert answer["objective"] >= model.best_flat(d, {})["objective"]
        last = answer["objective"]


def test_mass_cap_reach_and_fake_reserve(tmp_path):
    w, truth = make_world(30, 67)
    w["spend"][:] = 100000.0
    d = model.generate(w, {"refund_bp": 0})
    flat = model.baseline(d, {})
    assert flat["ledger"]["at_cap"] == 30
    assert flat["ledger"]["returned_vnd"] == d["budget"]
    assert not audit.check(d, flat, {})
    flat["ledger"]["reserved_vnd"] -= 1
    path = tmp_path / "forged.json"
    path.write_text(json.dumps(flat), encoding="utf-8")
    assert "ledger mismatch" in audit.check(d, json.loads(path.read_text(encoding="utf-8")), {})


def test_pull_forward_counts_only_as_liability():
    w, _ = make_world(1, 19)
    d = model.generate(w, dict(refund_bp=0))
    d.update(base=[930000], wallet=[100000], interest=[300])
    rule = dict(threshold=1000000, rate_bp=100, cap=15000)
    statement = model._settle(d, rule)
    assert statement == audit.settlement(d, rule)
    assert statement["pulled_vnd"] > 0
    assert statement["net_vnd"] == statement["stimulated_vnd"] * 180 // 10000 - 10000
    assert statement["stimulated_vnd"] + statement["pulled_vnd"] + 930000 == 1000000


def test_no_profit_and_empty_population():
    for n, cfg in [
        (0, {}),
        (70, {"conversion_scale": 0}),
        (70, {"margin_bp": 0}),
        (70, {"refund_bp": 10000}),
        (70, {"fund_per_card": 0}),
    ]:
        w, t = make_world(n, 1)
        d = model.generate(w, cfg)
        a = model.solve(d, {})
        assert not a["rows"]
        assert not model.evaluate(d, a, t, {})["over_budget"]


def test_hidden_spending_risk():
    w, t = make_world(80, 21)
    d = model.generate(w, {})
    plan = model.solve(d, {})
    t["demand"] = np.full(80, 2.0)
    metrics = model.evaluate(d, plan, t, {})
    assert metrics["actual_cost_k"] <= metrics["commitment_k"]
    assert metrics["overspend_if_only_expected_k"] > 0
