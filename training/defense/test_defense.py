"""Cross-check the hand calculations against the relevant production functions.

Each exercise is a small teaching instance. Tests only call the documented subset
of each implementation. No model fitting or simulation on the evaluation seeds.
"""

from __future__ import annotations

from fractions import Fraction as F
import re

import numpy as np
import pytest

from training.defense import proofs
from training.defense.__main__ import main
from training.defense.manual import CASES, HERE, REVEAL, check, inputs, matrix, results, sections


@pytest.mark.parametrize("case", CASES)
def test_published_answers(case):
    assert len(check(case)) >= 3


def test_guide_links_and_question_mode(capsys):
    for name in ("questions.md", "reveal.md", "answers.md", "README.md"):
        body = (HERE / name).read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", body):
            file, _, anchor = target.partition("#")
            path = (HERE / file).resolve()
            assert path.is_relative_to(HERE.parents[1]) and path.is_file(), target
            if anchor:
                assert anchor.upper() in sections(file)
    for code in CASES:
        assert main(["--case", code, "--ask"]) == 0
        prompt = capsys.readouterr().out
        assert sections("questions.md")[code] in prompt
        assert sections("answers.md")[code] not in prompt
        assert "Lãi chấm M" not in prompt
        if code in REVEAL:
            assert sections("reveal.md")[code] not in prompt
            assert main(["--case", code, "--reveal"]) == 0
            assert sections("reveal.md")[code] in capsys.readouterr().out
    assert main([]) == 0
    assert "62 kết quả của 12 bài" in capsys.readouterr().out


def test_asking_a_question_does_not_even_open_the_reveal_file(monkeypatch, capsys):
    from training.defense import __main__ as cli

    def public_only(filename):
        assert filename == "questions.md"
        return sections(filename)

    monkeypatch.setattr(cli, "sections", public_only)
    for case in REVEAL:
        assert cli.main(["--case", case, "--ask"]) == 0
        text = capsys.readouterr().out
        if case == "P09":
            assert "350" not in text and "| B |" not in text


def test_reject_unknown_stage_and_inconsistent_answer(monkeypatch, capsys):
    from training.defense import __main__ as cli

    with pytest.raises(SystemExit) as misuse:
        cli.main(["--case", "P05", "--reveal"])
    assert misuse.value.code == 2
    page = _EditedPages("answers.md", "Điểm gốc = 3", "Điểm gốc = 5")
    monkeypatch.setattr(cli, "check", lambda code: check(code, page))
    assert cli.main(["--case", "P08", "--answer"]) == 1
    output = capsys.readouterr()
    assert sections("answers.md")["P08"] not in output.out
    assert "Điểm gốc = 3" in output.err


class _EditedPages:
    def __init__(self, page, old, new):
        self.page = page
        self.old = old
        self.new = new

    def __truediv__(self, name):
        return self if name == self.page else HERE / name

    def read_text(self, encoding):
        text = (HERE / self.page).read_text(encoding=encoding)
        assert self.old in text
        return text.replace(self.old, self.new, 1)


@pytest.mark.parametrize("code, page, old, new", [
    ("P05", "questions.md", "| 20 | 70 | 30 |", "| 20 | 70 | 31 |"),
    ("P06", "questions.md", "| B | 2000399 |", "| A | 2000399 |"),
    ("P09", "reveal.md", "| 350 | 5 |", "| 350 | 4 |"),
    ("P10", "reveal.md", "| 70 | 74 | 70 |", "| 70 | 75 | 70 |"),
    ("P12", "answers.md", "119/7200", "1/60"),
    ("P13", "reveal.md", "| D1 | 4 |", "| D1 | 3 |"),
    ("P16", "answers.md", "B đi trước = 45", "B đi trước = 54"),
])
def test_reject_edited_table_or_answer(code, page, old, new):
    with pytest.raises(ValueError):
        check(code, _EditedPages(page, old, new))


def test_p05_one_slot_with_and_without_reach():
    from projects.P05 import model

    rows = inputs("P05")
    expected = results("P05")
    for convert, client, metric in [(False, 0, "A có điều kiện"), (True, 1, "B lúc chốt")]:
        cases = []
        for i, (age, wait, before, after, pending) in enumerate(rows.values()):
            reachable = pending / 100 if convert else 1
            # Assume all previously completed cases count as final successes.
            def population(p):
                return 1 - reachable + reachable * p / 100
            action = dict(channel="chat", minutes=3, wait=wait, cost=3.9, after=population(after))
            cases.append(dict(id=i, stage=3, p=[1, 1, 1, population(before)], prefix=[0, 1, 2],
                              age=age, consent=True, digital=0.8, recent=0, actions=[action]))
        choice = model.solve(dict(cases=cases, budget=3, expiry=72), {})
        assert [row["id"] for row in choice["rows"]] == [client]
        assert choice["objective"] == pytest.approx(float(expected[metric]))


def test_p06_pay_each_card_then_sum():
    from projects.P06.model import cashback_vnd

    actual = [cashback_vnd(g, r, 1_000_000, 50, 15_000) for g, r in inputs("P06").values()]
    assert actual == [0, 10_000, 0]
    assert sum(actual) == results("P06")["Theo thẻ"]


def test_p07_whole_jobs_and_relaxation():
    from projects.P07 import model

    jobs = [
        dict(id=i, region=0, skill=0, minutes=m, value=v, previous=p, switch=fee)
        for i, (m, v, p, fee) in enumerate(inputs("P07").values())
    ]
    expected = results("P07")
    for minutes, price, metric in [
        (37, 0, "Việc nguyên"), (39, 40, "Gói hai phút"), (40, 80, "Gói ba phút")
    ]:
        staff = [dict(region=j, skills=[0], minutes=minutes) for j in range(2)]
        data = model.from_jobs(jobs, staff)
        solved = model.solve(data, {})
        assert solved["objective"] - price == expected[metric]
        assert all(row["staff"] == 0 for row in solved["rows"])
        if minutes == 37:
            relaxed = model.solve(data, {"integer_edges": 0})
            assert relaxed["bound"] == expected["Cận chia nhỏ"]
            assert relaxed["objective"] < relaxed["bound"]


def test_p08_alignment_changes_risk_at_equal_marginals():
    from projects.P08.model import performance

    base = np.array(list(inputs("P08").values())) / 100
    settings = dict(fund=100, fee=2, alpha=0.5, penalty=0.5, loss_limit=0.1)
    data = dict(old=[1, 0], pre=[0.1, 0.1], settings=settings)
    bad = np.sort(base, axis=0)
    assert np.allclose(base.mean(axis=0), bad.mean(axis=0))
    expected = results("P08")
    for matrix_, weights, metric in [
        (base, [1, 0], "Giữ X"),
        (base, [0.5, 0.5], "Điểm gốc"),
        (bad, [0.5, 0.5], "Điểm ghép sai"),
    ]:
        stats = performance(data, np.asarray(weights), matrix_)
        assert stats["kpi"] == pytest.approx(float(expected[metric]))


@pytest.mark.parametrize("shortened", [False, True])
def test_p09_trigger_at_first_completion(shortened):
    from projects.P09.queueing import simulate

    jobs = [dict(id=i, skill=s, release=r, minutes=m, due=d)
            for i, (s, r, m, d) in enumerate(inputs("P09").values())]
    jobs[1]["minutes"] -= int(shortened)
    data = dict(staff=[0, 1], jobs=jobs, rework_delay=12)
    nominal = simulate(data, [0, 0], "fifo")
    actual = simulate(data, [0, 0], "fifo", lambda i: i == 0)
    assert actual["rows"][:2] == nominal["rows"]
    expected = results("P09")
    assert actual["on_time"] == expected["Khi rút một phút" if shortened else "Đúng hạn"]
    assert actual["queue"] == ([] if shortened else [0])
    if shortened:
        assert actual["rows"][-1] == dict(id=0, attempt=1, staff=1, ready=353, start=354, end=360)


def test_p10_score_locked_policies_and_expected_brier():
    from projects.P10 import model

    raw = inputs("P10")
    plans = []
    models = []
    for offset in (0, 3):
        forecasts = {k: v[offset:offset + 3] for k, v in raw.items()}
        plans.append(proofs.lock(forecasts))
        models.append(forecasts)
        data = dict(id=[0, 1], prediction=np.array(list(forecasts.values())) / 100,
                    activity=[0.3] * 2, previous=[0.6] * 2, spend=[30 / 0.009] * 2,
                    recent=[0] * 2, consent=[True] * 2)
        chosen = model.solve(data, dict(unit_cost=6, budget_per_profile=3))
        net, customer, action = plans[-1]
        assert chosen["objective"] == pytest.approx(net)
        assert chosen["rows"] == [dict(id=ord(customer) - ord("A"), arm=action, day=1)]
    assert plans == [(2, "A", 1), (4, "B", 1)]
    # Only now open the box. Explicitly sum over the two possible Bernoulli outcomes.
    realized = matrix(sections("reveal.md")["P10"], "A B", 3)
    expected = results("P10")

    def brier(predictions):
        error = F(0)
        for name, cells in predictions.items():
            for pred, true in zip(cells, realized[name], strict=True):
                q, p = F(pred, 100), F(true, 100)
                error += p * (1 - q)**2 + (1 - p) * q**2
        return error / 6

    for letter, forecasts in zip(("M", "N"), models):
        assert brier(forecasts) - brier(realized) == expected["Brier tăng " + letter]
    assert brier(models[0]) < brier(models[1])
    assert expected["Lãi chấm M"] < 0 < expected["Lãi chấm N"]


def test_p11_best_upper_bound_not_revenue():
    from projects.P11 import model

    expected = results("P11")
    values = np.full((2, 6), -1.0)
    column = model.OFFERS.index((2, 15))
    for i, (qty, revenue) in enumerate(inputs("P11").values()):
        assert model.UNITS[column] == qty
        values[i, column] = revenue - 15 * qty
    chosen, upper = model._dual(values, np.ones(2, dtype=bool), 3)
    assert chosen == {0: column}
    assert values[0, column] == expected["Lãi khả thi"]
    # The project locates the price by 25 bisections. Its interval is <= 5 / 2**25.
    assert expected["Cận trên"] <= upper <= expected["Cận trên"] + 3 * 5 / 2**25


def test_p12_screen_on_total_commitment():
    from projects.P12 import design

    rounds, n, per_day, unit, fixed, budget = inputs("P12")["G"]
    expected = results("P12")
    data = dict(effect=[0.0], sd=[4.0], traffic=[7 * per_day], capacity=[per_day],
                unit_cost=[unit], day_cost=[fixed])
    for limit in (budget, budget + 1):
        options = [p for p in design.candidates(data, {"budget_k": limit}, 0)
                   if p.looks == rounds and p.blocks * design.BATCH == n * rounds]
        if limit == budget:
            assert not options
        else:
            assert len(options) == 1
            assert options[0].cost == expected["Cam kết"]
            assert options[0].value == pytest.approx(-expected["Chi kỳ vọng"])
    assert expected["Báo thắng sai"] == F(1, 120) * (1 + F(59, 60))


def test_p13_actual_stock_book_for_fixed_schedule():
    from projects.P13 import model

    expected = results("P13")
    forecast = [[d[0] for d in inputs("P13").values()]]
    for fee in (7, 9):
        data = model.from_forecast(forecast, [0], [4], 1, trip_cost=fee, holding=2,
                                   penalty=5, terminal=[3])
        plan = model.solve(data, {})
        if fee == 7:
            assert plan["rows"] == [dict(id=0, day=1, target=3)]
            assert -plan["objective"] == expected["Chi dự báo"]
            picked = model.replay(data, plan, [[0, 4]])
            assert picked["shortage_bundles"] == expected["Thiếu phục vụ"]
            assert picked["terminal_shortfall_bundles"] == expected["Hụt cuối kỳ"]
            assert -picked["kpi"] == expected["Chi chấm"]
        else:
            assert plan["rows"] == []


def test_p14_one_metre_changes_admissible_edges():
    from projects.P14 import model

    people = [dict(id=i, remote=bool(far), prob=0.75, x=x, y=0)
              for i, (x, far) in enumerate(inputs("P14").values())]
    expected = results("P14")
    for x in (71, 70):
        sites = [dict(id=0, capacity=1, x=0, y=0), dict(id=1, capacity=3, x=x, y=0)]
        solution = model.solve(dict(people=people, sites=sites),
                               dict(open_count=2, radius_m=40, remote_pct=50))
        if x == 71:
            assert solution["status"] == "INFEASIBLE" and solution["objective"] is None
        else:
            assert len(solution["rows"]) == expected["Chỗ ở 70"]
            assert solution["metres"] == expected["Tổng mét"]


def test_p15_preserve_paths_instead_of_individual_marginals():
    from projects.P15 import model

    base = np.array(list(inputs("P15").values()))
    for paths, count in ((base, 0), (np.sort(base, axis=0), 2)):
        account = dict(id=0, consent=True, recent=0, balance=[5] * 13, plan=[[0] * 7] * 13,
                       residual=[None] * 8 + [list(map(int, r)) + [0] * 5 for r in paths],
                       known=[1] * 8 + [-21, -14, -7, 0], scale=1)
        stats = model.signals([account])
        assert stats["total"][0, -1] == 4
        assert stats["hits"][0, -1] == count
        flag = bool(model.flags(stats, {}, "quantile", 50)[0, -1])
        assert flag == (count == 2)


@pytest.mark.parametrize("extra", [0, 3])
def test_p16_independent_schedules_against_integer_program(extra):
    from projects.P16 import model

    rows = inputs("P16")
    caps = [[8, 3, 3], [8, 3, 3 + extra], [8, 3, 3]]
    projects = [
        dict(id=0, requires=[], phases=[list(rows[k][:3]) for k in ("A1", "A2")],
             benefit=rows["A1"][-1]),
        dict(id=1, requires=[], phases=[list(rows["B1"][:3])], benefit=rows["B1"][-1]),
    ]
    result = model.solve(dict(projects=projects, horizon=6, caps=caps), {})
    score, a, b = max(proofs.schedules(rows, extra), key=lambda x: x[0])
    assert result["status"] == "OPTIMAL"
    assert {row["id"]: row["start"] for row in result["rows"]} == {0: a, 1: b}
    assert result["objective"] == score == (48 if extra else 45)
