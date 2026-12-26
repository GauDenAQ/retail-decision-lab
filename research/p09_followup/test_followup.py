"""Counterexamples for both priority rules plus an independent trace check."""

from copy import deepcopy

import pytest

from . import run, trace


def fixture(rows: list) -> dict:
    jobs = [
        dict(id=i, skill=0, release=r, minutes=m, due=d) for i, (r, m, d) in enumerate(rows)
    ]
    return dict(jobs=jobs, staff=[0], rework_delay=12, long_wait=120, rework_pct=0)


@pytest.mark.parametrize(
    "jobs,edf,slack",
    [
        ([(0, 10, 12), (0, 10, 22), (0, 40, 40)], 2, 1),
        ([(0, 10, 60), (0, 30, 70), (20, 10, 40)], 2, 3),
    ],
)
def test_no_rule_dominates(jobs, edf, slack):
    data = fixture(jobs)
    for rule, expected in (("edf", edf), ("slack", slack)):
        metrics, ids = run.evaluate(data, [0], rule, {"u": [0.9] * 3})
        assert metrics["on_time"] == len(ids) == expected


def test_observe_rework_at_completion_only():
    d = fixture([(0, 10, 29), (0, 10, 20)])
    d.update(staff=[3], rework_delay=0)
    actual = run.queueing.simulate(d, [0], "edf", lambda i: i == 0)
    assert trace.verified(d, [0], "edf", lambda i: i == 0, actual) == {0, 1}
    assert actual["rows"][-1]["ready"] == 20
    damaged = deepcopy(actual)
    damaged["rows"][-1]["ready"] = 19
    with pytest.raises(ValueError, match="minute replay"):
        trace.verified(d, [0], "edf", lambda i: i == 0, damaged)


def test_order_and_deadline_enforced():
    d = fixture([(0, 10, 12), (0, 10, 22), (0, 40, 40)])
    outcome = run.queueing.simulate(d, [0], "edf")
    with pytest.raises(ValueError, match="minute replay"):
        trace.verified(d, [0], "slack", lambda i: False, outcome)
    outcome["on_time"] += 1
    with pytest.raises(ValueError):
        trace.verified(d, [0], "edf", lambda i: False, outcome)


def test_attribution_and_interaction():
    y = dict(fixed_fifo=10, fixed_edf=14, fixed_slack=8,
             roster_fifo=13, roster_edf=19, roster_slack=18)
    effects = run.decomposition(y)
    assert effects["schedule_edf"] == 5 and effects["schedule_fifo"] == 3
    assert effects["interaction_edf"] == 2 and effects["interaction_slack_edf"] == 5
    assert effects["roster_share_edf"] == 4 and effects["dispatch_share_edf"] == 5
    y.pop("fixed_slack")
    with pytest.raises(ValueError):
        run.decomposition(y)


def test_new_day_same_population_and_cohort_split():
    rows, effects = run.run_day(4444, "normal")
    assert len({r["input_sha256"] for r in rows}) == 1
    assert {r["policy"] for r in rows} == set(run.POLICIES)
    for r in rows:
        assert r["early"] + r["late"] == 68
        assert r["on_time"] + r["late_completed"] + r["backlog"] == 750
    for group in ("slack_only", "edf_only"):
        assert effects[group] == sum(effects[group + "_" + part] for part in ("short", "medium", "long"))
    with pytest.raises(ValueError):
        run.summary(rows, [effects])
