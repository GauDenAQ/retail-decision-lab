"""Assigned-treatment, timing, null and counterexample checks with synthetic records only."""

import copy
import itertools
import json

import numpy as np
import pytest

from . import api, experiment, gates, population


@pytest.fixture(scope="module")
def first():
    return json.loads(json.dumps(api.run(4101), allow_nan=False))


def ledger(treated=1, control=0, groups=(0, 1), pairs=20):
    result = []
    for g in groups:
        for idx in range(pairs):
            for z in (0, 1):
                result.append(
                    dict(
                        id=len(result),
                        block=g * pairs + idx,
                        group=g,
                        intended=1,
                        treated=z,
                        margin=100.0,
                        q0=0.5,
                        qa=0.5,
                        observed=95,
                        response=treated if z else control,
                    )
                )
    return result


def test_only_development_seed_and_disjoint_population_streams():
    for seed in (-1, 4100, 4131, True, 4101.0, None):
        with pytest.raises(ValueError):
            population.generate(seed)
    data = population.generate(4102)
    assert not np.shares_memory(data.pre.profiles["id"], data.later["id"])
    assert not np.array_equal(data.pre.profiles["activity"], data.later["activity"][:2000])
    assert not np.array_equal(data.early_truth.u, data.late_truth.u[:2000])
    assert len(data.pre.history["y"]) == 7200
    assert np.all(data.pre.history["observed"] <= 0)


def test_post_pilot_reversal_is_invisible_to_gate(first):
    assert api.audit(first) == []
    case = first["scenarios"]
    for name in ("ledger", "gate"):
        assert case["stable"][name] == case["reversal"][name]
    for key in population.POLICIES:
        assert (
            case["decline"]["methods"][key]["later"]["groups"][0]["target_net"]
            == (case["reversal"]["methods"][key]["later"]["groups"][0]["target_net"])
        )
        assert case["stable"]["methods"][key]["pilot"] == case["reversal"]["methods"][key]["pilot"]
    # Same admissible information, opposite outcomes of the lower-confidence rule.
    stable, reversal = (case[k]["methods"]["lower95"] for k in ("stable", "reversal"))
    assert stable["score"] > 0 > reversal["score"]
    assert stable["later"]["contacts"] == reversal["later"]["contacts"] == 1300


def test_no_consulting_later_data_or_hidden_pilot_truth(first, monkeypatch):
    data = population.generate(4101)
    data.later["consent"][:] = False
    data.late_truth.u[:] = 0.5
    data.late_truth.demand[:] = 0.3
    monkeypatch.setattr(api, "generate", lambda seed: data)
    second = api.run(4101)
    assert second["later"] == []
    assert second["proof"] == first["proof"] and second["initial"] == first["initial"]
    for label in population.SCENARIOS:
        for field in ("gate", "ledger"):
            assert second["scenarios"][label][field] == first["scenarios"][label][field]


def test_one_fixed_look_and_missing_observations_pause():
    rows = ledger()
    assert all(gates.stop_rules(rows)["open"]["lower95"])
    rows[0]["observed"] = 96
    decisions = gates.stop_rules(rows)
    assert not decisions["complete"]
    rows[0]["response"] = 0
    assert gates.stop_rules(rows) == decisions
    rows[0]["observed"] = 95
    rows[0]["response"] = None
    assert gates.stop_rules(rows) == decisions
    for rule in ("point", "lower95", "bounded95", "group"):
        assert not any(decisions["open"][rule])
    rows[0]["observed"] = 89
    with pytest.raises(ValueError):
        gates.stop_rules(rows)


def test_sparse_stratum_imbalance_and_empty_stay_closed():
    for rows in ([], ledger(pairs=5), [r for r in ledger() if r["treated"]]):
        assert not any(gates.stop_rules(rows)["open"]["point"])
    half = gates.stop_rules(ledger(groups=(0,)))
    assert half["open"]["group"] == [True, False]
    assert half["evidence"]["1"]["net"] is None
    assert not gates.stop_rules(ledger(0, 1))["open"]["lower95"][0]


def test_aggregate_success_can_hide_harm_in_one_group():
    rows = ledger(0, 1, groups=(0,), pairs=15) + ledger(1, 0, groups=(1,), pairs=80)
    for i, row in enumerate(rows):
        row["id"] = i
    gates_report = gates.stop_rules(rows)
    assert gates_report["open"]["lower95"] == [True, True]
    assert gates_report["open"]["group"] == [False, True]
    assert gates_report["evidence"]["0"]["activity"]["mean"] == -1
    assert gates_report["evidence"]["1"]["net"]["mean"] == 95


def test_all_ranked_enrolled_strata_and_odd_tail_have_positive_probability():
    p = dict(spend=np.zeros(5), digital=np.array([0.1, 0.1, 0.1, 0.8, 0.9]))
    q = np.array(
        [[0.2, 0.6, 0.3], [0.1, 0.5, 0.1], [0.3, 0.8, 0.2], [0.5, 0.2, 0.7], [0.1, 0.3, 0.8]]
    )
    plans = [dict(id=i, arm=1 if i < 3 else 2) for i in range(5)]
    counts = np.zeros(5)
    for coins in itertools.product((0, 1), repeat=3):
        rows = gates.design(p, plans, q, coins)
        assert [r["id"] for r in rows] == [1, 0, 2, 4, 3]
        for row in rows:
            counts[row["id"]] += row["treated"]
        assert rows[0]["treated"] != rows[1]["treated"]
        assert rows[3]["treated"] != rows[4]["treated"]
    np.testing.assert_array_equal(counts, 4)


def test_aipw_exact_randomization_average_with_misspecified_forecasts():
    p = dict(spend=np.zeros(2), digital=np.array([0.1, 0.1]))
    q = np.array([[0.9, 0.01, 0.01], [0.01, 0.98, 0.93]])
    plans = [dict(id=i, arm=1) for i in (0, 1)]
    truth = np.array([[0.1, 0.7], [0.9, 0.7]])
    avg, total = 0.0, 0.0
    for coin, first_y, second_y in itertools.product((0, 1), repeat=3):
        rows = gates.design(p, plans, q, [coin])
        mass = 0.5
        for row, y in zip(rows, (first_y, second_y)):
            p_obs = truth[row["id"], row["treated"]]
            mass *= p_obs if y else 1 - p_obs
            row.update(observed=90, response=y)
        panel = [
            {**row, "block": j, "id": j * 2 + i} for j in range(12) for i, row in enumerate(rows)
        ]
        avg += mass * gates.estimate(panel, True, 0.05)["mean"]
        total += mass
    assert total == pytest.approx(1)
    assert avg == pytest.approx(70 * ((0.7 - 0.1) + (0.7 - 0.9)) / 2 - 5)


def test_residuals_clustered_before_squaring():
    rows = ledger(1, 1, groups=(0,), pairs=12)
    out = gates.estimate(rows, True, 0.05)
    # Residuals cancel exactly inside each block in this constructed sample.
    assert out["mean"] == -5 and out["se_proxy"] == 0
    assert out["bounded_lower"] < out["normal_lower"] == -5
    assert not any(gates.stop_rules(rows)["open"]["lower95"])


def test_charged_for_pilot_even_after_stopping(first):
    for name, part in first["scenarios"].items():
        methods = part["methods"]
        assert methods["none"]["score"] == 0 and methods["none"]["harmful"] == 0
        assert methods["immediate"]["pilot"]["overhead"] == 0
        for key in ("point", "lower95", "bounded95", "group"):
            pilot = methods[key]["pilot"]
            treated = sum(r["treated"] for r in part["ledger"])
            assert pilot["total_cost"] == 5 * treated + 120 + 0.5 * len(part["ledger"])
            assert pilot["contacts"] == treated
            assert pilot["total_cost"] <= 1300 and methods[key]["later"]["total_cost"] <= 6500
            for wave in ("pilot", "later"):
                stage = methods[key][wave]
                assert sum(g["contacts"] for g in stage["groups"]) == stage["contacts"]
                assert sum(g["harmful"] for g in stage["groups"]) == stage["harmful"]
                assert sum(g["net_before_overhead"] for g in stage["groups"]) == pytest.approx(
                    stage["score"] + stage["overhead"]
                )
        if name == "decline":
            stopped = methods["lower95"]
            assert stopped["later"]["contacts"] == 0 and stopped["harmful"] > 0
            assert stopped["score"] == stopped["pilot"]["score"] < 0


def test_hand_count_backfire_not_double_charged():
    p = dict(spend=np.zeros(2))
    truth = np.array([[0.7, 0.2, 0.1], [0.4, 0.2, 0.9]])
    out = experiment.measure(p, truth, np.array([0.5, 0.5]), np.arange(2), np.array([1, 2]), 10)
    assert out["harmful"] == out["realized_backfire"] == 1
    assert out["expected_activity"] == pytest.approx(0)
    assert out["realized_activity"] == 0
    assert out["score"] == pytest.approx(-20)
    assert out["realized"] == -20


@pytest.mark.parametrize(
    "path",
    [
        "unit",
        "input_hash",
        "seed",
        "initial.0.id",
        "later.1.arm",
        "proof.projection.1.2",
        "scenarios.decline.ledger.3.response",
        "scenarios.stable.ledger.2.treated",
        "scenarios.stable.ledger.4.observed",
        "scenarios.stable.ledger.7.q0",
        "scenarios.uneven.gate.open.group.0",
        "scenarios.reversal.gate.evidence.all.net.normal_lower",
        "scenarios.reversal.methods.group.score",
        "scenarios.stable.methods.none.harmful",
        "scenarios.decline.methods.lower95.pilot.overhead",
        "scenarios.stable.methods.lower95.later.groups.0.contacts",
        "scenarios.uneven.diagnostics.naive_vs_rejected",
    ],
)
def test_corruption_is_detected(first, path):
    bad = copy.deepcopy(first)
    node = bad
    *parents, key = path.split(".")
    for field in parents:
        node = node[int(field)] if type(node) is list else node[field]
    if type(node) is list:
        key = int(key)
    v = node[key]
    node[key] = not v if type(v) is bool else v + ("!" if type(v) is str else 1)
    assert api.audit(bad)


def test_independent_validation_never_retrains_or_recomputes_selected_actions(first, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Audit consulted generating code")

    for mod, fields in (
        (api, ["run", "estimate", "by_value", "stop_rules", "design"]),
        (experiment, ["score", "future", "observed_trial", "measure"]),
        (gates, ["estimate", "stop_rules"]),
    ):
        for name in fields:
            monkeypatch.setattr(mod, name, fail)
    before = copy.deepcopy(first)
    assert api.audit(first) == []
    assert before == first


def test_malformed_records_and_extra_information_fail(first):
    for obj in (None, [], {}, "bad"):
        assert api.audit(obj)
    bad = copy.deepcopy(first)
    bad["scenarios"]["stable"]["ledger"].pop()
    assert api.audit(bad)
    rows = ledger()
    rows[0]["future_label"] = 1
    with pytest.raises(ValueError):
        gates.stop_rules(rows)
    rows = ledger()
    rows[0]["treated"] = rows[1]["treated"]
    with pytest.raises(ValueError):
        gates.stop_rules(rows)


def test_break_even_check_uses_no_simulated_truth_from_primary_run(first):
    from .development import null_check

    old = copy.deepcopy(first)
    expected = null_check(old)
    for row in old["scenarios"]["stable"]["ledger"]:
        row["response"] = 1 - row["response"]
        row["treated"] = 1 - row["treated"]
    assert null_check(old) == expected
    assert all(0 <= opened <= 64 for opened in expected.values())


def test_saved_summary_matches_all_seed_rows():
    import csv

    from .development import SCENARIOS, SEEDS, SUMMARY, TRIALS, fingerprint

    doc = json.loads(SUMMARY.read_text(encoding="utf8"))
    assert doc["code"] == fingerprint()
    with TRIALS.open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(SEEDS) * len(SCENARIOS) * len(population.POLICIES)
    for scenario in SCENARIOS:
        records = [row for row in rows if row["scenario"] == scenario]
        for method in population.POLICIES:
            obs = [r for r in records if r["policy"] == method]
            assert [int(r["seed"]) for r in obs] == list(SEEDS)
            assert all(
                float(r["score"])
                == pytest.approx(float(r["pilot_score"]) + float(r["later_score"]), abs=2e-6)
                for r in obs
            )
            d = doc["scenarios"][scenario]["methods"][method]
            assert d["total"] == pytest.approx(np.mean([float(r["score"]) for r in obs]), abs=1e-6)
            assert d["any_open"] == sum(max(int(r["low_open"]), int(r["high_open"])) for r in obs)
            assert d["harmful"] == pytest.approx(np.mean([int(r["harmful"]) for r in obs]))
