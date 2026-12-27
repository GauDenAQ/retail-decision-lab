"""Link the independent replay to every independently supported published field."""

import math
from pathlib import Path

from .storage import ROOT, lf, parse, sha


def _compare(actual, expected, key):
    if isinstance(expected, dict):
        for label, value in expected.items():
            _compare(actual[label], value, f"{key}/{label}")
    elif isinstance(expected, list):
        for u, v in zip(actual, expected, strict=True):
            _compare(u, v, key)
    elif isinstance(expected, float):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool)
        if key.endswith(("/p_two_sided", "/holm_p")):
            # A small absolute tolerance would make even zero pass for tiny p.
            assert math.isclose(actual, expected, rel_tol=1e-9, abs_tol=0), key
        elif key.endswith("/ci95"):
            # Separate implementations of the inverse Student distribution.
            assert math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-7), key
        else:
            assert math.isclose(actual, expected, rel_tol=0, abs_tol=1e-8), key
    else:
        assert type(actual) is type(expected) and actual == expected, key


def test_published_summary_matches_independent_decision_ledgers():
    publication = ROOT / "adaptive"
    checked = parse(lf(Path(__file__).with_name("verified.json")))
    published = parse(lf(publication / "summary.json"))
    assert checked["disclaimer"] == published["disclaimer"]
    assert checked["plan_sha256"] == sha(lf(publication / "pilot-plan.json"))
    assert set(checked["studies"]) == set(published["studies"])
    means = paired = indicators = 0
    for name, study in checked["studies"].items():
        actual = published["studies"][name]
        fields = ("primary", "worst", "source", "unit", "n", "holm_p")
        _compare(actual, {k: study[k] for k in fields}, name)
        assert set(actual["scenarios"]) == set(study["scenarios"])
        for scenario, cell in study["scenarios"].items():
            current = actual["scenarios"][scenario]
            for key in ("means", "paired", "indicators"):
                assert set(current[key]) == set(cell[key])
            means += len(cell["means"])
            paired += len(cell["paired"])
            _compare(current, {k: cell[k] for k in ("means", "paired")}, f"{name}/{scenario}")
            for method, metrics in cell["indicators"].items():
                indicators += len(metrics)
                _compare(
                    current["indicators"][method],
                    {"mean": metrics, "negative_scores": cell["negative_scores"][method]},
                    f"{name}/{scenario}/{method}",
                )
    assert (means, paired, indicators) == (87, 72, 435)
