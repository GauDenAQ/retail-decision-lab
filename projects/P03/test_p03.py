"""Engineering checks for the deposit model and adaptation to P01."""

import itertools
import json
import math
from datetime import date

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model
from .funding import cashflows, term_days


def _example():
    w, truth = make_world(6, 932)
    w["deposit"] = np.array([100.0, 220.0, 310.0, 50.0, 450.0, 90.0]) * 1000
    w["recent"][:] = 0
    w["consent"][:] = True
    w["segment"] = np.arange(6) % 3
    w["activity"][:] = 0.35
    w["digital"][:] = 0.83
    return w, truth


def test_actual_days_and_basis():
    assert term_days(date(2023, 1, 31), 1) == 28
    assert term_days(date(2024, 1, 31), 1) == 29
    assert term_days(date(2023, 3, 1), 12) == 366
    assert term_days(date(2024, 2, 29), 12) == 365
    q = cashflows(100000, 50000, 0.5, 0.6, 0.2, 90, 365, 200, 10)
    assert q == pytest.approx(
        dict(
            product=10000,
            shifted=2000,
            bank=8000,
            cost=5400 / 365,
            reserve=9000 / 365,
            value=9000 / 365,
        )
    )
    assert cashflows(100000, 100, 0.5, 0.6, 0.2, 90, 360, 200, 10)["bank"] == pytest.approx(9900)
    assert cashflows(100000, 0, 1.0, 1.0, 0, 365, 365, 200, 10)["value"] == -100.0
    assert cashflows(100000, 0, 0.6, 0.5, 0.5, 365, 365, 200, 10)["value"] == pytest.approx(-250.0)
    with pytest.raises(ValueError):
        cashflows(-1, 0, 1.0, 1.0, 0, 1, 365, 200, 10)


def test_enumeration_and_budget_monotonicity():
    w, _ = _example()
    previous = 0
    for cash in (0.0, 2.0, 5.0, 10.0, 30.0):
        d = model.generate(w, {"budget_bp": cash})
        choices = [[None] + [q for q in d["choices"] if q["group"] == g] for g in (0, 4, 8)]
        optimum = 0.0
        for candidate in itertools.product(*choices):
            policy = [q for q in candidate if q is not None]
            if math.fsum(q["reserve"] for q in policy) > d["budget"]:
                continue
            if any(
                math.fsum(q["principal"] for q in policy if q["months"] == term["months"])
                > term["cap"]
                for term in d["terms"]
            ):
                continue
            optimum = max(optimum, math.fsum(q["value"] for q in policy))
        answer = model.solve(d, {})
        assert answer["status"] == "OPTIMAL" and answer["objective"] == pytest.approx(optimum)
        assert previous <= answer["objective"] + 1e-8
        previous = answer["objective"]
        assert not audit.check(d, answer, {})
    assert previous > 0


def test_no_uplift_or_inverted_curve():
    w, _ = _example()
    for cfg in (
        {"sensitivity": 0},
        {"spread_bp": 0.0, "curve_bp": 0.0},
        {"short_cap": 0.0, "long_cap": 0.0, "middle_cap": 0.0},
    ):
        d = model.generate(w, cfg)
        assert model.solve(d, {})["rows"] == []
    d = model.generate(w, {"spread_bp": 190, "curve_bp": -220})
    answer = model.solve(d, {})
    assert answer["rows"] and all(q["months"] != 12 for q in answer["rows"])
    w["activity"][:] = 0.96
    d = model.generate(w, {})
    assert all(q["value"] < 0 for q in d["choices"])
    assert model.solve(d, {})["rows"] == []


def test_timeout_and_aggregation(tmp_path):
    w, truth = _example()
    d = model.generate(w, {})
    answer = model.solve(d, {"seconds": 0})
    assert answer["status"] == "TIME_LIMIT_FEASIBLE"
    assert not audit.check(d, answer, {})
    plan = model.solve(d, {})
    stats = model.evaluate(d, plan, truth, {})
    assert stats["extra_product_k"] == pytest.approx(stats["internal_k"] + stats["extra_bank_k"])
    assert stats["already_renewing_cost_k"] <= stats["expected_cost_k"] <= stats["reserved_k"]
    assert stats["reserved_k"] <= d["budget"]
    offers = model.candidates(d, plan, {})
    assert len({q["id"] for q in offers}) == len(offers) == stats["contacted"]
    assert all(1 <= q["expires"] <= 30 and q["cost"] >= 0 for q in offers)
    plan["rows"].append(plan["rows"][0])
    file = tmp_path / "tampered.json"
    file.write_text(json.dumps(plan), encoding="utf-8")
    assert "duplicate or invalid choice" in audit.check(
        d, json.loads(file.read_text(encoding="utf-8")), {}
    )


def test_filtering_and_empty_group():
    w, _ = _example()
    w["consent"][:] = False
    d = model.generate(w, {})
    assert d["eligible"] == 0 and d["excluded"] == 6
    assert model.solve(d, {})["rows"] == []
    w["deposit"][0] = -1
    with pytest.raises(ValueError):
        model.generate(w, {})
    empty, _ = make_world(0, 3)
    assert model.generate(empty, {})["clients"] == []
