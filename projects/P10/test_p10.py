"""Checks for information timing, exact selection and forecast honesty."""

import copy
import json
from itertools import product

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, learning, model


def plain(d):
    return json.loads(json.dumps(d, default=lambda x: x.tolist()))


def test_bruteforce_including_abstention():
    cfg = {"budget_per_profile": 1.875}
    data = plain(model.generate(make_world(8, 0)[0], cfg))
    allowed = [
        i
        for i in range(8)
        if data["consent"][i]
        and data["recent"][i] < 2
        and data["activity"][i] <= 0.65
        and data["previous"][i] - data["activity"][i] >= 0.08
    ]
    assert len(allowed) >= 2
    options = []
    for choices in product((0, 1, 2), repeat=len(allowed)):
        if sum(a != 0 for a in choices) > 3:
            continue
        options.append(
            sum(
                (70 + min(200.0, 0.009 * data["spend"][i]))
                * (data["prediction"][i][a] - data["prediction"][i][0])
                - 5
                for i, a in zip(allowed, choices)
                if a
            )
        )
    decision = model.solve(data, cfg)
    assert decision["objective"] == pytest.approx(max(options))
    assert not audit.check(data, decision, cfg)


def test_risk_is_not_incremental():
    # A very high risk need not imply a high treatment effect.
    data = dict(
        id=[0, 1],
        consent=[True, True],
        recent=[0, 0],
        previous=[0.5, 0.8],
        activity=[0.1, 0.3],
        prediction=[[0.05, 0.06, 0.03], [0.5, 0.6, 0.48]],
        spend=[10000 / 3] * 2,
        fitted={"means": [0.3, 0.4, 0.2]},
    )
    cfg = {"budget_per_profile": 2.5}
    assert model.baseline(data, cfg)["objective"] == pytest.approx(-4.0)
    assert model.solve(data, cfg)["objective"] == pytest.approx(5.0)
    assert model.solve(data, {"budget_per_profile": 2.49})["rows"] == []
    data["prediction"][1] = [0.4, 0.2, 0.15]
    assert not model.solve(data, cfg)["rows"]
    data["prediction"] = [[0.2, 0.6, 0.6]] * 2
    assert model.solve(data, cfg)["rows"] == [dict(id=0, arm=1, day=1)]


def test_no_future_training():
    rng = np.random.default_rng(13)
    history = learning.randomized_history(rng, 1800, 1.0)
    history["observed"][::7] = 1
    train = learning.train(history)
    history["y"][::7] = 1 - history["y"][::7]
    assert plain(train) == plain(learning.train(history))
    history["observed"][1] = history["event"][1] + 89
    with pytest.raises(ValueError):
        learning.train(history)
    assert all(
        r["last_training_label"] < r["first_valid_event"] < r["last_valid_label"] <= 0
        for r in train["diagnostics"]
    )


def test_temporal_overlap_and_invalid_history():
    hist = learning.randomized_history(np.random.default_rng(19), 720, 1.0)
    hist["arm"][:] = 1
    with pytest.raises(ValueError):
        learning.train(hist)


def test_common_arms_and_calibration():
    w, t = make_world(300, 37)
    data = model.generate(w, {})
    results = [
        model.evaluate(data, fn(data, {}), copy.deepcopy(t), {})
        for fn in (model.baseline, model.solve)
    ]
    a, b = results
    assert a["logit"] == b["logit"] and a["constant"] == b["constant"]
    assert sum(arm["n"] for arm in a["holdout_by_arm"].values()) == a["eligible"]
    assert 0 <= b["logit"]["ece"] <= 1 and 0 <= b["constant"]["brier"] <= 1
    assert b["durable_with"] - b["durable_without"] == b["incremental_realized"]
    assert learning.calibration(np.array([]), np.array([]))["brier"] is None
    hand = learning.calibration(np.array([0.1, 0.9]), np.array([0.0, 1.0]))
    assert hand["brier"] == pytest.approx(0.01)
    assert hand["ece"] == pytest.approx(0.1)


def test_zero_effect_exact_loss():
    cfg = {"effect": 0}
    world, truth = make_world(80, 1)
    data = model.generate(world, cfg)
    for fn in (model.baseline, *model.EXTRA.values(), model.solve):
        decision = fn(data, cfg)
        result = model.evaluate(data, decision, copy.deepcopy(truth), cfg)
        assert result["kpi"] == -len(decision["rows"]) * 5
        assert result["incremental_realized"] == result["harmful"] == 0
        assert result["unnecessary"] == len(decision["rows"])


def test_counterfactual_shift_cannot_affect_choice():
    normal = model.generate(make_world(150, 21)[0], {})
    world, truth = make_world(150, 21)
    for k, col in world.items():
        if k != "rng":
            world[k] = col[::-1]
    world["true_effect"] = truth["demand"]
    shock = {"shock": -1.3}
    shifted = model.generate(world, shock)
    assert plain(normal) == plain(shifted)
    current = model.solve(normal, {})
    assert current == model.solve(shifted, shock)
    assert (
        model.evaluate(normal, current, copy.deepcopy(truth), {})["kpi"]
        > model.evaluate(shifted, current, truth, shock)["kpi"]
    )


@pytest.mark.parametrize("empty", [True, False])
def test_empty_or_ineligible(empty):
    world, truth = make_world(0 if empty else 20, 37)
    world["consent"][:] = False
    data = model.generate(world, {})
    d = model.solve(data, {})
    assert d["rows"] == [] and d["objective"] == 0
    assert not audit.check(plain(data), d, {})
    result = model.evaluate(data, d, truth, {})
    assert result["eligible"] == 0 and result["logit"]["brier"] is None


def test_forged_decision_and_increasing_fund(tmp_path):
    data = plain(model.generate(make_world(150, 6)[0], {}))
    for k in ("prediction", "fitted"):
        altered = dict(data)
        del altered[k]
        assert audit.check(altered, model.solve(data, {}), {})
    plans = [model.solve(data, {"budget_per_profile": c}) for c in (0, 0.5, 1.0, 5.0)]
    assert plans[0]["rows"] == []
    assert sorted(p["objective"] for p in plans) == [p["objective"] for p in plans]
    d = model.solve(data, {})
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps(d), encoding="utf8")
    assert not audit.check(data, json.loads(path.read_text(encoding="utf8")), {})
    d["rows"][0]["day"] = 2
    path.write_text(json.dumps(d), encoding="utf8")
    assert audit.check(data, json.loads(path.read_text(encoding="utf8")), {})
    d = model.solve(data, {})
    data["consent"][d["rows"][0]["id"]] = False
    assert audit.check(data, d, {})
    data["prediction"][0][0] = 0.5
    assert audit.check(data, model.solve(data, {}), {})


def test_invalid_configuration_and_input():
    w, _ = make_world(3, 13)
    for bad in ({"unit_cost": -1}, {"history_size": 1}, {"unit_cost": 4.5}, {"n": 2}):
        with pytest.raises(ValueError):
            model.generate(w, bad)
    w["id"][1] = 0
    with pytest.raises(ValueError):
        model.generate(w, {})
