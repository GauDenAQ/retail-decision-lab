"""Chronology, conservation, skill, deadline and shift-planning regression tests."""

import itertools
import json
from copy import deepcopy

import pytest

from retail_lab.world import make_world

from . import audit, model
from .queueing import simulate


def _case():
    return dict(
        staff=[3],
        rework_delay=10,
        long_wait=30,
        jobs=[
            dict(id=0, release=0, minutes=20, skill=0, due=60),
            dict(id=1, release=0, minutes=10, skill=1, due=15),
        ],
    )


def test_deadline_and_new_arrival():
    d = _case()
    first = simulate(d, [0], "fifo")
    fast = simulate(d, [0], "edf")
    assert first["on_time"] == 1
    assert fast["on_time"] == 2
    d["jobs"][1]["release"] = 1
    trace = simulate(d, [0], "edf")
    assert trace["on_time"] == 1 and trace["rows"][0]["id"] == 0
    d["jobs"][1]["due"] = 30
    assert simulate(d, [0], "edf")["on_time"] == 2


def test_same_minute_rework_rejoins_once():
    d = _case()
    d["rework_delay"] = 0
    trace = simulate(d, [0], "edf", lambda i: True)
    errors, stats = audit.replay(d, [0], trace["rows"], trace["queue"], trace["rework"])
    assert not errors
    assert trace["on_time"] == stats["kpi"]
    assert stats["repeat_done"] == stats["repeat_required"] == 2
    assert stats["completed"] == 2
    assert stats["backlog"] == 0


@pytest.mark.parametrize(
    "key,value",
    [("minutes", 0), ("minutes", 3.2), ("skill", -1), ("skill", 3), ("release", -1), ("due", -1)],
)
def test_invalid_service(key, value):
    d = _case()
    d["jobs"][0][key] = value
    with pytest.raises(ValueError):
        simulate(d, [0], "edf")


def test_no_negative_delay_or_invalid_schedule():
    d = _case()
    with pytest.raises(ValueError):
        simulate(dict(d, rework_delay=-10), [0], "fifo", lambda i: True)
    for invalid in ([-1], [2], [True], [0.0], []):
        with pytest.raises(ValueError):
            simulate(d, invalid, "fifo")
    with pytest.raises(ValueError):
        simulate(dict(d, staff=[4]), [0], "fifo")


def test_uniform_roster_by_enumeration():
    history = [[15, 30, 30, 60, 60, 30, 90, 60, 120, 30], [0] * 10, [0] * 10]
    for count in range(1, 5):

        def covered(assignment):
            return sum(
                min(demand, 60 * sum(240 * s <= h * 60 < 240 * s + 360 for s in assignment))
                for h, demand in enumerate(history[0])
            )

        best = max(map(covered, itertools.product([0, 1], repeat=count)))
        shifts, status, value = model.optimize_shifts([0] * count, history, 1.0)
        assert status == "OPTIMAL" and value == covered(shifts) == best


def test_overlapping_work_forgery(tmp_path):
    d = _case()
    answer = model._forecast(d, [0], "edf")
    assert not audit.check(d, answer, {})
    forged = deepcopy(answer)
    forged["rows"][1].update(start=5, end=25)
    path = tmp_path / "trace.json"
    path.write_text(json.dumps(forged), encoding="utf8")
    assert "worker overlap" in audit.check(d, json.loads(path.read_text(encoding="utf8")), {})


def test_no_workers_and_zero_arrivals():
    for n in (0, 30):
        w, t = make_world(n, 62)
        d = model.generate(w, {"staff_per_100": 0})
        plan = model.solve(d, {})
        stats = model.evaluate(d, plan, t, {})
        assert stats["backlog"] == n and stats["completed"] == 0
        assert stats["p95_wait_min"] is None if not n else stats["p95_wait_min"] >= 0
