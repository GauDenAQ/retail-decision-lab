"""Independent ledgers, counterexamples and controlled faults. No artifact is overwritten."""

from copy import deepcopy
import gzip
import json
from math import comb
from pathlib import Path

import lab  # noqa: F401
import numpy as np
import pytest

from research.coordination_limits.audit import audit
from research.coordination_limits.verify import verify
from .common import EXCEPTION, LIMITS, digest, pairs
from .ledger import ledger
from . import limits, option


def full_record():
    return json.loads(gzip.decompress((LIMITS / "development/exception.json.gz").read_bytes()))


def test_all_stored_limits():
    result = limits.check()
    assert result["stored_decisions"] == 9
    assert (result["base"]["same_offers"], result["base"]["same_schedule"]) == (28, 0)
    assert (result["shift"]["same_offers"], result["shift"]["same_schedule"]) == (30, 30)
    assert result["exception"]["workers_changed"] == 13
    assert result["exception"]["offers_lost"] == result["exception"]["offers_gained"] == 9
    assert result["sensitivity"]["offers_at_4s"] == 2
    assert result["sensitivity"]["original"]["elapsed_exceeds_parameter"] == 14
    assert result["sensitivity"]["candidate"]["elapsed_exceeds_parameter"] == 0


def test_original_and_candidate_agree_on_fallback():
    initial = full_record()
    assert not audit(initial)
    assert initial["decisions"]["feedback"] == initial["decisions"]["reference"]
    assert initial["methods"]["candidate"]["forecast"] == pytest.approx(1701.0858168479217)
    assert initial["methods"]["reference"]["forecast"] == pytest.approx(1666.204324888168)


def test_dominated_solution_cannot_be_certified_by_changing_all_branches():
    # Reproduce the original acceptance of a forged certificate. The peer plan
    # is feasible in precisely this market and already beats the claimed optimum.
    r = full_record()
    plan = r["decisions"]["reference"]
    r["decisions"]["candidate"] = deepcopy(plan)
    r["decision_hashes"]["candidate"] = digest([r["input_hash"], "candidate", plan])
    proposal = r["methods"]["candidate"]
    proposal.update(r["methods"]["reference"])
    proposal["absolute_gap"] = proposal["ceiling"] - proposal["forecast"]
    for leaf in r["proofs"]["candidate"]["branches"]:
        leaf.update(status="infeasible_lp", passes=[])
    assert r["proofs"]["candidate"]["reason"] == "solved"
    assert r["methods"]["original"]["forecast"] > proposal["forecast"] + 34
    assert audit(r, expected_input=r["input_hash"])


def test_changed_sensitivity_rejected_without_writing(monkeypatch):
    read = Path.read_bytes
    changed = []

    def altered(path):
        data = read(path)
        if path.name == "sensitivity.json":
            x = json.loads(data)
            x["rows"][0]["score"] = 1e8
            changed.append(True)
            return json.dumps(x, ensure_ascii=False).encode("utf8")
        return data

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", altered)
        with pytest.raises(ValueError, match="sensitivity"):
            verify()
    assert changed


@pytest.mark.parametrize("fault", ("label", "method", "grid", "gross", "rep", "duration", "upper"))
def test_mutated_cutoff(fault):
    rows = json.loads((LIMITS / "sensitivity.json").read_bytes())["rows"]
    r = rows[0]
    if fault == "label":
        r["reason"] = "solved"
    if fault == "method":
        r["method"] = "candidate"
    if fault == "grid":
        r["caps"] = [1, 1]
    if fault == "gross":
        r["score"] = 1e8
    if fault == "rep":
        rows[0], rows[1] = rows[1], rows[0]
    if fault == "duration":
        r["seconds"] = 0
    if fault == "upper":
        r["upper"] = r["forecast"] - 1
    with pytest.raises(ValueError):
        limits.sensitivity(rows, limits.primary(pairs()))


@pytest.mark.parametrize(
    "fault", ("missing", "duplicate", "other_input", "forecast", "negative_gap", "cost")
)
def test_mutated_comparison(fault):
    rows = pairs()
    r = rows[0]
    if fault == "missing":
        rows.pop(1)
    if fault == "duplicate":
        rows[1] = deepcopy(rows[0])
    if fault == "other_input":
        rows[1]["input_hash"] = rows[2]["input_hash"]
    if fault == "forecast":
        r["candidate"]["forecast"] -= 1
    if fault == "negative_gap":
        r["candidate"]["absolute_gap"] = -0.1
    if fault == "cost":
        r["candidate"]["reserve"] = 1651
    with pytest.raises(ValueError):
        limits.primary(rows)


@pytest.mark.parametrize("fault", ("customer", "agent", "permission", "unit", "overspend"))
def test_mutated_plan(fault):
    r = full_record()
    assert r["seed"] == EXCEPTION
    rows = r["decisions"]["candidate"]
    if fault == "customer":
        rows.append(deepcopy(rows[0]))
    if fault == "agent":
        call = next(v for v in rows if v[1] is not None)
        call[1] = (call[1] + 1) % 40
    if fault == "permission":
        r["market"]["consent"][r["market"]["offers"][rows[0][0]][0]] = False
    if fault == "unit":
        r["unit"] = "VND"
    if fault == "overspend":
        r["market"]["offers"][rows[0][0]][5] += 2000
    r["input_hash"] = digest(r["market"])
    with pytest.raises(ValueError):
        ledger(r)


def test_all_menu_tables_and_scores():
    result = option.check()
    assert result["count"] == 5220 and result["max_error"] < 1e-7
    assert result["split"]["equal"] == pytest.approx(2451.34055718, abs=1e-6)
    assert result["oof"]["equal"] == pytest.approx(2323.84787247, abs=1e-6)
    assert result["appendix"] == {"tickets": 145, "exposures": 96}
    assert result["sensitivity"]["known15"] == result["sensitivity"]["known50"] == 0
    assert result["sensitivity"]["unknown15"] < 0
    assert result["sensitivity"]["delay2"] < 0
    assert 0.24155 < result["min_shift_weight"] < 0.24156


@pytest.mark.parametrize("m,p", ((0, 0.01), (16, 0.018), (48, 0.99), (144, 0.5), (144, 0.027)))
def test_recurrence(m, p):
    expected = [comb(m, k) * p**k * (1 - p) ** (m - k) for k in range(m + 1)]
    np.testing.assert_allclose(option.law(p, m), expected, rtol=1e-12, atol=0)


def test_no_launch_is_different_from_paid_abandonment():
    cancel = option.settle(
        np.zeros(145, dtype=int), np.array([0.0, 2000.0]), 0.1, np.zeros(144), option.DEFAULT
    )
    now = option.settle(np.array([0]), np.array([0.0, 2000.0]), 0.1, np.zeros(144), option.DEFAULT)
    assert cancel["score"] == pytest.approx(-1120.0) and now["score"] == 0
    assert cancel["loss_net"] == pytest.approx(1.0) and cancel["loss_open"] == 0


def test_forecast_does_not_use_target_outcomes():
    a, b = 4619, 4601
    data = {
        (a, "nominal"): (np.array([0.0, 14.0]), 0.2),
        (b, "nominal"): (np.array([0.0, 10.0]), 0.2),
    }
    data.update({(b, s): (np.array([0.0, 12.0]), 0.3) for s in option.SCENES})
    before = option.training(a, [b], data)
    data[a, "shift"] = (np.array([0.0, -2000.0]), 0.01)
    after = option.training(a, [b], data)
    for x, y in zip(before, after, strict=True):
        assert np.array_equal(x, y)
    with pytest.raises(ValueError, match="leakage"):
        option.training(a, [b, a], data)


def test_trial_count_cannot_depend_on_future_scene():
    values = np.array([[0.0, -5.0], [0.0, 6.0]])
    rates = np.array([0.1, 0.9])
    options = option.choices(values, rates, 0)
    actions = option.policy(values[0], options, option.DEFAULT)
    assert len(actions["option"]) == 1
    free = option.policy(values[0], options, option.SETTINGS["free"])
    assert len(free["option"]) > 1
    assert free["option"][0] == 0 and free["option"][-1] == 1
