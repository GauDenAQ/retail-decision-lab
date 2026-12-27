"""Out-of-development checks. No confirmation seed or production endpoint is used."""

from copy import deepcopy

import numpy as np
import pytest

from studies.verification import legacy
from studies.verification.review_api import NAMES, verify


@pytest.mark.parametrize("name", NAMES)
def test_decision_replay_and_ledger(name):
    result = verify(name)
    assert not result["mutations"]["failed"], result["mutations"]
    assert result["legacy_decisions_compared"] >= 1
    assert result["independent"]["policy_scenarios"] >= 6
    assert result["same_input_hash"] == (name not in {"queueing", "coordination"})


def test_delayed_labels_and_nuisance_fold_are_not_used():
    from studies.retention.cohort import generate
    from studies.retention.learner import cross_fit, estimate

    data, _ = generate(3610)
    withheld = np.arange(5, len(data.history["y"]), 37)
    data.history["observed"][withheld] = 1
    first = estimate(data)
    changed = deepcopy(data)
    changed.history["y"][withheld] = 1.0 - changed.history["y"][withheld]
    second = estimate(changed)
    np.testing.assert_array_equal(first.old, second.old)
    np.testing.assert_array_equal(first.candidate, second.candidate)
    x, a, y = (data.history[k] for k in ("x", "arm", "y"))
    # Alter one fold. Its predictions must not react to their own labels.
    flipped = y.copy()
    flipped[2::5] = 1 - y[2::5]
    clean = cross_fit(x, a, y)[0]
    changed = cross_fit(x, a, flipped)[0]
    np.testing.assert_array_equal(clean[2::5], changed[2::5])
    assert np.max(np.abs(clean[1::5] - changed[1::5])) > 1e-4


def test_factor_covariance_equivariant_to_relabelled_columns():
    from studies.portfolio.inputs import training
    from studies.portfolio.factors import regimes

    data = training(3611)
    idx = np.random.default_rng(3611).permutation(24)
    new = {
        **data,
        "loss": data["loss"][:, idx],
        "keys": [data["keys"][i] for i in idx],
        "pre": data["pre"][idx],
        "old": data["old"][idx],
    }
    usual, permuted = regimes(data), regimes(new)
    for x, y in zip(usual, permuted, strict=True):
        np.testing.assert_allclose(x[:, idx], y, atol=1e-12, rtol=1e-10)


def test_roster_review_excludes_exact_minute_30_and_handles_reordered_arrivals():
    from studies.queueing.inputs import day
    from studies.queueing.events import simulate
    from studies.queueing.policy import METHODS

    daydata, hidden, _ = day(3612, "base")
    for j, job in enumerate(daydata["jobs"][:6]):
        job.update(release=29 + (j % 2), due=120)
    left = simulate(daydata, hidden.__getitem__, METHODS["candidate"])
    daydata["jobs"].reverse()
    right = simulate(daydata, hidden.__getitem__, METHODS["candidate"])
    assert left == right
    assert left[0]["review"]["seen"] == sum(job["release"] < 30 for job in daydata["jobs"])


def test_replaced_comparator_is_not_accepted_as_legacy():
    from studies.coordination.api import run

    record = run(3613, "base")
    record["decisions"]["baseline"] = []
    record["methods"]["baseline"] = {k: 0 for k in record["methods"]["baseline"]}
    record["methods"]["baseline"]["unfilled_capacity"] = 2400
    with pytest.raises(ValueError, match="comparator mismatch"):
        legacy.verify("coordination", {"base": record})
