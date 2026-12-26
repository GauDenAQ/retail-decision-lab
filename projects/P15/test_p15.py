"""Temporal counterexamples, independent nearest ranks and accounting identities."""

from copy import deepcopy
from math import ceil

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model, simulation


def sample(n=24, seed=42):
    world, truth = make_world(n, seed)
    return model.generate(world, {}), truth


def account():
    return dict(
        id=0, balance=[500] * 13, scale=5, consent=True, recent=0,
        plan=[[0] * 7 for _ in range(13)],
        known=[(w - 11) * 7 for w in range(12)],
        residual=[[-501] + [0] * 6 for _ in range(12)],
    )


def test_explicit_search():
    d, _ = sample(24, 47)
    values = []
    for q in (0, 10, 20, 30, 40, 50, 70, 90):
        score, count = 0, 0
        for person in d["accounts"]:
            if not person["consent"] or person["recent"] >= 2:
                continue
            for w in range(8, 12):
                if person["known"][w] > 0:
                    continue
                p = np.array(person["plan"][w])
                paths = [
                    person["balance"][w] + np.cumsum(p + person["residual"][j]).min()
                    for j in range(w) if person["known"][j] <= 7 * (w - 12)
                ]
                minima = sorted(paths)
                if q and minima[ceil(len(minima) * q / 100) - 1] < 0:
                    actual = person["balance"][w] + np.cumsum(p + person["residual"][w]).min()
                    score += 48 if actual < 0 else -22
                    count += 1
        values.append((score, -count, -q))
    optimum, _, neg_q = max(values)
    answer = model.solve(d, {})
    assert answer["objective"] == optimum / 10 and answer["q"] == -neg_q
    assert not audit.check(d, answer, {})
    assert model._fit(d, {}, "quantile", cache=False) == answer


def test_boundary_and_first_breach(monkeypatch):
    a = account()
    d = dict(accounts=[a])
    assert model.baseline(d, {})["rows"] == [dict(id=0, day=0)]
    assert not model.baseline(d, dict(fixed_k=499))["rows"]
    a["plan"][12] = [-500, 0, 0, 0, 0, 0, 0]
    assert not model.planned(d, {})["rows"]
    a["plan"][12][3] = -1
    a["plan"][12][4] = 100
    plan = model.planned(d, {})
    assert len(plan["rows"]) == 1
    monkeypatch.setattr(simulation, "noise", lambda *args: np.zeros((1, 1, 7)))
    result = model.evaluate(d, plan, {"rng": None}, {})
    assert result["lead_days"] == 4 and result["kpi"] == 4.8
    assert result["nuisance_points"] == 0.2 and result["late_notice_day1"] == 0


def test_timestamp_cut_and_late_labels():
    a = account()
    a["known"][7] = -27  # One day after the first validation origin.
    a["residual"][7][0] = 5000
    s = model.signals([a])
    assert list(s["total"][0]) == [7, 9, 10, 11, 12]
    assert list(s["hits"][0]) == [7, 8, 9, 10, 11]
    a["residual"][7][0] = -501
    s2 = model.signals([a])
    assert s2["hits"][0, 0] == s["hits"][0, 0]
    assert s2["hits"][0, 1] == s["hits"][0, 1] + 1
    a["known"][11] = 1
    with pytest.raises(ValueError, match="unknown residual"):
        model.solve(dict(accounts=[a]), {})
    a["residual"][11] = None
    decision = model.solve(dict(accounts=[a]), {})
    assert decision["q"] == 10 and decision["objective"] == 14.4
    assert not audit.check(dict(accounts=[a]), decision, {})


def test_zero_history_and_no_positive_value():
    a = account()
    a["known"] = [1] * 12
    a["residual"] = [None] * 12
    a["plan"][12][1] = -1000
    d = dict(accounts=[a])
    assert model.planned(d, {})["rows"]
    r = model.solve(d, {})
    assert r["q"] == 0 and not r["rows"] and not audit.check(d, r, {})
    bad = account()
    for w in range(8, 12):
        bad["residual"][w] = [0] * 7
    assert model.solve(dict(accounts=[bad]), {})["q"] == 0
    assert model.solve(dict(accounts=[account()]), {"miss_points": 0})["q"] == 0


def test_hidden_regime_independence_and_reordering():
    data, t = sample(120)
    original = model.solve(data, {})
    data["accounts"].reverse()
    assert model.solve(data, {"shock_pct": -100}) == original
    assert model.solve(data, {"shock_pct": 300}) == original
    good = model.evaluate(data, original, deepcopy(t), {"shock_pct": -100})
    stressed = model.evaluate(data, original, deepcopy(t), {"shock_pct": 300})
    assert good["shortages"] < stressed["shortages"]
    assert good["alerts"] == stressed["alerts"]
    assert good["false_alerts"] > stressed["false_alerts"]
    for out in (good, stressed):
        assert out["missed"] + out["true_alerts"] == out["shortages"]
        assert out["missed_ineligible"] + out["missed_eligible"] == out["missed"]
        assert 0 <= out["empirical"]["brier"] <= 1
    exp = model.explain(data, original, {})
    assert "kịch bản" in exp["selected"] and exp["rejected"]


@pytest.mark.parametrize("n", [0, 3, 24])
def test_no_permission(n):
    data, t = sample(n)
    for i, a in enumerate(data["accounts"]):
        a.update(consent=bool(i % 2), recent=2 if i % 2 else 0)
    for policy in [model.baseline, model.planned, model.solve]:
        r = policy(data, {})
        assert not r["rows"] and not audit.check(data, r, {})
        out = model.evaluate(data, r, deepcopy(t), {})
        assert out["kpi"] == 0 and out["lead_days"] is None and out["eligible"] == 0
        assert out["empirical"]["brier"] is None


def test_altered_payloads():
    data, _ = sample(120)
    r = model.solve(data, {})
    assert not audit.check(data, r, {})
    for key, bad in [
        ("rows", []), ("q", 99), ("gap", 1), ("policy", "bad"),
        ("validation", []), ("rows", r["rows"] + r["rows"]),
        ("bound", float("inf")), ("objective", r["objective"] + 0.01),
    ]:
        assert audit.check(data, {**r, key: bad}, {})
    r["rows"][0]["day"] = 1
    assert audit.check(data, r, {})
    for param in (dict(false_points=-1), dict(shock_pct=float("nan")), dict(fixed_k=True)):
        with pytest.raises(ValueError):
            model.solve(data, param)
    with pytest.raises(ValueError):
        model.solve(data, dict(n=300))


@pytest.mark.parametrize("k,v", [
    ("id", 1), ("consent", "yes"), ("balance", [-1] * 13), ("scale", 0),
    ("plan", [[True] * 7] * 13), ("known", [-300] * 12), ("residual", [None] * 12),
])
def test_malformed(k, v):
    d = dict(accounts=[account()])
    r = model.solve(d, {})
    d["accounts"][0][k] = v
    with pytest.raises(ValueError):
        model.solve(d, {})
    assert audit.check(d, r, {})
    del d["accounts"][0][k]
    assert audit.check(d, r, {})
