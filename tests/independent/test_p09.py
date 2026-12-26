"""Discrete-event chronology, hidden rework and a staffing enumeration."""
from itertools import product
from copy import deepcopy

import pytest

from .checks import persisted, plain, config


def job(i=4, category=0, minutes=20, release=0, due=24):
    return dict(id=i, skill=category, minutes=minutes, release=release, due=due)


@pytest.mark.parametrize("delay,shift", [(-10, 0), (10, -1), (10, 2)])
def test_invalid_schedule_cannot_move_backwards(delay, shift):
    from projects.P09.queueing import simulate
    d = {"staff": [3], "rework_delay": delay, "jobs": [job()]}
    with pytest.raises(ValueError):
        simulate(d, [shift], "fifo", lambda _: True)


def test_wait_rework_conservation_and_shift_end():
    from projects.P09.queueing import simulate
    d = {"staff": [3], "rework_delay": 3, "jobs": [
        job(11, 2, 15, 0, 46), job(12, 1, 15, 1, 30),
        job(13, 0, 17, 343, 360), job(14, 0, 1, 359, 360)]}
    result = simulate(d, [0], "edf", lambda i: i == 11)
    expected = [(11, 0, 0, 0, 15), (12, 0, 1, 15, 30),
                (11, 1, 18, 30, 38), (13, 0, 343, 343, 360)]
    assert [(r["id"], r["attempt"], r["ready"], r["start"], r["end"])
            for r in result["rows"]] == expected
    assert result["queue"] == [14]
    assert result["on_time"] == 3
    assert result["rework"] == [11]


def test_dispatch_cannot_see_future_jobs_or_repairs():
    from projects.P09.queueing import simulate
    early = {"staff": [0], "rework_delay": 0, "jobs": [job()]}
    later = dict(early, jobs=early["jobs"] + [job(0, 0, 4, 1, 5)])
    for rule in ("fifo", "edf", "slack"):
        original = simulate(early, [0], rule)
        changed = simulate(later, [0], rule, lambda i: i == 4)
        assert original["rows"][0] == changed["rows"][0]
        # A repair after skill 0 requires skill 1 and cannot be served here.
        assert changed["queue"] == [4] and changed["on_time"] == 0


def covered_minutes(staff, shifts, history):
    total = 0.
    for hour in range(10):
        remaining = [history[skill][hour] for skill in range(3)]
        flexible = 0
        for person, shift in zip(staff, shifts):
            if not 4 * shift <= hour < 4 * shift + 6:
                continue
            if person == 3:
                flexible += 60
                continue
            served = min(remaining[person], 60.)
            remaining[person] -= served
            total += served
        total += min(sum(remaining), flexible)
    return total


def test_shift_lp_against_all_early_late_rosters():
    from random import Random
    from projects.P09 import model
    rng = Random(113)
    for n in range(1, 8):
        staff = [rng.choice([0, 1, 2, 3]) for _ in range(n)]
        history = [[rng.random()*112 for _ in range(10)] for _ in range(3)]
        expected = max(covered_minutes(staff, proposal, history)
                       for proposal in product([0, 1], repeat=n))
        result, status, value = model.optimize_shifts(staff, history, 2.)
        assert status == "OPTIMAL"
        assert covered_minutes(staff, result, history) == pytest.approx(expected)
        assert value == pytest.approx(expected)
        _, status, _ = model.optimize_shifts(staff, history, 0)
        assert status == "TIME_LIMIT_FEASIBLE"


def test_arrival_distribution_does_not_inform_roster(tmp_path):
    from projects.P09 import model, audit
    from retail_lab.world import make_world
    cfg = config(model)
    a = model.generate(make_world(cfg["n"], 192)[0], cfg)
    b = model.generate(make_world(cfg["n"], 844)[0], {**cfg, "peak_shift": 2})
    assert a["jobs"] != b["jobs"]
    assert a["history"] == b["history"]
    plan = model.solve(a, cfg)
    assert plan["shifts"] == model.solve(b, cfg)["shifts"]
    assert not audit.check(plain(a), plain(plan), cfg)
    assert plan["rows"]
    first = plan["rows"][0]
    altered = deepcopy(plan)
    altered["rows"][0].update(start=first["ready"] - 1)
    forged = persisted(tmp_path, "scheduled_before_arrival.json", altered)
    assert audit.check(plain(a), forged, cfg)


def test_revealed_rework_can_change_the_score_but_not_committed_shifts():
    from projects.P09 import model
    # One expert can serve the first step but cannot perform its skill-1 repair.
    d = dict(staff=[0], rework_delay=6, jobs=[job()], long_wait=120,
             history=[[60., *([0.]*9)], [0.]*10, [0.]*10], rework_pct=50)
    d["jobs"][0]["id"] = 0
    plan = model.solve(d, {})
    locked = deepcopy(plan)
    assert plan["shifts"] == [0] and plan["objective"] == 1
    completed = model.evaluate(d, plan, {"u": [.65]}, {})
    delayed = model.evaluate(d, plan, {"u": [.15]}, {})
    assert completed["kpi"] == 1 and delayed["kpi"] == 0
    assert completed["trace_violations"] == delayed["trace_violations"] == 0
    assert plan == locked


def test_audit_rejects_mislabeled_dispatch_policy(tmp_path):
    from projects.P09 import audit
    data = {"staff": [0], "rework_delay": 8, "long_wait": 120,
            "jobs": [job(0, 0, 20, 0, 60), job(1, 0, 10, 0, 15)]}
    earliest_due = {"rows": [
        dict(id=1, staff=0, attempt=0, ready=0, start=0, end=10),
        dict(id=0, staff=0, attempt=0, ready=0, start=10, end=30)],
        "objective": 2, "shifts": [0], "queue": [], "status": "FEASIBLE", "strategy": "edf"}
    assert audit.check(data, earliest_due, {}) == []
    # For simultaneous arrivals FIFO resolves ties by id. A purported FIFO
    # schedule achieving 2 here is inconsistent with the declared policy.
    fake = persisted(tmp_path, "mislabeled_fifo.json", dict(earliest_due, strategy="fifo"))
    assert audit.check(data, fake, {})
