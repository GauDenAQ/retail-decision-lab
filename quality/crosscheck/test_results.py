"""Check the stored review through a second numerical path, including tiny p-values."""

import json
from pathlib import Path
from statistics import fmean

import pytest
from scipy.stats import t

from .storage import METHODS, CASES, NEW_PLAN_ID, NOTICE, sources


@pytest.fixture(scope="module")
def report():
    return json.loads(Path(__file__).with_name("verified.json").read_bytes())


def test_stored_evidence_has_the_expected_sources(report):
    source, qa = sources(True)
    assert report["qa"] == qa
    assert set(report["studies"]) == set(METHODS)
    assert report["complete"] and report["disclaimer"] == NOTICE
    assert report["plan_sha256"] == NEW_PLAN_ID
    assert report["records"] == 1500 and report["clusters"] == 500 and report["scores"] == 8700
    assert max(row["max_abs_score_error"] for row in report["studies"].values()) < 1e-7
    for name, study in report["studies"].items():
        assert study["source"] == source[name] and study["tamper_cases_rejected"] == 2
        assert study["records"] == 300 and study["scores"] == 300 * len(METHODS[name])
        assert study["clusters"] == 100


@pytest.mark.parametrize("name", sorted(METHODS))
def test_stored_effect_arithmetic(report, name):
    study = report["studies"][name]
    sample = study["scenarios"]
    assert set(sample) == set(CASES)
    for cell in sample.values():
        assert set(cell["means"]) == set(METHODS[name])
        for method, paired in cell["paired"].items():
            contrast = cell["means"]["candidate"] - cell["means"][method]
            assert paired["mean"] == pytest.approx(contrast, rel=0, abs=1e-9)
            assert paired["wins"] + paired["ties"] + paired["losses"] == 100
    expected = fmean(r["paired"]["reference"]["mean"] for r in sample.values())
    assert study["primary"]["mean"] == pytest.approx(expected, rel=0, abs=1e-9)
    for field in ("primary", "worst"):
        effect = study[field]
        se = effect["sd"] / 10
        half = t.ppf(0.975, 99) * se
        assert effect["n"] == effect["wins"] + effect["ties"] + effect["losses"] == 100
        assert effect["ci95"] == pytest.approx(
            [effect["mean"] - half, effect["mean"] + half], rel=5e-10
        )
        p_two = 2 * t.sf(abs(effect["mean"]) / se, 99)
        assert effect["p_two_sided"] == pytest.approx(p_two, rel=5e-10, abs=0)
        assert effect["min"] <= effect["p10"] <= effect["median"] <= effect["max"]


def test_stored_holm_is_step_down(report):
    ordered = sorted(report["studies"].values(), key=lambda x: x["primary"]["p_two_sided"])
    p = 0
    for rank, row in enumerate(ordered):
        p = min(1, max(p, (5 - rank) * row["primary"]["p_two_sided"]))
        assert row["holm_p"] == pytest.approx(p, rel=1e-13, abs=0)
