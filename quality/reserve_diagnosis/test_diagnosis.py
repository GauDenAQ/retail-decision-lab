"""Diagnostics on synthetic fixtures and development-only disclosures."""

import json
from math import isclose, ulp
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from . import CASES
from .counterexample import simulate
from . import cross
from .portable import projected, separate, study
from .probe import probe_pair, run


def witness():
    return json.loads(Path(__file__).with_name("witness.json").read_bytes())


def test_kernel_switch_log():
    result = cross.verify()
    assert result["windows_automatic_vs_pinned_changes"] == 6
    assert result["linux_automatic_vs_pinned_changes"] == 0
    assert result["cross_system_haswell_matching_cases"] == 6
    assert len(result["different_A_hash"]) == 5


@pytest.mark.parametrize(
    "key", ["A_hash", "gain_hash", "prices_hash", "x_hash", "core_hash"]
)
def test_log_reject_mixed_models(key):
    logs = cross.rows("Windows")
    logs[2][key] = "0" * 64
    with pytest.raises(ValueError, match="matrix"):
        cross.paired("Windows", logs, cross.recorded())


def test_log_reject_changed_rounded_cost():
    logs = cross.rows("Windows")
    logs[6]["modes"]["exact"]["margins"][2] += 1e-13
    with pytest.raises(ValueError, match="rounding"):
        cross.paired("Windows", logs, cross.recorded())


def test_mislabeled_kernel():
    logs = cross.rows("Windows")
    logs[0]["blas"][0]["architecture"] = "Haswell"
    with pytest.raises(ValueError, match="kernel"):
        cross.paired("Windows", logs, cross.recorded())


def test_archived_witness():
    data = witness()
    kernels = data["kernels"]
    assert {b["architecture"] for k in kernels for b in k["blas"]} == {
        "Nehalem",
        "Sandybridge",
        "Haswell",
    }
    assert all(b["num_threads"] == 1 for k in kernels for b in k["blas"])
    cases = [d for d in data["identical_local_rows"] if "key" in d]
    assert [(r["seed"], r["key"]) for r in cases] == [
        (s, k) for s in CASES for k in CASES[s]
    ]
    assert all(
        r["native"] == r["modes"]["separate"]
        and r["native"]["added"] == []
        and r["native"]["dropped"] == []
        for r in cases
    )


@pytest.mark.parametrize("bad", [True, None, 4206.0, "4209", 0])
def test_no_arbitrary_seed(bad):
    with pytest.raises(ValueError, match="development"):
        run(bad)


def test_two_products():
    prices = [0.10322846015434844, 0.04580303642885443]
    cost = [1449.8227893980559] * 2
    m = probe_pair(prices, cost)
    assert m["separate"] - m["exact"] == ulp(m["exact"])
    assert m["exact"] == m["fuse_first"] == m["fuse_second"]
    low = 2.802420973601258
    assert 218.8716810580273 - m["separate"] < low < 218.8716810580273 - m["exact"]


def test_nonrepresentative_case_is_rejected():
    for x in ([0.0, 0.0], [1.0, 0.0], [1.0, 2.0, 3.0]):
        with pytest.raises(ValueError, match="nonzero products"):
            probe_pair(x, [1.0] * len(x))


def test_separate_products_are_ordered():
    obj = SimpleNamespace(
        prices=np.array([0.10322846015434844, 0.04580303642885443]),
        gain=np.array([80.02054274917631, 218.8716810580273]),
        A=np.array([[518.1329017417798, 1449.8227893980559]] * 2),
    )
    y = separate(obj)
    assert y[0] > y[1]
    assert y[1] == 2.8024209736012438
    assert obj.gain[1] == 218.8716810580273


def test_tie_projection_only_on_supported_variables():
    obj = SimpleNamespace(
        ids=np.array([0, 0, 1, 1, 2]),
        fraction=[0, 1, 2],
        x=np.array([0.25, 0.75, 0.3, 0.0, 1.0]),
    )
    margin = np.array([1.0, 1.0 + 1e-15, 1e-15, -1e-15, 2.0])
    projected_order = projected(obj, margin)
    assert projected_order[0] == projected_order[1]
    assert projected_order[2] == 0
    assert margin[2] != 0
    assert projected_order[3:].tolist() == margin[3:].tolist()
    margin[0] = 1.01
    with pytest.raises(ValueError, match="unsupported"):
        projected(obj, margin)


def test_changed_decision_and_calibration():
    with threadpool_limits(limits=1):
        result = simulate()
    original = witness()["counterexample"]
    for key in ("saved", "alternate", "events"):
        assert result[key] == original[key]
    for key in ("base", "shift", "reversal"):
        assert result["score_delta_k"][key] == pytest.approx(
            original["score_delta_k"][key], rel=0, abs=1e-8
        )
    observed = (
        Path(__file__).resolve().parents[1] / "reserve_portability" / "observed.json"
    )
    logs = json.loads(observed.read_bytes())
    events = [
        r
        for job in logs["jobs"].values()
        for r in job["records"]
        if r["seed"] == 4209 and r["detail"]["selected"] == ["conditional"]
    ]
    assert events
    assert result["events"] == [0, 0]
    assert result["saved"]["counts"][3] == 36
    assert result["alternate"]["counts"][3] == 37
    assert result["saved"]["selected"] == result["alternate"]["selected"] == "d=0.27"
    assert all(
        isclose(
            result["score_delta_k"]["reversal"],
            r["detail"]["max_score_diff_k"],
            abs_tol=1e-8,
            rel_tol=0.0,
        )
        for r in events
    )
    [(i, before, after)] = result["calibration_excess_k"]
    assert i == 709 and before < -18 and after > 16


def test_separate_and_projected_rules_are_different_proposals():
    info = study()["development"]
    recorded = witness()["repair_orders"]["development"]
    for seed in recorded:
        for key in recorded[seed]:
            expected = recorded[seed][key]
            actual = info[seed][key]
            for rule in ("separate", "projected"):
                for field in ("added", "dropped", "branch"):
                    assert actual[rule][field] == expected[rule][field]
    assert set(info) == set(map(str, CASES))
    rows = [s for scenarios in info.values() for s in scenarios.values()]
    assert len(rows) == 6
    for item in rows:
        assert item["separate"]["added"] == item["separate"]["dropped"] == []
        assert item["raw_changed"] and not item["projected_changed"]
    assert sum(bool(r["projected"]["added"]) for r in rows) == 3
    assert (
        min(s["projected"]["delta_k"] for s in rows)
        < 0
        < max(s["projected"]["delta_k"] for s in rows)
    )
