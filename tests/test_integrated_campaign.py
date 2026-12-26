from copy import deepcopy

import pytest

from retail_lab.integrated import build, check, coordinate, settle
from retail_lab.world import make_world


@pytest.fixture(scope="module")
def campaign():
    d = build("small", 42, {})
    return d, coordinate(d)


def test_compare_and_tamper(campaign):
    data, out = campaign
    assert out["independent"]["duplicates"] > 0
    for key in ("repaired", "joint"):
        p = out[key]
        assert not check(data, p)
        assert (
            settle(data, p, make_world(data["n"], 42)[1])["simulated_spend"] <= p["reserve"] + 1e-8
        )
        row = p["rows"][0]
        assert "duplicate client" in check(data, {**p, "rows": p["rows"] + [row]})
        doubled = deepcopy(p)
        doubled["rows"][0]["value"] -= row["fee"]
        assert "contact fee" in check(data, doubled)
        changed = deepcopy(data)
        changed["consent"][row["id"]] = False
        assert "policy" in check(changed, p)
        staff = next(r["staff"] for r in p["rows"] if r["staff"] is not None)
        changed = deepcopy(data)
        changed["staff"][staff]["minutes"] = 0
        assert "staff overload" in check(changed, p)


def test_no_gain_and_retry():
    d = build(
        "smoke", 42, dict(staff_pct=40, budget_each=100, call_pct=100, sms_pct=100, app_pct=100)
    )
    out = coordinate(d)
    assert out["joint"]["net"] == pytest.approx(out["repaired"]["net"])
    assert out["joint"]["net"] > 0
    d["staff"] = []
    out = coordinate(d)
    assert 1 < len(out["joint"]["attempts"]) <= 3
    assert out["joint"]["channel_load"][0] == 0
    assert not check(d, out["joint"])
    d["budget"] = 0
    assert coordinate(d)["joint"]["contacts"] == 0


def test_prefer_feasible_baseline_if_coordination_loses():
    from tests.independent.test_integrated import staff_bottleneck

    example = staff_bottleneck()
    out = coordinate(example)
    assert out["joint"]["net"] == 10
    assert out["repaired"]["net"] == 11
    assert out["preferred"] == "repaired"
    assert coordinate({**example, "rounds": 4})["joint"]["net"] == 11
