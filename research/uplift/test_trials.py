"""Timing, enrollment, masked features and randomized residual learning."""

from dataclasses import fields, replace

import numpy as np
import pytest

from . import SCENES
from .learn import decide, features, fit, nuisance_oof, residual_fit
from .score import check_allocation
from .simulate import generate, history, reveal


@pytest.fixture(scope="module")
def sample():
    train, valid = history(8812)
    x, future = generate(8812, 0)
    return train, valid, x, future, fit(train, valid)


def test_maturity_and_unique_entities(sample):
    train, valid, x, _, _ = sample
    assert train.observed.max() < valid.x.day < valid.observed.min()
    assert valid.observed.max() < x.day
    assert train.x.uid.max() < valid.x.uid.min() < valid.x.uid.max() < x.uid.min()
    for log in (train, valid):
        assert set(log.arm) == {0, 1, 2}
        assert np.allclose(log.probability.sum(axis=1), 1.0)
        assert log.report()["min_probability"] == 0.15


@pytest.mark.parametrize(
    "kind",
    [
        "old",
        "early",
        "late",
        "missing",
        "label",
        "not_random",
        "zero_support",
        "identity",
        "trial_swapped",
    ],
)
def test_inconsistent_historical_logs_must_stop(sample, kind):
    tr, va, _, _, _ = sample
    bad = replace(
        tr,
        arm=tr.arm.copy(),
        y=tr.y.copy(),
        observed=tr.observed.copy(),
        probability=tr.probability.copy(),
        x=replace(tr.x, uid=tr.x.uid.copy()),
    )
    if kind == "old":
        bad = replace(bad, x=replace(bad.x, day=-120))
    elif kind == "early":
        bad.observed[0] = -151
    elif kind == "late":
        bad.observed[0] = 1
    elif kind == "missing":
        bad.arm[bad.x.stratum == 2] = 0
    elif kind == "label":
        bad.y[0] = 2
    elif kind == "not_random":
        bad.probability[:] = 1 / 3
    elif kind == "zero_support":
        bad.probability[0] = [1.0, 0.0, 0.0]
    elif kind == "identity":
        bad.x.uid[0] = bad.x.uid[1]
    else:
        bad, va = va, bad
    with pytest.raises(ValueError):
        fit(bad, va)


@pytest.mark.parametrize(
    "field,value",
    [
        ("consent", False),
        ("recent", 2),
        ("level", 0.66),
        ("digital", np.inf),
        ("spend", -1),
        ("segment", 3),
        ("decline", 0.079),
        ("uid", 0),
    ],
)
def test_public_ineligible_or_malformed(sample, field, value):
    _, _, x, _, fitted = sample
    data = getattr(x, field).copy()
    data[0] = value
    with pytest.raises(ValueError):
        decide(replace(x, **{field: data}), fitted)


def test_hidden_columns_and_environment_cannot_touch_actions(sample, monkeypatch):
    tr, va, x, hidden, fitted = sample
    assert {f.name for f in fields(x)} == {
        "day",
        "uid",
        "consent",
        "level",
        "decline",
        "recent",
        "segment",
        "digital",
        "spend",
    }
    assert {f.name for f in fields(tr)} == {"x", "observed", "arm", "probability", "y"}
    reference = decide(x, fitted)
    logs = {s: reveal(x, hidden, s) for s in SCENES}
    assert np.array_equal(logs["shock"][0].arm, logs["future"][0].arm)
    assert not np.array_equal(logs["future"][0].y, logs["shock"][0].y)
    assert np.array_equal(logs["null"][1][:, 0], logs["null"][1][:, 1])
    assert np.array_equal(logs["null"][1][:, 0], logs["null"][1][:, 2])
    with pytest.raises(ValueError):
        reveal(tr.x, hidden, "shock")

    # No need to query potential outcomes or any simulator during fit or plan.
    def forbidden(*args, **kwargs):
        raise AssertionError("A future label was requested")

    monkeypatch.setattr("research.uplift.simulate.reveal", forbidden)
    monkeypatch.setattr("research.uplift.simulate.potential", forbidden)
    monkeypatch.setattr("projects.P10.learning.potential", forbidden)
    other = decide(x, fit(tr, va))
    for name, choice in reference.actions.items():
        assert np.array_equal(choice, other.actions[name])


def _reverse(x):
    return replace(x, **{f.name: getattr(x, f.name)[::-1] for f in fields(x) if f.name != "day"})


def _permute(log):
    return replace(
        log,
        x=_reverse(log.x),
        y=log.y[::-1],
        arm=log.arm[::-1],
        observed=log.observed[::-1],
        probability=log.probability[::-1],
    )


def test_input_order_has_no_decision_effect(sample):
    tr, va, x, _, fitted = sample
    same = fit(_permute(tr), _permute(va))
    assert same.proof() == fitted.proof()
    a = decide(x, fitted)
    b = decide(_reverse(x), same)
    for name, choice in a.actions.items():
        assert np.array_equal(choice, b.actions[name][::-1])


def test_held_out_probabilities_do_not_see_own_labels(sample):
    tr = sample[0]
    hold = tr.x.uid % 5 == 0
    z = features(tr.x)
    assert np.isfinite(z).all()
    assert np.all(z[np.isnan(tr.x.digital), 2] == 0)
    altered = np.where(hold, 1 - tr.y, tr.y)
    before = nuisance_oof(z, tr.x.uid, tr.y)
    after = nuisance_oof(z, tr.x.uid, altered)
    assert np.array_equal(before[hold], after[hold])
    assert not np.allclose(before[~hold], after[~hold])


def test_two_residual_contrasts_use_known_joint_randomization():
    # Exact expected outcomes on a tiny support repeated in its known proportions.
    arm = np.tile(np.repeat([0, 1, 2], [7, 3, 10]), 1000)
    z = np.ones((len(arm), 1))
    prob = np.array([0.35, 0.15, 0.50])
    target = np.array([0.50, 0.63, 0.29])
    y = target[arm]
    beta = residual_fit(z, y, arm, np.tile(prob, (len(arm), 1)), np.full(len(arm), 0.91), 8)
    np.testing.assert_allclose(beta.ravel(), [0.13, -0.21], atol=2e-6)


def test_selection_uses_only_validation(sample):
    train, valid, _, _, fitted = sample
    # A deliberate change of validation labels may change the selected penalty,
    # but must not change a single fitted coefficient.
    changed = fit(train, replace(valid, y=1 - valid.y))
    assert fitted.proof()["weights"] == changed.proof()["weights"]
    assert fitted.validation != changed.validation
    for model, panel in fitted.validation.items():
        assert panel[str(fitted.selected[model])] == max(panel.values())


def test_wrong_policy_or_integer_certificate(sample):
    _, _, x, _, fitted = sample
    p = decide(x, fitted)
    check_allocation(x, p)
    bad = np.zeros(x.count, dtype=int)
    with pytest.raises(ValueError):
        check_allocation(
            x, replace(p, actions={**p.actions, "R": bad}, opt_vnd={**p.opt_vnd, "R": 0})
        )
    with pytest.raises(ValueError):
        check_allocation(x, replace(p, opt_vnd={**p.opt_vnd, "R": p.opt_vnd["R"] + 1}))
