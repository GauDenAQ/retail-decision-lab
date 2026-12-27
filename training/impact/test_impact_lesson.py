"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from collections import Counter
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from . import NOTICE, answers, cli, data, grader


def test_hand_example_all_pairs_and_six_states():
    probs = [40, 59, 46]
    fees = [0, 4, 12]
    table = [(8, -82), (8, -82), (8, -242), (808, 558), (8, 146), (-232, -94)]
    for r, t in product(range(3), repeat=2):
        expect = Fraction(120 * (probs[r] - probs[t]), 100) - fees[r] + fees[t]
        means = [0, 0]
        for i, (a, y) in enumerate(product(range(3), range(2))):
            row = dict(R=r, T=t, arm=a, y=y, margin_k=120,
                       q_pct=[80, 20, 95], e_pct=[35, 15, 50])
            chance = Fraction(row["e_pct"][a] * (probs[a] if y else 100 - probs[a]), 10000)
            values = grader.signed(row)
            if (r, t) == (1, 2):
                assert values == table[i]
            if r == t:
                assert values == (0, 0)
            rev = grader.signed(dict(row, T=r, R=t))
            for j in range(2):
                means[j] += chance * values[j]
                assert rev[j] == -values[j]
        assert means == [expect, expect]


def test_bad_auxiliary_forecast_can_increase_variance():
    # A second six-state problem. Both estimators have mean 14 but the
    # overconfident correction increases variance by an order of magnitude.
    probabilities = (40, 10, 5)
    means, errors = [0, 0], [0, 0]
    for a, y in product(range(3), range(2)):
        row = dict(R=1, T=2, arm=a, y=y, margin_k=120,
                   q_pct=[80, 100, 100], e_pct=[35, 15, 50])
        weight = Fraction(row["e_pct"][a] * (
            probabilities[a] if y else 100 - probabilities[a]), 10000)
        for i, value in enumerate(grader.signed(row)):
            means[i] += weight * value
            errors[i] += weight * (value - 14)**2
    assert means == [14, 14] and errors == [11004, 113724]


def test_teaching_example_false_precision_changes_decision():
    case = data.make_case(42)
    right = answers.solve(case)
    wrong = answers.solve(case, "rows_as_lots")
    assert right["lots"] == wrong["lots"]
    assert right["summary"]["verdict"] == "unclear"
    assert wrong["summary"]["verdict"] == "R"
    score = grader.grade(case, wrong)
    assert score["score"] == 84 and not score["passed"]
    assert set(score["blocking"]) == {"se_k", "low_k", "high_k", "verdict"}


@pytest.mark.parametrize("seed", [0, 42, 2**31 - 1, *range(1, 13)])
def test_log_design_and_independent_scoring(seed):
    case = data.make_case(seed)
    assert data.make_case(seed) == case
    assert len(case["lots"]) == 8
    for lot in case["lots"]:
        rows = lot["rows"]
        assert sorted(r["id"] for r in rows) == list(range(1, 61))
        for group, design in (("low", [7, 3, 10]), ("high", [7, 10, 3]), ("missing", [8, 6, 6])):
            panel = [r for r in rows if r["group"] == group]
            observed = Counter(r["arm"] for r in panel)
            assert [observed[a] for a in range(3)] == design
            assert all(r["e_pct"] == [k * 5 for k in design] for r in panel)
        for k, counts in (("R", [39, 16, 5]), ("T", [41, 12, 7])):
            count = Counter(r[k] for r in rows)
            assert [count[a] for a in range(3)] == counts
        for row in rows:
            assert set(row) == {"id", "group", "margin_k", "q_pct", "e_pct", "R", "T",
                                "arm", "y", "observed"}
            assert grader.probe(row) == "ok"
    for name in answers.MODES:
        sample = answers.solve(case, name)
        result = grader.grade(case, sample)
        assert result["passed"] is (name == "correct")
        assert (result["score"] == 100) is (name == "correct")
        assert 0 <= result["score"] <= 100
        assert result["feedback"]
    assert grader.grade(case, data.blank(case))["score"] == 0


def test_randomization_does_not_change_schedules(monkeypatch):
    original = data._rng
    v = data.make_case(42)
    monkeypatch.setattr(data, "_rng", lambda s, i, name: original(
        s + (name in ("assignment", "response")), i, name))
    w = data.make_case(42)
    first = [r for lot in v["lots"] for r in lot["rows"]]
    second = [r for lot in w["lots"] for r in lot["rows"]]
    assert any(r["arm"] != t["arm"] for r, t in zip(first, second, strict=True))
    assert any(r["y"] != t["y"] for r, t in zip(first, second, strict=True))
    for row, alt in zip(first, second, strict=True):
        for k in ("R", "T", "q_pct", "margin_k", "group", "id", "e_pct"):
            assert row[k] == alt[k]


@pytest.mark.parametrize("r,t,verdict", [(1, 2, "R"), (2, 1, "T"), (2, 2, "unclear")])
def test_deterministic_interval_endpoints(r, t, verdict):
    # Analytical worksheet, not a submission to grade.
    case = data.make_case(42)
    for lot in case["lots"]:
        for row in lot["rows"]:
            row.update(R=r, T=t, arm=0, q_pct=[50, 50, 50])
    for method in (grader.expected, answers.solve):
        summary = method(case)["summary"]
        assert summary["verdict"] == verdict
        assert summary["se_k"] == 0
        assert summary["high_k"] == summary["low_k"] == 60 * (t - r) * 8


def test_modified_case_even_with_new_digest_and_submission_errors(monkeypatch):
    case = data.make_case(42)
    good = answers.solve(case)
    monkeypatch.setattr(answers, "solve", lambda *_: pytest.fail("marker read solution"))
    assert grader.grade(case, good)["score"] == 100
    change = deepcopy(case)
    change["lots"][0]["rows"][0]["observed"] = 96
    del change["case_id"]
    change["case_id"] = sha256(data.canonical(change)).hexdigest()
    assert grader.grade(change, dict(good, case_id=change["case_id"]))["score"] == 0
    for value in (None, True, {}, [], dict(good, extra=True), dict(good, case_id=""),
                  dict(good, lots=good["lots"][::-1]), dict(good, checks=[])):
        assert grader.grade(case, value)["score"] == 0
    for bad in (True, "3", float("nan"), float("inf"), 2**100):
        value = deepcopy(good)
        value["lots"][0]["ipw_k"] = bad
        assert grader.grade(case, value)["score"] == 0
    for field in ("ipw_k", "aipw_k"):
        value = deepcopy(good)
        value["lots"][2][field] += 0.0000001
        assert grader.grade(case, value)["score"] == 100
        value["lots"][2][field] += 0.00001
        result = grader.grade(case, value)
        assert result["score"] > 80 and not result["passed"] and field in result["blocking"]


def test_cli_end_to_end(capsys):
    def run(code, *args):
        assert cli.main(list(map(str, args))) == code
        result = json.loads(capsys.readouterr().out)
        assert result["disclaimer"] == NOTICE
        return result

    with TemporaryDirectory(dir=cli.HERE) as tmp:
        folder = Path(tmp) / "attempt"
        new = ("new", "--out", folder)
        for seed in ("-1", "1.0", "True", "2147483648", "123456789012"):
            run(1, *new, "--seed", seed)
        run(1, *new, "--seed=123", "--seed", 42)
        run(1, *new, "--seed", 42, "--out=" + str(folder))
        assert not folder.exists()
        run(0, *new, "--seed=42")
        assert {p.name for p in folder.iterdir()} == {
            "case.json", "submission.json", "starter.py", "DE_BAI.md", "GOI_Y.md"}
        case = folder / "case.json"
        empty = folder / "submission.json"
        answer = folder / "correct.json"
        first = case.read_bytes()
        run(1, *new, "--seed", 44)
        assert case.read_bytes() == first
        grade = ("grade", "--case", case, "--submission")
        assert run(1, *grade, empty)["score"] == 0
        run(1, "solve", "--case", case, "--out", empty)
        run(0, "solve", "--case", case, "--out", answer)
        assert run(0, *grade, answer)["score"] == 100
        run(1, *grade, empty, "--submission=" + str(answer))
        run(1, *grade, answer, "--case=" + str(case))
        assert run(0, "demo", "--case", case)["verified"]
        shadow = folder / "answers.py"
        shadow.write_text("raise RuntimeError('never import this')", encoding="utf-8")
        run(1, *grade, shadow)
        bad = folder / "invalid.json"
        for raw in (shadow.read_bytes(), b"[]", b"{}" * 20000, b'{"x":NaN}', b'{"x":1e999}',
                    b'{"x":1,"x":2}', b"\xff", b"[" * 2000, b'{"case_id":0,' + answer.read_bytes()[1:]):
            bad.write_bytes(raw)
            assert run(1, *grade, bad)["score"] == 0
        run(1, "solve", "--case", bad, "--out", folder / "invalid-answer.json")
        assert not (folder / "invalid-answer.json").exists()
        assert run(0, *grade, answer)["passed"]
        assert case.read_bytes() == first
