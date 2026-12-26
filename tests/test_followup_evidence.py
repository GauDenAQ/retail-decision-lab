"""Check that supplementary summaries can be regenerated from paired observations."""

import csv
import json
import statistics
from pathlib import Path

import pytest

from retail_lab.engine import code_hash
from extensions.runner import version
from research.p13_followup.study import contrast, summarize
from tools.reproduce_check import compare

ROOT = Path(__file__).resolve().parents[1]


def load(folder):
    base = ROOT / "research" / folder
    with (base / "pairs.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f)), json.loads(
            (base / "summary.json").read_text(encoding="utf-8")
        )


def test_copy_of_same_report_is_not_a_reproduction():
    with pytest.raises(ValueError, match="fresh execution"):
        compare(ROOT)


def test_reproduction_references():
    report = json.loads((ROOT / "reports/reproduction.json").read_text(encoding="utf-8"))
    with (ROOT / "runs/summary.csv").open(encoding="utf-8-sig") as f:
        original = {r["project"]: r for r in csv.DictReader(f)}
    assert set(original) == {p["project"] for p in report["projects"]}
    for p in report["projects"]:
        row = original[p["project"]]
        assert row["run"] == p["original"] != p["repeated"]
        assert row["version"] == p["code_hash"]
        assert int(row["pairs"]) == p["scenarios"]
    assert sum(p["scenarios"] for p in report["projects"]) == report["scenarios"] == 100
    assert sum(p["decisions"] for p in report["projects"]) == report["decisions"] == 335
    assert report["differences"] == [] and report["max_absolute_difference"] == 0


def test_p04_paired_grid_and_two_caps():
    rows, s = load("p04_buffer")
    assert s["code_hash"] == code_hash("P04")
    assert len(s["groups"]) == 24 and len(rows) == s["paired_scores"] == 480
    assert {int(r["seed"]) for r in rows} == set(range(2301, 2321))
    populations, actions, scores = {}, {}, {}
    for r in rows:
        seed, reserve, multiplier = (
            int(r["seed"]),
            int(r["reserve_pct"]),
            float(r["usage_multiplier"]),
        )
        assert populations.setdefault(seed, r["population_sha256"]) == r["population_sha256"]
        key = (seed, reserve, r["method"])
        assert actions.setdefault(key, r["decision_sha256"]) == r["decision_sha256"]
        assert float(r["original_cap"]) == 550000
        assert float(r["planning_cap"]) == 5500 * (100 - reserve)
        assert float(r["planned_capital"]) <= float(r["planning_cap"]) + 1e-7
        assert float(r["original_excess"]) == pytest.approx(
            max(0, float(r["realized_capital"]) - 550000)
        )
        case = (seed, multiplier, r["method"], reserve)
        assert case not in scores
        scores[case] = float(r["kpi"])
    assert len(actions) == 240
    for g in s["groups"]:
        b, u, k = g["reserve_pct"], g["usage_multiplier"], g["method"]
        sample = [
            r
            for r in rows
            if (int(r["reserve_pct"]), float(r["usage_multiplier"]), r["method"]) == (b, u, k)
        ]
        assert len(sample) == 20
        changes = [scores[i, u, k, b] - scores[i, u, k, 0] for i in range(2301, 2321)]
        assert statistics.mean(changes) == pytest.approx(g["mean_delta"])
        assert statistics.stdev(changes) == pytest.approx(g["sd_delta"])
        assert sum(float(r["original_excess"]) > 1e-7 for r in sample) == g["breaches"]
        assert max(float(r["original_excess"]) for r in sample) == pytest.approx(g["max_excess"])


def test_p13_same_decisions_cost_and_counterexample():
    rows, s = load("p13_followup")
    assert s["code_hash"] == version("P13")
    assert len(rows) == 60
    choices = {}
    for r in rows:
        key = tuple(r[k] for k in ("input_hash", "baseline", "solve", "buffered"))
        seed = int(r["seed"])
        assert choices.setdefault(seed, key) == key
        extra, unmet, terminal, gain, original, buffered = [
            int(r[k])
            for k in (
                "additional_holding",
                "avoided_unmet",
                "avoided_terminal",
                "benefit",
                "original_cost",
                "buffered_cost",
            )
        ]
        assert gain == original - buffered == 12 * (unmet + terminal) - extra
        if seed == 2516 and r["demand_pct"] == "100":
            assert gain == -575
    assert set(choices) == set(range(2501, 2521))
    for level in ("60", "100", "160"):
        sample = [
            {
                k: int(r[k])
                for k in ("benefit", "additional_holding", "avoided_unmet", "avoided_terminal")
            }
            for r in rows
            if r["demand_pct"] == level
        ]
        assert len(sample) == 20
        assert summarize(sample) == pytest.approx(s["groups"][level])


def test_p13_rejects_a_mismatched_trip_count():
    with pytest.raises(ValueError, match="Different schedule"):
        contrast(dict(solve=dict(trips=1), buffered=dict(trips=2)))


def test_p13_no_shortage_savings_no_break_even():
    sample = dict(benefit=-5, additional_holding=5, avoided_unmet=0, avoided_terminal=0)
    assert summarize([sample, sample])["break_even"] is None
