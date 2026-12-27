"""Constructed experiments, released-code parity, causal isolation and tamper checks."""

from __future__ import annotations

import copy
import itertools
import json
import math

import numpy as np
import pytest
from scipy.special import expit

from projects.P10 import model as p10
from retail_lab.world import make_world

from . import api, cohort, learner, metrics


@pytest.fixture(scope="module")
def base():
    return json.loads(json.dumps(api.run(3101, "base"), allow_nan=False))


@pytest.fixture(scope="module")
def shifted():
    return json.loads(json.dumps(api.run(3101, "shift"), allow_nan=False))


def test_no_interaction_with_the_future(base, shifted):
    for r in (base, shifted):
        assert not api.audit(r)
        assert len(r["input_hash"]) == 64 and int(r["input_hash"], 16)
    for k in ("input_hash", "decisions", "proof"):
        assert base[k] == shifted[k]
    for method in base["methods"]:
        original, other = base["methods"][method], shifted["methods"][method]
        assert original["forecast"] == other["forecast"]
        assert other["score"] < original["score"]
        assert other["harmful"] >= original["harmful"]
        assert original["cost_k"] == other["cost_k"]


def test_old_policy_predictions_and_scores_exactly_follow_release(base, shifted):
    world, pending = make_world(cohort.N, 3101)
    old_data = p10.generate(world, {})
    data, _ = cohort.generate(3101)
    fit = learner.estimate(data)
    np.testing.assert_allclose(fit.old, old_data["prediction"], rtol=1e-12, atol=1e-12)
    for method, fn in (("baseline", p10.baseline), ("reference", p10.solve)):
        old = fn(old_data, {})
        assert old["rows"] == base["decisions"][method]
        assert old["objective"] == pytest.approx(base["methods"][method]["forecast"])
        for r, shock in ((base, 0.0), (shifted, -0.8)):
            score = p10.evaluate(old_data, old, copy.deepcopy(pending), {"shock": shock})
            new = r["methods"][method]
            assert new["score"] == pytest.approx(score["kpi"])
            for key in (
                "harmful",
                "unnecessary",
                "treated",
                "eligible",
                "cost_k",
                "durable_with",
                "durable_without",
                "uplift_rmse",
                "incremental_realized",
            ):
                assert new[key] == pytest.approx(score[key])
            for key in ("brier", "ece"):
                assert new[key] == pytest.approx(score["logit"][key])


def test_aipw_identity_and_orthogonality_under_exact_assignment():
    # Integrate over all 3 assignment options and the two possible observed responses.
    true = np.array([0.15, 0.04, 0.88])
    for nuisance in ([0.01, 0.99, 0.01], [0.95, 0.02, 0.6], [0.2, 0.2, 0.2]):
        agg = np.zeros(3)
        for a, y in itertools.product(range(3), (0, 1)):
            weight = (true[a] if y else 1 - true[a]) / 3
            phi = learner.aipw(np.array([nuisance]), np.array([a]), np.array([y]))
            agg += weight * phi[0]
        np.testing.assert_allclose(agg, true, atol=1e-14)
    out = learner.aipw(np.full((2, 3), 0.5), np.array([1, 2]), np.array([0, 1]))
    assert out[0, 1] == -1 and out[1, 2] == 2  # Clipping would induce bias.


def test_assignment_misspecification_is_a_real_failure_mode():
    # Reuse nominal 1/3 corrections under unequal assignment and wrong nuisance means.
    assignment = [0.7, 0.2, 0.1]
    true = np.array([0.7, 0.8, 0.8])
    wrong = np.array([0.4, 0.4, 0.4])
    biased = wrong + 3 * np.array(assignment) * (true - wrong)
    assert biased[1] < biased[0] and true[1] > true[0]


def test_disjoint_out_of_fold_nuisance_and_no_posterior_leakage():
    obs, _ = cohort.generate(3102)
    h = obs.history
    x, a, y = h["x"], h["arm"], h["y"]
    before, _ = learner.cross_fit(x, a, y)
    altered = y.copy()
    altered[2::5] = 1 - altered[2::5]
    after, _ = learner.cross_fit(x, a, altered)
    np.testing.assert_array_equal(before[2::5], after[2::5])
    assert np.max(np.abs(before[1::5] - after[1::5])) > 0.01

    h["observed"][::11] = 1
    fit = learner.estimate(obs)
    h["y"][::11] = np.nan
    assert fit.proof == learner.estimate(obs).proof
    h["observed"][2] = h["event"][2] + 89
    with pytest.raises(ValueError, match="Premature"):
        learner.estimate(obs)


def test_missing_arm_and_invalid_response():
    obs, _ = cohort.generate(3103)
    h = obs.history
    h["y"][1] = math.nan
    with pytest.raises(ValueError, match="Nonbinary"):
        learner.estimate(obs)
    h["y"][1] = 0.0
    h["arm"][h["arm"] == 2] = 1
    with pytest.raises(ValueError, match="arm"):
        learner.estimate(obs)
    with pytest.raises(ValueError, match="overlap"):
        learner.cross_fit(np.ones((10, 7)), np.zeros(10, dtype=int), np.ones(10))


def test_projection_optimality_with_negative_and_large_pseudo_responses():
    z = np.array(
        [
            [1, -1, 0, 0, 0, 1],
            [1, 1, 0, 0, 1, -1],
            [1, -1, 1, 0, 1, 0],
            [1, 1, 0, 1, 0, -1],
            [1, 1, 1, 1, 1, 0],
        ],
        dtype=float,
    )
    gamma = np.array([1.7, 0.3, -0.7, -0.1, 1.0])
    w = learner.fit_projection(z, gamma)
    ridge = np.array([0.03, 24, 24, 24, 24, 24])
    grad = z.T @ (expit(z @ w) - gamma) + w * ridge
    assert np.linalg.norm(grad) < 1e-7
    prob = expit(z @ w)
    hessian = (z.T * (prob * (1 - prob))) @ z + np.diag(ridge)
    assert np.linalg.eigvalsh(hessian).min() > 0


def tiny(n):
    return dict(
        id=np.arange(n),
        activity=np.full(n, 0.3),
        previous=np.full(n, 0.5),
        spend=np.full(n, 10000 / 3),
        consent=np.ones(n, dtype=bool),
        recent=np.zeros(n, dtype=int),
        region=np.zeros(n, dtype=int),
        segment=np.zeros(n, dtype=int),
        digital=np.zeros(n),
    )


def test_bruteforce_capacity_ties_consent_and_empty():
    p = tiny(6)
    p["consent"][3] = False
    p["recent"][4] = 2
    p["previous"][5] = 0.31
    prob = np.array(
        [
            [0.4, 0.6, 0.6],
            [0.5, 0.7, 0.6],
            [0.7, 0.4, 0.6],
            [0.0, 1.0, 1.0],
            [0.0, 1.0, 1.0],
            [0.0, 1.0, 1.0],
        ]
    )
    for fund in (0, 4, 5, 9, 10, 11, 100):
        actual = learner.by_value(p, prob, 5, fund)
        value = sum(100 * (prob[r["id"], r["arm"]] - prob[r["id"], 0]) - 5 for r in actual)
        all_values = []
        for actions in itertools.product((0, 1, 2), repeat=3):
            if sum(a != 0 for a in actions) * 5 <= fund:
                all_values.append(
                    sum(100 * (prob[i, a] - prob[i, 0]) - 5 for i, a in enumerate(actions) if a)
                )
        assert value == pytest.approx(max(all_values))
        assert all(r["id"] < 2 for r in actual)
    assert learner.by_value(p, np.full((6, 3), 0.4), 5, 100) == []
    assert learner.by_value(tiny(0), np.empty((0, 3)), 5, 100) == []
    tie = np.tile([0.25, 0.5, 0.5], (6, 1))
    assert learner.by_value(p, tie, 5, 5) == [{"id": 0, "arm": 1, "day": 1}]
    with pytest.raises(ValueError):
        learner.by_value(p, prob, 0, 20)


def test_calibration_is_not_the_policy_objective():
    p = tiny(2)
    truth = np.array([[0.1, 0.1, 0.1], [0.5, 0.8, 0.4]])
    constant = np.tile(truth.mean(axis=0), (2, 1))
    alternative = np.array([[0.01, 0.01, 0.01], [0.01, 0.21, 0.01]])
    # In expectation the constant has perfect marginal calibration within each arm.
    # Its Brier is better as well (the irreducible Bernoulli term cancels).
    assert np.mean((constant - truth) ** 2) < np.mean((alternative - truth) ** 2)
    future = cohort.Future(truth, np.zeros(2), np.array([0, 1]), np.array([0, 1]))
    values = []
    for forecast in (constant, alternative):
        rows = learner.by_value(p, forecast, 5, 5)
        values.append(metrics.costs_and_effects(p, rows, forecast, future)["score"])
    assert values == pytest.approx([-5, 25])


def test_zero_lift_costs_and_missing_support():
    p = tiny(4)
    prob = np.tile([0.5, 0.8, 0.4], (4, 1))
    future = cohort.Future(
        np.full((4, 3), 0.4),
        np.arange(4) / 4,
        np.array([0, 0, 1, 2]),
        np.array([True, True, False, False]),
    )
    rows = learner.by_value(p, prob, 5, 10)
    score = metrics.costs_and_effects(p, rows, prob, future)
    assert score["score"] == -10 and score["incremental_realized"] == 0
    assert score["unnecessary"] == 2 and score["harmful"] == 0
    p["consent"][:] = False
    null = metrics.reliability(prob, p, future, prob)
    assert null["ece"] is None and null["uplift_rmse"] is None and null["uplift_bins"] == []
    assert not learner.by_value(p, prob, 5, 100)


def test_paired_randomized_contrast_hand_and_groups():
    p = tiny(2)
    old = np.array([[0.25, 0.5, 0.5], [0.5, 0.25, 0.75]])
    fits = learner.Fits(old, old, np.zeros(3), {})
    future = cohort.Future(old, np.array([0.3, 0.6]), np.array([1, 0]), np.array([1, 0]))
    plans = {
        "baseline": [],
        "reference": [dict(id=0, arm=1, day=1)],
        "candidate": [dict(id=0, arm=1, day=1), dict(id=1, arm=2, day=7)],
    }
    m, paired = metrics.evaluate(p, fits, plans, future)
    # Only id=1 contributes to the paired estimate. A control non-response adds 150.
    assert paired["estimate"] == pytest.approx(20.0 + 150.0)
    assert paired["se_proxy"] == pytest.approx(150.0)
    assert m["candidate"]["ope"]["estimate"] == pytest.approx(340.0)
    assert m["candidate"]["groups"]["digital"][0]["treated"] == 2
    assert m["candidate"]["calibration_by_arm"]["2"]["brier"] is None
    plans["reference"] = plans["candidate"]
    _, exact = metrics.evaluate(p, fits, plans, future)
    assert exact == {"estimate": 0, "se_proxy": 0, "approx95": [0, 0]}


def test_independent_replay_has_no_training_or_solving_calls(base, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Audit called a forbidden fitting or solving function")

    for module, names in [
        (api, ["run", "estimate", "plan", "evaluate", "reveal"]),
        (learner, ["fit_logit", "fit_projection", "cross_fit", "estimate", "plan", "by_value"]),
        (p10, ["generate", "solve", "baseline", "evaluate"]),
    ]:
        for name in names:
            monkeypatch.setattr(module, name, fail)
    pristine = copy.deepcopy(base)
    assert not api.audit(base)
    assert base == pristine


@pytest.mark.parametrize(
    "path",
    [
        "seed",
        "n",
        "scenario",
        "unit",
        "explanation",
        "input_hash",
        "decisions.baseline.0.id",
        "decisions.candidate.0.arm",
        "decisions.reference.0.day",
        "proof.legacy.1.2.0",
        "proof.folds.4.0.3",
        "proof.projection.2.19",
        "proof.trial.2",
        "methods.candidate.forecast",
        "methods.reference.score",
        "methods.baseline.cost_k",
        "methods.baseline.violations",
        "methods.candidate.ope.approx95.0",
        "methods.candidate.uplift_bins.0.truth",
        "methods.candidate.groups.region.0.treated",
        "methods.reference.calibration_by_arm.1.ece",
        "paired_ope.se_proxy",
    ],
)
def test_tamper(base, path):
    bad = copy.deepcopy(base)
    node = bad
    *parents, last = path.split(".")
    for part in parents:
        node = node[int(part)] if isinstance(node, list) else node[part]
    key = int(last) if isinstance(node, list) else last
    value = node[key]
    node[key] = "shift" if last == "scenario" else value + ("x" if type(value) is str else 1)
    assert api.audit(bad)


def test_invalid_or_missing_evidence(base):
    for bad in (None, [], {}, {"seed": 3101}, True):
        assert api.audit(bad)
    for path in ("score", "harmful", "uplift_bins", "status"):
        bad = copy.deepcopy(base)
        del bad["methods"]["reference"][path]
        assert api.audit(bad)
    for key in ("legacy", "folds", "projection", "trial"):
        bad = copy.deepcopy(base)
        del bad["proof"][key]
        assert api.audit(bad)
    for value in (float("nan"), float("inf"), "NaN", False):
        bad = copy.deepcopy(base)
        bad["proof"]["folds"][1][1][1] = value
        assert api.audit(bad)
    for choice in ("duplicate", "swap", "omit", "type"):
        bad = copy.deepcopy(base)
        rows = bad["decisions"]["candidate"]
        if choice == "duplicate":
            rows[0] = rows[1]
        elif choice == "swap":
            rows[0], rows[1] = rows[1], rows[0]
        elif choice == "omit":
            rows.pop()
        else:
            rows[0]["arm"] = True
        assert api.audit(bad)


@pytest.mark.parametrize(
    "seed,scenario", [(True, "base"), (3101.0, "base"), (-1, "base"), (3101, "BASE"), (3101, None)]
)
def test_invalid_arguments(seed, scenario):
    with pytest.raises(ValueError):
        api.run(seed, scenario)


def test_data_hash_and_hidden_inputs_are_separate():
    data, _ = cohort.generate(3104)
    before = data.digest()
    fit = learner.estimate(data)
    plan = learner.plan(data.profiles, fit)
    assert data.digest() == before
    # Region is a reporting stratum, never an outcome predictor or priority.
    data.profiles["region"][:] = 0
    assert before != data.digest()
    assert learner.plan(data.profiles, learner.estimate(data)) == plan
    data.profiles["secret"] = np.ones(cohort.N)
    assert learner.plan(data.profiles, learner.estimate(data)) == plan


def test_exact_paired_variance_enumerates_assignments_and_responses():
    from .development import paired_noise

    p = tiny(2)
    plans = {
        "candidate": [{"id": 0, "arm": 2, "day": 7}, {"id": 1, "arm": 2, "day": 7}],
        "reference": [{"id": 0, "arm": 1, "day": 1}, {"id": 1, "arm": 2, "day": 7}],
    }
    mu = np.array([[0.4, 0.3, 0.9], [0.9, 0.0, 0.9]])
    truth = np.array([[0.2, 0.5, 0.7], [0.5, 0.3, 0.1]])
    report = paired_noise(p, plans, mu, truth)
    assert report["disagree"] == 1
    for key, prediction in (("aipw_var", mu), ("ipw_var", np.zeros_like(mu))):
        var = 0.0
        for arm, y in itertools.product(range(3), (0, 1)):
            gamma = learner.aipw(prediction[:1], np.array([arm]), np.array([y]))[0]
            value = 100 * (gamma[2] - gamma[1])
            mass = (truth[0, arm] if y else 1 - truth[0, arm]) / 3
            var += mass * (value - 20.0) ** 2
        assert report[key] == pytest.approx(var)
    plans["candidate"] = plans["reference"]
    assert paired_noise(p, plans, mu, truth) == {"disagree": 0, "aipw_var": 0.0, "ipw_var": 0.0}


def test_development_comparisons_costs_and_decomposition():
    from .development import COSTS, day, summarize

    runs = [day(s) for s in (3101, 3102)]
    for case in ("base", "shift"):
        summary = summarize([r[case] for r in runs])
        steps = summary["posthoc"]["component_deltas"].values()
        assert sum(step["mean"] for step in steps) == pytest.approx(
            summary["candidate_minus"]["reference"]["mean"]
        )
        for name in cohort.METHODS:
            count = [summary["fees"][str(c)][name]["treated"] for c in COSTS]
            assert count == sorted(count, reverse=True)
            for cost in COSTS:
                assert summary["fees"][str(cost)][name]["cost_k"] <= cohort.FUND
            assert summary["fees"]["5"][name]["score"] == summary["methods"][name]["score"]
