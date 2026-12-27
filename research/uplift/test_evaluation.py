"""Analytical off-policy checks with unequal propensities and misspecified models."""

from dataclasses import replace

import numpy as np
import pytest

from .off_policy import evaluate
from .moments import contrast
from .schema import Eligible, Trial
from .score import calibration, policy
from .verify import verify_value


def synthetic(assigned, outcomes=(1, 0, 1)):
    # The first nine ensure empirical coverage even as we vary the final assignment.
    n = 10
    x = Eligible(
        0,
        np.arange(40960, 40960 + n),
        np.ones(n, bool),
        np.full(n, 0.30),
        np.full(n, 0.2),
        np.zeros(n, int),
        np.zeros(n, int),
        np.array([0.1] * 3 + [0.9] * 3 + [np.nan] * 3 + [0.9]),
        np.full(n, 10000.0),
    )
    a = np.array([0, 1, 2] * 3 + [assigned])
    return Trial(x, np.full(n, 93), a, x.propensity, np.take(outcomes, a))


def test_conditional_moments_count_shared_assignment_once():
    log = synthetic(1)
    r, t = np.array([0] * 9 + [1]), np.array([0] * 9 + [2])
    p = np.full((10, 3), 0.5)
    methods = {
        "R": dict(score_k=-4.0, **evaluate(log, r, p)),
        "T": dict(score_k=-12.0, **evaluate(log, t, p)),
    }
    report = contrast(log, p, r, t, p, methods)
    assert report["active_rows"] == 1
    assert report["variance_k2"] == pytest.approx(160**2 * 0.25 * (1 / 0.50 + 1 / 0.15))
    assert report["max_identity_error_k"] < 1e-12
    assert report["aipw_error_k"] == -160
    no_difference = contrast(log, p, t, t, p, {"R": methods["T"], "T": methods["T"]})
    assert no_difference["variance_k2"] == 0
    with pytest.raises(ValueError):
        contrast(log, p, r, t, p, {"R": methods["T"], "T": methods["R"]})


@pytest.mark.parametrize(
    "contact,truth,prob",
    [
        (1, (0, 1, 1), (0.8, 0.2, 0.3)),
        (1, (1, 0, 0), (0.1, 0.3, 0.9)),
        (2, (0, 0, 1), (0.7, 0.2, 0.1)),
        (2, (1, 1, 0), (0.8, 0.5, 0.9)),
        (2, (0, 1, 0), (0.75, 0.3, 0.8)),
    ],
)
def test_ipw_aipw_exact_expectation_against_deliberately_bad_model(contact, truth, prob):
    by_arm = []
    for assigned in range(3):
        log = synthetic(assigned, truth)
        action = np.array([0] * 9 + [contact])
        out = evaluate(log, action, np.tile(prob, (10, 1)))
        by_arm.append(out)
    expected = 160 * (truth[contact] - truth[0]) - (4 if contact == 1 else 12)
    for field in ("aipw_k", "ipw_k"):
        estimates = [d[field] for d in by_arm]
        assert np.dot([0.35, 0.50, 0.15], estimates) == pytest.approx(expected, abs=1e-10)
    assert by_arm[0]["direct_k"] != pytest.approx(expected)
    # Plugging in uniform propensities despite the protocol can be biased.
    if truth[contact] != truth[0]:
        wrong = 3 * 160 * (truth[contact] * [0, 0.50, 0.15][contact] - 0.35 * truth[0])
        assert wrong != pytest.approx(160 * (truth[contact] - truth[0]))


def test_none_exact_zero_even_with_bad_forecasts():
    log = synthetic(1)
    out = evaluate(log, np.zeros(10, dtype=int), np.tile([0.8, 0.1, 0.3], (10, 1)))
    assert out["aipw_k"] == out["ipw_k"] == out["direct_k"] == 0
    assert out["ess_match"] is out["ess_control"] is None
    assert out["matches"] == out["controls"] == 0


def test_logged_overlap_and_eligibility():
    log = synthetic(1)
    actions = np.ones(10, int)
    forecast = np.full((10, 3), 0.5)
    with pytest.raises(ValueError):
        evaluate(replace(log, probability=np.full((10, 3), 1 / 3)), actions, forecast)
    with pytest.raises(ValueError):
        evaluate(replace(log, arm=np.zeros(10, int)), actions, forecast)
    with pytest.raises(ValueError):
        evaluate(log, np.full(10, -1), forecast)
    with pytest.raises(ValueError):
        evaluate(log, actions, np.full((10, 3), np.nan))


def test_correct_calibration_through_joint_arms():
    log = synthetic(2)
    exact = np.tile([1.0, 0.0, 1.0], (10, 1))
    report = calibration(log, exact, exact)
    assert report["brier"] == report["ece"] == report["rmse_uplift"] == 0
    bad = calibration(log, 1 - exact, exact)
    assert bad["brier"] == pytest.approx(1.0)
    assert bad["ece"] == pytest.approx(1.0)
    assert bad["rmse_by_arm"] == [2.0, 0.0]


def test_cost_once_and_harm_counts_distinct_from_no_effect():
    log = synthetic(1)
    choice = np.array([1, 2, 2, 2] + [0] * 6)
    truth = np.array(
        [[0.5, 0.5, 0.7], [0.5, 0.4, 0.4], [0.5, 0.1, 0.8], [0.5, 0.6, 0.51]]
        + [[0.3, 0.2, 0.1]] * 6
    )
    u = np.array([0.3, 0.45, 0.6, 0.2] + [0.1] * 6)
    log = replace(log, y=(u < truth[np.arange(10), log.arm]).astype(int))
    q = np.full((10, 3), 0.5)
    score = policy(log.x, choice, truth, u, q)
    assert score["contacts"] == 4 and score["cost_k"] == 40
    assert score["harmed"] == 1 and score["nonpositive"] == 2 and score["uncovered"] == 3
    assert score["lost"] == score["helped"] == 1
    assert score["score_k"] == pytest.approx(160 * (0.3 - 0.1 + 0.01) - 40)
    assert score["forecast_k"] == score["realized_k"] == -40
    assert score["harm_mass"] == pytest.approx(0.1)
    assert score["expected_durable"] == pytest.approx(0.21)
    assert sum(g["score_k"] for g in score["strata"]) == pytest.approx(score["score_k"])
    metrics = dict(**score, **evaluate(log, choice, q))
    verify_value(log, choice, q, q, truth, u, metrics)
    with pytest.raises(ValueError, match="outcome"):
        verify_value(replace(log, y=1 - log.y), choice, q, q, truth, u, metrics)
    for field in (
        "aipw_k",
        "ipw_k",
        "cost_k",
        "realized_k",
        "harmed",
        "score_k",
        "contacts",
        "forecast_k",
    ):
        with pytest.raises(ValueError, match=field):
            verify_value(log, choice, q, q, truth, u, {**metrics, field: metrics[field] + 1})
