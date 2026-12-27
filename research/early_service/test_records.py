"""Integrity checks against the development archive only."""

from copy import deepcopy
from hashlib import sha256
from math import comb

import pytest

from . import SCENES, report, review, runner, study


@pytest.fixture(scope="module")
def registered():
    first = review.read()[0]
    seed = first["seed"]
    seeds, prefix, old = study.dataset()
    assert seed == seeds[0]
    return first, old, {seed: {s: prefix[seed, s] for s in SCENES}}


def test_original_schedule_and_bound(registered):
    row, original, by_seed = registered
    before = sha256(runner.canonical(row)).digest()
    result = review.verify(row, original, by_seed)
    assert sha256(runner.canonical(row)).digest() == before
    assert result["hindsight"]["base"]["free0"]["least_total_visits"] == 434
    assert result["hindsight"]["base"]["menu4"]["least_total_visits"] == 500


@pytest.mark.parametrize("field", ["full_k", "operating_k", "revision_k", "terminal_cost_k", "met", "lost4"])
def test_edited_score_rejected(registered, field):
    first, original, previous = registered
    row = deepcopy(first)
    x = row["panels"][review.MAIN]["base"]
    x[field] = not x[field] if field == "met" else x[field]+1
    with pytest.raises(ValueError, match="Different score"):
        review.verify(row, original, previous)


def test_changed_target(registered):
    first, original, previous = registered
    row = deepcopy(first)
    card = row["panels"]["reference"]["base"]
    plan = row["schedules"][card["decision_hash"]]
    plan[0][2] = 0
    with pytest.raises(ValueError, match="Invalid appointment"):
        review.verify(row, original, previous)


def test_rehashed_observation_does_not_fix_a_false_rate(registered):
    first, original, previous = registered
    row = deepcopy(first)
    card = row["panels"][review.MAIN]["reversal"]
    trace = deepcopy(row["traces"][card["trace"]])
    trace[1]["rates"][-1] = 1.6
    card["trace"] = study.spec.digest(trace)
    row["traces"][card["trace"]] = trace
    with pytest.raises(ValueError, match="Inconsistent public observation"):
        review.verify(row, original, previous)


def test_digest_checked_before_loading_absent_data(monkeypatch):
    monkeypatch.setattr(review, "DIGEST", "0"*64)
    with pytest.raises(ValueError, match="Unknown development archive"):
        review.read()


def test_no_cohort_fallback(monkeypatch):
    monkeypatch.setitem(study.DEV_HASH, "development_prefix.csv", "0"*64)
    with pytest.raises(ValueError, match="Development archive changed"):
        study.dataset()


def test_envelopes_differ_by_metric_and_keep_equal_options():
    rows = {
        "a": {"operating_k": 100, "successes": 28, "fill_rate": .979},
        "b": {"operating_k": 100, "successes": 27, "fill_rate": .987},
        "c": {"operating_k": 110, "successes": 27, "fill_rate": .987},
        "d": {"operating_k": 100, "successes": 28, "fill_rate": .979},
    }
    assert report.frontier(rows, "successes") == ["a", "d"]
    assert report.frontier(rows, "fill_rate") == ["b"]


def test_draft_thresholds_from_exact_tails():
    # Bonferroni over the three environments, exactly alpha=0.05/3 in each.
    n = 150
    def numerator(observed):
        return sum(comb(n, j)*9**j for j in range(observed, n+1))

    assert 60*numerator(143) < 10**n < 60*numerator(142)
