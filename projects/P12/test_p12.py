"""Independent grid, null error, power and stopping checks."""

import json
import math
from itertools import product

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model


def full_search(data, cfg):
    choices = []
    for g in range(3):
        candidates = [(0.0, 0)]
        for looks in (1, 2):
            for count in range(20 * looks, 241, 20 * looks):
                days = looks * math.ceil(count / looks / data["capacity"][g])
                if days <= cfg.get("max_days", 28):
                    row = dict(segment=g, pairs=count, days=days, looks=looks)
                    candidates.append(audit.plan_value(data, cfg, row))
        choices.append(candidates)
    return max(
        sum(v for v, _ in group)
        for group in product(*choices)
        if sum(c for _, c in group) <= cfg.get("budget_k", 950)
    )


def test_dominance_and_grid():
    data = model.generate(make_world(35, 18)[0], {})
    last = -math.inf
    for budget in (0, 1, 24, 25, 28, 100, 470, 950, 2000, 5000):
        cfg = {"budget_k": budget}
        d = model.solve(data, cfg)
        assert not audit.check(data, d, cfg)
        assert d["objective"] >= last - 1e-7
        assert d["objective"] == pytest.approx(full_search(data, cfg))
        assert all(
            d["objective"] >= method(data, cfg)["objective"] - 1e-7
            for method in (model.baseline, model.neyman, model.interim)
        )
        last = d["objective"]


@pytest.mark.parametrize("policy", [model.baseline, model.neyman, model.interim, model.solve])
def test_analytical_value_and_null_rate(policy):
    # Check forecast against simulated outcomes with no misspecification.
    cfg = {"uncertainty": 0.0, "replications": 22000}
    w, t = make_world(500, 12)
    data = model.generate(w, cfg)
    d = policy(data, cfg)
    assert not audit.check(data, d, cfg)
    result = model.evaluate(data, d, t, cfg)
    assert result["max_spent_k"] <= d["committed"] <= 950
    assert result["kpi"] == pytest.approx(
        d["objective"], abs=5 * result["within_scenario_se_k"] + 1e-6
    )
    assert 0 <= result["power"] <= 1
    # Under the null, the first test wins with probability a. A second
    # independent chance only exists if the first was neither harmful nor positive.
    no_false_positive = 1.0
    for row in d["rows"]:
        looks = row["looks"]
        if looks:
            a = 0.05 / (3 * looks)
            no_false_positive *= 1 - (a if looks == 1 else a + (1 - 2 * a) * a)
    expected = 1 - no_false_positive
    assert expected <= 0.05
    assert result["null_fwer"] == pytest.approx(expected, abs=0.009)
    assert result["wrong_selection"] >= max(result["wrong_by_segment"])
    assert result["oracle_regret_k"] >= 0


def test_no_peeking_or_charging_after_stop():
    w, _ = make_world(500, 12)
    data = model.generate(w, {})
    rows = model.interim(data, {})["rows"]
    innovations = np.zeros((3, 3, 12))
    for row in rows:
        g = row["segment"]
        k = row["pairs"] // 40
        innovations[0, g, :k] = 9.0
        innovations[0, g, k:] = -90.0
        innovations[1, g, :k] = -9.0
        innovations[1, g, k:] = 90.0
        innovations[2, g, k:] = 9.0
    trial = model.simulate(data, rows, {}, np.zeros(3), innovations)
    assert trial["release"][0].all() and not trial["release"][1].any()
    assert trial["release"][2].all()
    assert trial["cost"][0] == trial["cost"][1] == trial["cost"][2] / 2
    assert trial["stopped"][0].all() and trial["stopped"][1].all()
    assert not trial["stopped"][2].any()


def test_zero_signal_and_zero_budget():
    w, t = make_world(100, 42)
    for cfg in ({"effect_scale": 0.0}, {"budget_k": 0}, {"max_days": 0}):
        data = model.generate(w, cfg)
        d = model.solve(data, cfg)
        assert d["committed"] == d["objective"] == 0
        assert not audit.check(data, d, cfg)
        r = model.evaluate(data, d, t, cfg)
        assert r["null_fwer"] == 0 and r["kpi"] == 0
        if "effect_scale" in cfg:
            assert r["power"] is None
            baseline = model.baseline(data, cfg)
            treatment = model.evaluate(data, baseline, t, cfg)
            assert treatment["kpi"] == -baseline["committed"]
            assert treatment["wrong_selection"] == treatment["null_fwer"]


def test_zero_population_and_arm_integrity(tmp_path):
    w, _ = make_world(0, 42)
    data = model.generate(w, {})
    for method in (model.baseline, model.neyman, model.interim, model.solve):
        d = method(data, {})
        assert d["committed"] == 0
        assert not audit.check(data, d, {})
    w, _ = make_world(500, 19)
    data = model.generate(w, {})
    path = tmp_path / "d.json"
    d = model.interim(data, {})
    path.write_text(json.dumps(d))
    assert not audit.check(data, json.loads(path.read_text()), {})
    for key, bad in (("pairs", 20), ("days", 0), ("segment", 1), ("looks", 3)):
        altered = model.interim(data, {})
        altered["rows"][0][key] = bad
        path.write_text(json.dumps(altered))
        assert audit.check(data, json.loads(path.read_text()), {})
    assert audit.check(data, {**d, "objective": d["objective"] + 1}, {})
    assert audit.check(data, {**d, "committed": 0}, {})
    assert audit.check({**data, "capacity": [0, 1, 2]}, d, {})
    with pytest.raises(ValueError):
        model.generate(w, {"alpha": 1.0})


def test_truth_changes_do_not_revise_plan():
    w, _ = make_world(40, 37)
    before = model.generate(w, {"uncertainty": 0.0})
    w["latent"] = [8] * 40
    for k, v in w.items():
        if k != "rng":
            w[k] = v[::-1]
    after = model.generate(w, {"uncertainty": 0.6})
    assert before == after
    assert model.solve(before, {"uncertainty": 0.0}) == model.solve(after, {"uncertainty": 0.6})
