"""Search by precedence order on small portfolios, independently of solver columns."""
from copy import deepcopy
from random import Random

import pytest

from tests.extended.review import check_contract, persist


def test_blind_smoke_p16(tmp_path):
    check_contract("P16", tmp_path)


def initiative(index, parents, gain, *phases):
    return dict(id=index, requires=parents, benefit=gain, phases=list(phases))


def gate():
    # A two-phase infrastructure upgrade and a study unlock one large benefit.
    return dict(
        horizon=6,
        caps=[[8, 2, 1] for _ in range(4)],
        projects=[
            initiative(0, [], 0, [8, 2, 1], [4, 2, 1]),
            initiative(1, [], 1, [4, 1, 1]),
            initiative(2, [0, 1], 50, [8, 2, 1]),
            initiative(3, [], 10, [8, 2, 1]),
        ],
    )


def optimum(data):
    projects = sorted(data["projects"], key=lambda p: p["id"])

    def visit(index, residual, completion):
        if index == len(projects):
            return 0
        project = projects[index]
        skip = visit(index + 1, residual, completion)
        if not all(k in completion for k in project["requires"]):
            return skip
        ready = max((completion[k] for k in project["requires"]), default=0)
        phases = project["phases"]
        for start in range(ready, len(residual) + 1 - len(phases)):
            stop = start + len(phases)
            after = [row[:] for row in residual]
            for t, phase in enumerate(phases, start=start):
                after[t] = [a-b for a, b in zip(after[t], phase)]
            if any(min(row) < 0 for row in after):
                continue
            cash = [-phase[0] for phase in phases]
            cash.extend(project["benefit"] for t in range(stop, data["horizon"]))
            candidate = sum(cash) + visit(index + 1, after, {**completion, project["id"]: stop})
            skip = max(skip, candidate)
        return skip

    return visit(0, data["caps"], {})


def test_two_prerequisites_and_reversal(tmp_path):
    from projects.P16 import audit, model

    data = gate()
    roi = model.baseline(data, {})
    schedule = model.solve(data, {})
    assert roi["objective"] == 42
    assert schedule["status"] == "OPTIMAL"
    assert schedule["objective"] == optimum(data) == 81
    assert {r["id"]: r["start"] for r in schedule["rows"]} == {1: 0, 0: 1, 2: 3}
    assert not audit.check(data, schedule, {})
    # The high value in project 2 fails to materialize. Schedule is already locked.
    hidden = dict(demand=[1., .9, .3, 2.])
    a = model.evaluate(data, roi, hidden, {})
    b = model.evaluate(data, schedule, hidden, {})
    assert a["kpi"] == 92 and b["kpi"] == pytest.approx(10.5)
    assert b["delay_loss"] == pytest.approx(45) and b["spend"] == 24
    assert b["kpi"] == pytest.approx(b["benefit"] - b["spend"])
    assert model.solve(data, {})["rows"] == schedule["rows"]
    persist(tmp_path, "hidden_reversal.json", dict(roi=roi, proposal=schedule, actual=[a, b]))
    reduced = deepcopy(data)
    reduced["caps"][2][0] = reduced["caps"][3][0] = 0
    assert model.solve(reduced, {})["objective"] == optimum(reduced) == 42
    fallback = model.solve(data, {"seconds": 0})
    assert fallback["status"] == "TIME_LIMIT_FEASIBLE"
    assert fallback["objective"] <= 81 and not audit.check(data, fallback, {})


@pytest.mark.parametrize("resource", [0, 1, 2])
def test_each_quarter_capacity_and_delayed_release(resource):
    from projects.P16 import audit, model

    rng = Random(40162 + resource)
    for _ in range(10):
        projects = []
        for j in range(5):
            depends = [i for i in range(j) if rng.random() < .24]
            phases = [[rng.randrange(7), rng.randrange(5), rng.randrange(4)]
                      for phase in range(rng.randint(1, 2))]
            projects.append(initiative(j, depends, rng.randint(0, 24), *phases))
        rng.shuffle(projects)
        caps = [[rng.randrange(12), rng.randrange(7), rng.randrange(5)] for q in range(4)]
        case = dict(projects=projects, caps=caps, horizon=rng.randint(4, 7))
        first = model.solve(case, {})
        assert first["status"] == "OPTIMAL"
        assert first["objective"] == optimum(case)
        assert not audit.check(case, first, {})
        caps[rng.randrange(4)][resource] += 1
        second = model.solve(case, {})
        assert second["objective"] == optimum(case) >= first["objective"]


def test_feasible_cash_but_ineligible_start_and_double_spending(tmp_path):
    from projects.P16 import audit, model

    data = gate()
    answer = model.solve(data, {})
    # The schedule fits cash and skills, but starts the benefit before the upgrade.
    bad = dict(answer, rows=[dict(id=1, start=0), dict(id=2, start=1), dict(id=0, start=2)])
    bad.update(objective=181, bound=181)
    assert audit.check(data, persist(tmp_path, "premature_launch.json", bad), {})
    for j in range(3):
        reduced = deepcopy(data)
        reduced["caps"][1][j] -= 1
        assert audit.check(reduced, answer, {})
    for malformed in ([0, 0], [2], [3], [False], [-1], [99]):
        invalid = deepcopy(data)
        invalid["projects"][2]["requires"] = malformed
        assert audit.check(invalid, answer, {})


def test_cut_only_changes_budget_from_third_quarter():
    from projects.P16 import model
    from retail_lab.world import make_world

    first = model.generate(make_world(8, 150055)[0], {})
    cut = model.generate(make_world(8, 150055)[0], {"cut_pct": 40})
    assert cut["projects"] == first["projects"] and cut["caps"][:2] == first["caps"][:2]
    for before, after in zip(first["caps"][2:], cut["caps"][2:]):
        assert after[0] == before[0] * 60 // 100 and after[1:] == before[1:]
    assert model.solve(cut, {})["objective"] <= model.solve(first, {})["objective"]


def test_application_rejects_altered_files_p16(tmp_path):
    from tests.extended.review import check_runner
    check_runner("P16", tmp_path)


def test_release_report_recomputes_interval_and_each_delta(tmp_path, monkeypatch):
    import json
    import sys
    from extensions import runner

    # Small deterministic reporting fixture. No evaluation campaign is run here.
    pid = "P16"
    frozen = runner.version(pid)
    seeds = runner.PLAN["holdout_seeds"][:runner.PLAN["ordinary"]]
    test = dict(project=pid, code_hash=frozen, profile="standard", state="VERIFIED",
                params={}, seeds=seeds, runs=[], paired={})
    for index, seed in enumerate(seeds):
        values = dict(baseline=3, value_first=1, solve=2 * index)
        methods = {k: dict(kpi=v) for k, v in values.items()}
        meta = dict(project=pid, seed=seed, code_hash=frozen, exit_code=0, state="VERIFIED",
                    mode="holdout", profile="standard", params={})
        test["runs"].append(dict(project=pid, violations=0, delta=2 * index - 3,
                                 methods=methods, meta=meta))
    for k, base in (("baseline", 3), ("value_first", 1)):
        test["paired"][k] = runner.summarize([2 * index - base for index in range(len(seeds))])
    monkeypatch.setattr(runner, "IDS", (pid,))
    monkeypatch.setattr(runner, "version", lambda p: frozen)
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["extended.py", "report"])
    path = tmp_path / "reports" / "extended" / "P16.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(test), encoding="utf-8")
    assert runner.main() == 0
    caught = []
    for field in ["interval", "delta", "profile"]:
        changed = deepcopy(test)
        if field == "interval":
            changed["paired"]["baseline"]["ci95"] = [400., 401.]
        elif field == "delta":
            changed["runs"][0]["delta"] += 50
        else:
            changed["runs"][0]["meta"]["profile"] = "smoke"
        path.write_text(json.dumps(changed), encoding="utf-8")
        if runner.main() != 0:
            caught.append(field)
    assert caught == ["interval", "delta", "profile"]
