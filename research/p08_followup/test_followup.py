"""Check scoring, pairing, feasibility and every saved comparison."""

import copy
import csv
import json
from pathlib import Path

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from . import run as study

HERE = Path(__file__).resolve().parent


@pytest.fixture(scope="module", autouse=True)
def one_thread():
    with threadpool_limits(limits=1):
        yield


def test_tail_fraction_ties_and_bad_input():
    assert study.tail([1, 2, 4, 10], 0.625) == pytest.approx(8)
    assert study.tail([8, 2, 8, 2], 0.75) == pytest.approx(8)
    assert study.tail([2.5], 0.99) == pytest.approx(2.5)
    for values, alpha in [([], 0.5), ([2], 1), ([1, np.nan], 0.7), ([[5]], 0.5)]:
        with pytest.raises(ValueError):
            study.tail(values, alpha)


def test_nested_samples_and_original_scoring():
    world, truth = study.make_world(800, 2403)
    plans = study.plan(world)
    assert len(plans) == 6
    small, large = plans[2][1], plans[5][1]
    np.testing.assert_array_equal(small["loss"], large["loss"][:220])
    assert large["loss"].shape == (800, 24)
    shocks = study.model.shocks(copy.deepcopy(truth["rng"]), 1200, 0.6, large["keys"])
    for _, data, dec in plans:
        independent = study.checked_score(data, dec, shocks)
        official = study.model.evaluate(data, dec, copy.deepcopy(truth), data["settings"])
        for key in ("kpi", "profit", "fee", "cvar"):
            assert independent[key] == pytest.approx(official[key], abs=1e-7)
        assert independent["breaches"] == pytest.approx(official["exceedance"] * 1200)
        assert independent["kpi"] == pytest.approx(
            independent["profit"] - 0.45 * independent["cvar"]
        )


def test_reject_changed_decision_and_bad_score(monkeypatch):
    d, _ = study.make_world(800, 2412)
    _, data, decision = study.plan(d)[4]
    # A binding scenario is feasible within the same tolerance as the original auditor.
    altered = copy.deepcopy(decision)
    altered["rows"][0]["weight"] = 0.2
    assert "weights" in study.audit.check(data, altered, data["settings"])
    assert not study.audit.check(data, decision, data["settings"])
    study.checked_score(data, decision, data["loss"], training=True)
    with pytest.raises(ValueError, match="infeasible"):
        study.checked_score(data, decision, np.full((1, 24), 0.12), training=True)
    stress = np.full((1, 24), 0.1150000001)
    assert study.checked_score(data, decision, stress)["breaches"] == 1
    original = study.model.performance
    monkeypatch.setattr(study.model, "performance", lambda *args: {**original(*args), "cvar": -1})
    with pytest.raises(ValueError, match="cvar"):
        study.checked_score(data, decision, stress)


@pytest.fixture(scope="module")
def rows():
    with (HERE / "evidence/results.csv").open(encoding="utf8", newline="") as f:
        return [
            {
                k: v
                if k in ("method", "test_id")
                else int(v)
                if k in ("seed", "history", "breaches")
                else float(v)
                if v
                else None
                for k, v in row.items()
            }
            for row in csv.DictReader(f)
        ]


def test_missing_duplicated_and_unpaired(rows):
    for bad in (rows[:-1], rows + [rows[0]], [rows[0], *rows[:-1]]):
        with pytest.raises(ValueError, match="pair"):
            study.summary(bad)
    with pytest.raises(ValueError, match="non-paired"):
        study.summary([{**rows[0], "test_id": "modified"}, *rows[1:]])


def test_replay_all_20_seeds(rows):
    assert study.SEEDS == tuple(range(2401, 2421))
    assert len(rows) == 120
    assert len({r["test_id"] for r in rows}) == 20
    replayed = [r for s in study.SEEDS for r in study.trial(s)]
    study.summary(replayed)
    for actual, expected in zip(replayed, rows, strict=True):
        # Exact array hashes can differ across NumPy platforms. Check pairing within
        # each run, then compare numerical metrics across platforms.
        for key in expected:
            if key == "test_id":
                continue
            if isinstance(expected[key], float):
                assert actual[key] == pytest.approx(expected[key], abs=1e-6)
            else:
                assert actual[key] == expected[key]


def test_persisted_summary(rows):
    saved = json.loads((HERE / "evidence/summary.json").read_text(encoding="utf8"))
    computed = study.summary(rows)
    reference = json.loads((HERE.parents[1] / "reports/evaluation.json").read_text(encoding="utf8"))
    locked = reference["projects"]["P08"]
    assert not set(saved["seeds"]) & set(locked["seeds"])
    assert locked["code_hash"] == saved["code_hash"] == computed["code_hash"]
    for key in (
        "means",
        "ranks",
        "worst",
        "mean_absolute_error",
        "overtake_fixed",
        "fall_behind_fixed",
        "settings",
        "test_n",
        "reference_n",
        "disclaimer",
    ):
        assert saved[key] == computed[key]
    assert saved["seeds"] == list(study.SEEDS)
    for section in ("changes", "versus"):

        def compare(x, y):
            if isinstance(x, dict):
                assert set(x) == set(y)
                for k in x:
                    compare(x[k], y[k])
            else:
                assert x == pytest.approx(y, abs=1e-8)

        compare(saved[section], computed[section])
    assert saved["worst"]["kpi"] < 0
    assert saved["changes"]["kpi"]["mean"] == pytest.approx(
        saved["changes"]["profit"]["mean"] - saved["changes"]["penalty"]["mean"]
    )
