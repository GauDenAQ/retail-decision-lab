"""Bridge tests for the original scheduler panels and the independent post-solve review.

The test links schedules by content. It never creates new inputs, invokes a planner,
or treats recovery of a saved solution as an extra development case.
"""

from collections import Counter
from copy import deepcopy
import csv
import json
import re
from statistics import median

import pytest

from quality.certificate_review.contract import stamp
from quality.certificate_review.metrics import additional, original
from quality.certificate_review.panel import (
    FOLLOW, HOME, PANEL, QUICK, cases, decode, pinned,
)

from . import HERE, MAIN, NOTICE, ROOT, UNIT
from .report import CSV, SUMMARY


def read(path):
    return json.loads(path.read_bytes())


def count_signs(deltas):
    return tuple(sum(f(x) for x in deltas) for f in (
        lambda v: v > 0, lambda v: v == 0, lambda v: v < 0
    ))


@pytest.fixture(scope="module")
def comparison():
    with CSV.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_distinct_research_questions():
    first = read(ROOT / "research/scheduling/development.json")["rows"]
    second = read(ROOT / "research/portfolio_solver/development_isolated.json")["rows"][:30]
    assert len(first) == len(second) == 30
    assert count_signs([r["v1"]["score"] - r["v0"]["score"] for r in first]) == (6, 23, 1)
    assert sum(median(r["v1"]["seconds"]) < median(r["v0"]["seconds"]) for r in first) == 28
    assert min(r["v1"]["score"] - r["v0"]["score"] for r in first) == -160
    assert count_signs([r["guard"]["score"] - r["v0"]["score"] for r in second]) == (3, 27, 0)
    assert sum(r["seconds"]["guard"] < r["seconds"]["v0"] for r in second) == 21
    assert sum(r["guard"]["v0_called"] for r in second) == 6
    assert max(r["guard"]["score"] - r["v0"]["score"] for r in second) == 2
    assert not {r["input_sha256"] for r in first} & {r["input_sha256"] for r in second}


def test_known_optima_and_operational_heads(comparison):
    summary = read(SUMMARY)
    assert len(comparison) == len({r["problem_sha256"] for r in comparison}) == 63
    assert summary["history"]["unique"] == 142 and summary["history"]["raw"] == 144
    assert Counter(r["exact_source"] for r in comparison) == dict(
        control=28, mixed_tree=5, residual=6, v3_bound=24)
    assert Counter(r["proof_v3"] for r in comparison) == dict(portfolio=25, separation=22, open=16)
    assert all(r["notice"] == NOTICE and r["unit"] == UNIT for r in comparison)
    for tag, expected, speeds, effect in (
        ("campaign", [26, 28, 28, 28], [34.136287, 45.574078, 70.404322], (0, 30, 0)),
        ("constructed", [11, 10, 12, 33], [1.263094, 6.910791, 18.344054], (21, 12, 0)),
    ):
        sample = [r for r in comparison if r["panel"] == tag]
        for i, hits in enumerate(expected):
            assert sum(r[f"score_v{i}"] == r["exact_score"] for r in sample) == hits
            for r in sample:
                assert int(r[f"score_v{i}"]) <= int(r["exact_score"]) <= int(r[f"ceiling_v{i}"])
                assert r[f"status_v{i}"] == "FEASIBLE"
        for i, time in zip((0, 2, 3), speeds, strict=True):
            assert sum(float(r[f"seconds_v{i}"]) for r in sample) == pytest.approx(time, abs=1e-6)
        assert count_signs([int(r["score_v3"]) - int(r["score_v2"]) for r in sample]) == effect
    campaigns = comparison[:30]
    assert all(float(r["seconds_v3"]) > float(r["seconds_v2"]) for r in campaigns)
    changed = [(r["seed"], r["case"], int(r["score_v3"])-int(r["score_v0"])) for r in campaigns
               if r["score_v3"] != r["score_v0"]]
    assert changed == [("7502", "initial", 1), ("7505", "initial", 1)]
    phone, = [r for r in comparison if r["case"] == "phone"]
    assert int(phone["score_v3"]) - int(phone["score_v2"]) == 4_874_999


def join(csv_row, source, proof, reviewed):
    """Equal objective values are insufficient to equate two submitted schedules."""
    assert csv_row["problem_sha256"] == source["problem_sha256"] == proof["problem_sha256"] == reviewed["digest"]
    keys = (source["profile"], source["seed"], source["case"])
    assert keys == (reviewed["profile"], reviewed["seed"], reviewed["phase"])
    assert keys == (proof["profile"], proof["seed"], proof["phase"])
    assert keys == (csv_row["profile"], int(csv_row["seed"]), csv_row["case"])
    for name, column in (("n", "clients"), ("offers", "offers"), ("staff", "staff")):
        assert source[name] == proof[name] == int(csv_row[column])
    exact = int(csv_row["exact_score"])
    for m in ("v0", "v3"):
        plan, entry = source[m], proof[m]
        assert plan["plan_sha256"] == entry["schedule_sha256"]
        result = entry["summary"]
        assert result["original_score"] == reviewed[m]["original"] == plan["score"]
        assert result["original_score"] == int(csv_row["score_" + m])
        assert result["original_upper"] == plan["ceiling"] == int(csv_row["ceiling_" + m])
        assert result["best_score"] == reviewed[m]["lower"] == exact
        assert result["upper"] == reviewed[m]["upper"] >= exact
        assert result["affected"] == reviewed[m]["affected"]
        assert result["row_edits"] == reviewed[m]["changed_rows"]
    assert (csv_row["changed_clients"] != "") == (csv_row["proof_v3"] == "open")
    if csv_row["changed_clients"]:
        assert int(csv_row["changed_clients"]) == reviewed["v3"]["affected"]


def test_certificate_ownership_and_distinct_open_cases(comparison):
    table = pinned(HOME / "results.json")
    primary = original(table)
    reviewed = read(ROOT / "quality/certificate_review/review.json")
    assert primary["all"] == reviewed["primary"]
    assert reviewed["archive_sha256"] == PANEL
    assert reviewed["disclaimer"] == NOTICE and reviewed["unit"] == UNIT
    cases3 = read(MAIN)["rows"][:30]
    status = Counter()
    for row, source, (proof, _, pair), report in zip(
        comparison[:30], cases3, cases(table), reviewed["checks"], strict=True
    ):
        join(row, source, proof, report)
        for m in ("v0", "v3"):
            assert stamp(pair[m]["original"]) == source[m]["plan_sha256"]
        status[row["proof_v3"], proof["v3"]["summary"]["certified_best"]] += 1
    assert status == {("portfolio", True): 22, ("portfolio", False): 2, ("open", True): 6}


def test_four_modes_do_not_create_more_schedules(comparison):
    data = pinned(FOLLOW / "timings.json")
    baseline = pinned(HOME / "results.json")
    reviewed = read(ROOT / "quality/certificate_review/review.json")["followup"]
    assert data["primary_sha256"] == PANEL
    assert reviewed["archive_sha256"] == data["proofs_sha256"] == QUICK
    summary, split = additional(data)
    assert summary["all"] == reviewed["methods"]
    assert split == reviewed["sensitivity"]
    assert split["all"]["faster"] == 32 and split["all"]["n"] == 60
    assert split["previously_closed"]["n"] == 56 and split["previously_closed"]["saved_s"] < 0
    assert split["standard"]["faster"] == 8 and split["standard"]["slower"] == 12
    assert [summary["all"][key]["certified"] for key in (
        "ordinary", "screen0", "screen1", "screen30"
    )] == [56, 39, 53, 60]
    routes = ["ordinary", "screen0", "screen1", "screen30"]
    linked = set()
    for i, (row, saved) in enumerate(zip(
        data["rows"], decode(FOLLOW / "quick.jsonl.gz", QUICK), strict=True
    )):
        case, j = divmod(i, 2)
        ref = baseline["rows"][case]
        csv_row = comparison[case]
        m = ("v0", "v3")[j]
        assert row["planner"] == m
        for k in ("profile", "seed", "phase"):
            assert row[k] == ref[k]
        assert row["order"] == routes[i % 4:] + routes[:i % 4]
        assert row["schedule_sha256"] == ref[m]["schedule_sha256"]
        assert row["modes"]["ordinary"]["hash"] == ref[m]["certificate_sha256"]
        assert set(saved) == set(row["modes"]) == set(routes)
        for label, claim in saved.items():
            assert stamp(claim) == row["modes"][label]["hash"]
            assert stamp(claim["original"]) == row["schedule_sha256"]
            assert claim["problem_sha256"] == csv_row["problem_sha256"]
            linked.add((m, claim["problem_sha256"]))
            lo, hi = row["modes"][label]["score"], row["modes"][label]["upper"]
            assert lo <= int(csv_row["exact_score"]) <= hi
            if label == "screen30":
                assert lo == hi
    assert len(linked) == 60


@pytest.mark.parametrize("kind", [
    "wrong_schedule", "swap_case", "fake_optimum", "wrong_ceiling",
    "wrong_staff", "wrong_phase", "wrong_delta", "wrong_score",
])
def test_cross_panel_mutations(comparison, kind):
    source = read(MAIN)["rows"][0]
    proof = pinned(HOME / "results.json")["rows"][0]
    result = read(ROOT / "quality/certificate_review/review.json")["checks"][0]
    row = deepcopy(comparison[0])
    join(row, source, proof, result)
    if kind == "wrong_schedule":
        proof["v3"]["schedule_sha256"] = proof["v0"]["schedule_sha256"]
    elif kind == "swap_case":
        source["problem_sha256"] = comparison[1]["problem_sha256"]
    elif kind == "fake_optimum":
        row["exact_score"] = str(int(row["exact_score"]) + 1)
    elif kind == "wrong_ceiling":
        proof["v0"]["summary"]["original_upper"] += 1
    elif kind == "wrong_staff":
        proof["staff"] = 99
    elif kind == "wrong_phase":
        row["case"] = "combined"
    elif kind == "wrong_delta":
        row["changed_clients"] = "0"  # no comparison made; absence and zero differ
    else:
        row["score_v3"] = str(int(row["score_v3"]) + 1)
    with pytest.raises(AssertionError):
        join(row, source, proof, result)


def test_public_guide_links():
    for path in (HERE / "VERIFY.md", ROOT / "research/scheduling/INDEX.md"):
        text = path.read_text(encoding="utf-8")
        assert NOTICE in text
        links = re.findall(r"\]\(([^)]+)\)", text)
        assert links
        for link in links:
            dest = (path.parent / link.split("#")[0]).resolve()
            assert dest.is_relative_to(ROOT) and dest.exists(), link
