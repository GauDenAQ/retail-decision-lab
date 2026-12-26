"""Regression tests for the pricing decision and the independent cash-flow reader."""

from __future__ import annotations

import copy
import itertools
import json
import math

import pytest

from retail_lab.world import make_world

from . import audit, model


def plain(x):
    return json.loads(json.dumps(x, default=lambda v: v.tolist(), allow_nan=False))


def scalar_grid(max_tiers):
    # Independent tiny reference, no solver catalog import.
    options = [
        [
            dict(tier=i + 1, fee=f, waiver=w, benefit=b)
            for f, w, b in itertools.product(price, waiver, (1, 2))
        ]
        for i, (price, waiver) in enumerate(
            (
                ((15, 25, 39), (15000, 30000)),
                ((49, 65, 79), (45000, 70000)),
                ((95, 119, 149), (85000, 120000)),
            )
        )
    ]
    for a, b in itertools.product(*options[:2]):
        yield [a, b]
        if max_tiers == 3:
            for c in options[2]:
                yield [a, b, c]


@pytest.mark.parametrize("tiers, count", [(2, 144), (3, 1872)])
def test_exact_tiny_enumerate_all_independent_menus(tiers, count):
    world, _ = make_world(3, 17)
    cfg = {"max_tiers": tiers}
    data = plain(model.generate(world, cfg))
    expected = max(audit.recompute(data, rows, cfg) for rows in scalar_grid(tiers))
    decision = model.solve(data, cfg)
    assert decision["examined"] == count
    assert decision["objective"] == pytest.approx(expected)
    assert not audit.check(data, decision, cfg)


@pytest.mark.parametrize(
    "params",
    [{}, {"usage": 0}, {"waiver_scale": 0}, {"elasticity": 2.8, "usage": 2.0, "fee_scale": 1.35}],
)
def test_audit_and_customer_conservation(params):
    world, truth = make_world(80, 42)
    data = plain(model.generate(world, params))
    target = model.solve(data, params)["objective"]
    for method in (model.baseline, *model.EXTRA.values(), model.solve):
        decision = method(data, params)
        assert decision["objective"] <= target + 1e-7
        assert not audit.check(data, decision, params)
        result = model.evaluate(data, decision, truth, params)
        assert result["kpi"] == pytest.approx(
            audit.recompute(data, decision["rows"], params, truth)
        )
        assert (
            sum(result["tier_customers"])
            + result["inactive"]
            + result["unbundled"]
            + result["retained_legacy"]
        ) == pytest.approx(80)
        assert result["benefits_k"] >= 0
        if params.get("usage") == 0:
            assert result["benefits_k"] == result["stimulated_spend_k"] == 0.0
        if params.get("waiver_scale") == 0:
            assert result["fees_k"] == 0
            assert result["waived_ratio"] == pytest.approx(1.0)
    assert target >= model.solve(data, {**params, "max_tiers": 2})["objective"] - 1e-8


def test_known_only_and_row_permutation():
    world, truth = make_world(31, 10)
    data = model.generate(world, {})
    reverse = {k: v[::-1] for k, v in data.items()}
    reverse.update(secret=truth["demand"] * 42, future=truth["sensitivity"], seed=10)
    assert plain(model.generate(reverse, {})) == plain(data)
    assert model.solve(reverse, {}) == model.solve(data, {})


def test_candidates_single_plan_increment_and_no_double_cost():
    world, _ = make_world(31, 10)
    data = model.generate(world, {})
    decision = model.solve(data, {})
    offers = model.candidates(data, decision, {})
    assert offers and len({o["id"] for o in offers}) == len(offers)
    for offer in offers:
        i = offer["id"]
        profile = {k: [v[i].item()] for k, v in data.items()}
        profile["id"] = [0]
        best = max(
            audit.recompute(profile, [row], {"overhead": 0}) / 12 for row in decision["rows"]
        )
        assert offer["value"] == pytest.approx(best)
        assert offer["value"] > 0 and offer["cost"] >= 0
        assert offer["expires"] == 30 and offer["risk"] == 0


def test_boundary_balance_waiver():
    data = dict(
        id=[0, 1, 2],
        balance=[14999, 15000, 15001],
        activity=[0.6] * 3,
        digital=[0.7] * 3,
        segment=[0] * 3,
        income=[8000] * 3,
        spend=[3000] * 3,
    )
    item = model.Market(data, {}).offer(model.baseline(data, {})["rows"][0])
    assert item.fee.tolist() == [300, 0, 0]
    assert item.weight[1] == item.weight[2] > item.weight[0]


def test_increasing_fee_lowers_total_profit():
    data = dict(
        id=[0],
        income=[8000],
        segment=[0],
        spend=[2000],
        activity=[0.5],
        digital=[0.3],
        balance=[1000],
    )
    before = model.baseline(data, {"elasticity": 1.5})["objective"]
    after = model.baseline(data, {"elasticity": 1.5, "fee_scale": 1.25})["objective"]
    assert after < before


def test_menu_substitution_vs_third_tier():
    world, _ = make_world(8, 8)
    data = model.generate(world, {})
    single, joint = model.separate(data, {}), model.solve(data, {})
    assert len(single["rows"]) == 3 and len(joint["rows"]) == 2
    assert single["objective"] < joint["objective"]


def test_recompute_tampered_disk(tmp_path):
    world, _ = make_world(12, 47)
    data = plain(model.generate(world, {}))
    valid = model.solve(data, {})
    path = tmp_path / "decision.json"
    path.write_text(json.dumps(valid), encoding="utf-8")
    read = lambda: json.loads(path.read_text(encoding="utf-8"))
    assert not audit.check(data, read(), {})
    for field, value in (("tier", 2), ("fee", 40), ("benefit", True), ("waiver", -1.0)):
        forged = copy.deepcopy(valid)
        forged["rows"][0][field] = value
        path.write_text(json.dumps(forged), encoding="utf-8")
        assert audit.check(data, read(), {})
    for field, value in (
        ("objective", valid["objective"] + 1),
        ("rows", []),
        ("bound", None),
        ("status", "ERROR"),
        ("examined", 47),
    ):
        path.write_text(json.dumps({**valid, field: value}), encoding="utf-8")
        assert audit.check(data, read(), {})


def test_bad_data_and_configuration():
    world, _ = make_world(2, 47)
    data = plain(model.generate(world, {}))
    decision = model.solve(data, {})
    for k, value in (
        ("balance", [-1, 6]),
        ("segment", [1, 3]),
        ("digital", [math.nan, 0.9]),
        ("income", [3]),
        ("id", [0, 0]),
        ("spend", ["10", "19"]),
    ):
        bad = {**data, k: value}
        assert audit.check(bad, decision, {})
        with pytest.raises(ValueError):
            model.generate(bad, {})
    for cfg in ({"max_tiers": 2.5}, {"usage": -1.0}, {"n": 3}, {"elasticity": math.nan}):
        assert audit.check(data, decision, cfg)
        with pytest.raises(ValueError):
            model.generate(data, cfg)
    with pytest.raises(ValueError):
        model.generate({}, {})


def test_empty_and_ties():
    world, truth = make_world(0, 17)
    data = plain(model.generate(world, {}))
    solution = model.solve(data, {})
    assert solution["objective"] == 0.0
    assert solution["rows"] == next(scalar_grid(3))
    assert model.candidates(data, solution, {}) == []
    assert model.evaluate(data, solution, truth, {})["waived_ratio"] is None
    assert not audit.check(data, solution, {})
