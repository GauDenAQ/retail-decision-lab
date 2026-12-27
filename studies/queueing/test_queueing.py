"""Development cases and hand-built examples only."""

from copy import deepcopy
from itertools import permutations
import json
from unittest.mock import patch

import pytest

from . import api, check, events, policy
from .inputs import day, model, NOTICE
from projects.P09 import audit as p09_audit
from projects.P09.queueing import simulate as original


def tiny(rows, staff=(3,), delay=12, repeats=(), rule="rescue", guard=90, starts=None):
    data = dict(
        jobs=[dict(id=i, release=r, minutes=m, due=d, skill=k)
              for i, (r, m, d, k) in enumerate(rows)],
        staff=list(staff), rework_delay=delay, long_wait=120,
    )
    return events.simulate(data, repeats.__contains__, ("tiny", rule, guard),
                           tiny_starts=[0] * len(staff) if starts is None else starts)


@pytest.fixture(scope="module")
def record():
    return json.loads(json.dumps(api.run(3401, "shift"), allow_nan=False))


@pytest.mark.parametrize("scenario", ["base", "shift"])
def test_v110_trace_parity_and_valid_record(scenario):
    data, repeat, digest = day(3401, scenario)
    x = json.loads(json.dumps(api.run(3401, scenario), allow_nan=False))
    assert not api.audit(x) and x["input_hash"] == digest and x["disclaimer"] == NOTICE
    plan, status, covered = model.optimize_shifts(data["staff"], data["history"], 1)
    assert status == "OPTIMAL" and covered == pytest.approx(18188.64)
    for name, rule in [("fifo", "fifo"), ("baseline", "edf"), ("reference", "edf"), ("p09", "slack")]:
        shifts = model.fixed_shifts(data["staff"]) if name in {"baseline", "fifo"} else plan
        decision, metrics = x["decisions"][name], x["methods"][name]
        assert [s * 240 for s in shifts] == decision["starts"]
        old = original(data, shifts, rule, repeat.__getitem__)
        assert decision["actions"] == [[r["start"], r["staff"], r["id"]] for r in old["rows"]]
        assert all(decision[k] == old[k] for k in ("queue", "rework"))
        errors, stats = p09_audit.replay(data, shifts, old["rows"], old["queue"], old["rework"])
        assert errors == []
        for k in stats.keys() & metrics.keys():
            assert metrics[k] == pytest.approx(stats[k])
    for k, m in x["methods"].items():
        assert m["score"] == m["on_time"] and m["violations"] == 0
        assert m["on_time"] + m["late_completed"] + m["backlog"] == 750
        assert m["service_min"] <= m["paid_min"] == 68 * 360
        assert m["p50_wait_min"] <= m["p95_wait_min"] <= m["max_wait_min"]
        for _, seen, pending, waiting, late, ok, _ in x["decisions"][k]["hourly"]:
            assert seen == pending + late + ok and waiting <= pending


def test_reproducible_and_audit_does_not_call_policy_or_simulator(record, monkeypatch):
    assert record == api.run(3401, "shift")

    def stop(*args, **kwargs):
        raise AssertionError("solver invoked")

    for module, names in [(api, ("run", "simulate")), (policy, ("choose", "revise", "priority")),
                          (events, ("simulate", "choose", "revise", "initial")),
                          (model, ("solve", "optimize_shifts", "evaluate"))]:
        for name in names:
            monkeypatch.setattr(module, name, stop)
    assert api.audit(record) == []


@pytest.mark.parametrize("seed,scenario", [(True, "base"), (3401.0, "base"), (-1, "shift"),
                                           (None, "base"), (3401, "early"), (3401, None)])
def test_invalid_request(seed, scenario):
    with pytest.raises(ValueError):
        api.run(seed, scenario)


def test_forgery(record):
    before = deepcopy(record)
    for key, value in [("seed", 3402), ("input_hash", "wrong"), ("scenario", "base"),
                       ("n", False), ("methods", {}), ("decisions", None)]:
        assert api.audit({**record, key: value})
    assert api.audit(None) and api.audit({})
    for field in ("violations", "on_time", "long_wait_count", "p95_wait_min", "score",
                  "backlog", "late_completed", "utilization_pct", "long_jobs_on_time_pct"):
        m = deepcopy(record["methods"]["candidate"])
        m[field] += 1
        with pytest.raises(ValueError, match=field):
            check.match(m, record["methods"]["candidate"], "metrics")
    for index, value in [(0, 601), (1, True), (2, -1)]:
        x = deepcopy(record)
        x["decisions"]["candidate"]["actions"][0][index] = value
        assert any("candidate: action" in problem for problem in api.audit(x))
    x = deepcopy(record)
    x["methods"]["candidate"]["score"] += 1
    x["decisions"]["baseline"]["queue"].append(900)
    x["decisions"]["reference"]["actions"].pop()
    x["decisions"]["trigger"]["review"]["seen"] += 1
    x["decisions"]["p09"]["starts"][0] = 60
    x["decisions"]["unguarded"]["review"]["loss"][0] += 1
    x["decisions"]["static_guard"]["hourly"][0][-1] += 1
    x["decisions"]["adaptive_edf"]["rework"].pop()
    x["methods"]["fifo"]["score"] = float("nan")
    assert {e.split(":")[0] for e in api.audit(x)} == set(record["methods"])
    assert record == before


def test_hidden_rework_unavailable_until_done():
    # First job completes at minute 20. A repeat must not alter either initial assignment.
    rows = [(0, 20, 40, 0), (0, 10, 50, 0), (15, 10, 90, 1)]
    clean = tiny(rows, (3, 3), delay=0)[0]
    altered = tiny(rows, (3, 3), delay=0, repeats=(0,))[0]
    assert [a for a in clean["actions"] if a[0] < 20] == [
        a for a in altered["actions"] if a[0] < 20
    ]
    assert altered["actions"][-1] == [20, 0, 0] and altered["rework"] == [0]


@pytest.mark.parametrize("scenario", ["base", "shift"])
def test_nonanticipation_and_order_invariance(scenario):
    data, repeat, _ = day(3402, scenario)
    original_data = deepcopy(data)
    spec = policy.METHODS["candidate"]
    expected, metrics = events.simulate(data, repeat.__getitem__, spec)
    shuffled = {**data, "jobs": data["jobs"][::-1]}
    assert events.simulate(shuffled, repeat.__getitem__, spec) == (expected, metrics)
    for t in [29, 30, 60, 187, 418]:
        changed = deepcopy(data)
        for job in changed["jobs"]:
            if job["release"] >= t:
                job.update(release=599, minutes=1, due=600, skill=2)
        # Only repeats already observable strictly before the cutoff survive unchanged.
        revealed = {i for start, _, i in expected["actions"] if start + data["jobs"][i]["minutes"] < t}
        other, _ = events.simulate(changed, lambda i: repeat[i] if i in revealed else not repeat[i], spec)
        assert [r for r in expected["actions"] if r[0] < t] == [r for r in other["actions"] if r[0] < t]
        assert [r for r in expected["hourly"] if r[0] < t] == [r for r in other["hourly"] if r[0] < t]
        if t >= 30:
            assert other["review"] == expected["review"] and other["starts"] == expected["starts"]
    assert data == original_data


def test_guard_carries_across_rework_and_boundary():
    # Ready again only one minute ago, but previously waited 89 minutes.
    old = policy.Task(0, 100, 0, 5, 80, 89, 1)
    new = policy.Task(1, 100, 0, 5, 110, 0, 0)
    assert policy.choose([old, new], 100, 3, 5, "rescue", 90) == new
    assert policy.choose([new, old], 101, 3, 5, "rescue", 90) == old
    assert policy.choose([old], 101, 3, 4, "rescue", 90) is None
    assert policy.choose([old], 101, 2, 5, "rescue", 90) is None


def test_hand_examples_and_counterexample():
    rows = [(0, 30, 20, 0), (0, 10, 25, 0)]
    assert tiny(rows, rule="edf")[1]["score"] == 0
    assert tiny(rows)[1]["score"] == 1
    rows = [(0, 90, 90, 0), (0, 10, 95, 0), (90, 10, 100, 0)]
    assert tiny(rows)[1]["score"] == 1
    assert tiny(rows, guard=None)[1]["score"] == 2
    assert tiny(rows)[1]["max_wait_min"] == 90
    assert tiny(rows, guard=None)[1]["max_wait_min"] == 100


def test_enumeration_static_not_globally_optimal():
    def enumerate_all(rows):
        scores = {}
        for order in permutations(range(len(rows))):
            t = count = 0
            for i in order:
                t += rows[i][1]
                count += int(t <= rows[i][2])
            scores[order] = count
        return scores

    rows = [(0, 30, 35, 0), (0, 10, 36, 0), (0, 10, 37, 0)]
    scores = enumerate_all(rows)
    assert scores == {(0, 1, 2): 1, (0, 2, 1): 1, (1, 0, 2): 1,
                      (1, 2, 0): 2, (2, 0, 1): 1, (2, 1, 0): 2}
    assert tiny(rows)[1]["score"] == 1 < max(scores.values())


def test_edges():
    assert tiny([])[1]["score"] == 0
    for age, count in ((120, 0), (121, 1)):
        _, metrics = tiny([(600 - age, 10, 600, 0)], staff=())
        assert (metrics["backlog"], metrics["max_wait_min"], metrics["long_wait_count"]) == (1, age, count)
    for duration, backlog in [(10, 0), (11, 1)]:
        assert tiny([(350, duration, 360, 0)])[1]["backlog"] == backlog
    d, m = tiny([(590, 10, 600, 0)], repeats=(0,), starts=[240])
    assert d["queue"] == d["rework"] == [0] and m["max_wait_min"] == 0
    d, m = tiny([(0, 5, 20, 0)], repeats=(0,))
    assert m["service_min"] == 8 and m["on_time"] == 1 and m["max_wait_min"] == 0
    d, m = tiny([(0, 5, 20, 0)], staff=(0,), repeats=(0,))
    assert d["queue"] == [0] and m["max_wait_min"] == 583


def test_unsupported_and_missing_fields():
    data, _, _ = day(3401, "base")
    for key in ("staff", "jobs", "long_wait", "rework_delay", "history"):
        with pytest.raises(ValueError):
            events.simulate({k: v for k, v in data.items() if k != key}, bool, policy.METHODS["candidate"])
    for mutation in ({"minutes": 0}, {"skill": 3}, {"release": -1}, {"due": 601}, {"id": 1},
                     {"id": True}, {"minutes": 0.5}, {"release": None}):
        with pytest.raises(ValueError):
            events.check_input({**data, "jobs": [{**data["jobs"][0], **mutation}, data["jobs"][1]]})
    with pytest.raises(ValueError):
        tiny([], delay=-1)
    with pytest.raises(ValueError):
        tiny([], starts=[99])


def test_recourse_all_counts_and_exact_cutoff():
    data, _, _ = day(3401, "base")
    history = data["history"]
    for n in range(751):
        review = policy.revise("adaptive", n, history)
        check.certificate(n, review)
    review = policy.revise("adaptive", 55, history)
    review["moved"] = 0
    with pytest.raises(ValueError, match="suboptimal"):
        check.certificate(55, review)
    assert policy.revise("trigger", 22, history)["moved"] == 0
    assert policy.revise("trigger", 23, history)["moved"] == 20
    for i, job in enumerate(data["jobs"]):
        job.update(release=29 if i < 22 else 30, due=600)
    data["jobs"] = data["jobs"][:23]
    with patch.object(events, "revise", wraps=policy.revise) as call:
        decision, _ = events.simulate(data, lambda i: False, policy.METHODS["candidate"])
        call.assert_called_once_with("adaptive", 22, history)
    assert min(s for s in decision["starts"] if s > 0) >= 60


def test_original_roster_aggregate_upper_bound_reached():
    data, _, _ = day(3401, "base")
    hours = list(zip(*data["history"]))
    bounds = []
    for early in range(69):
        capacity = [early] * 4 + [68] * 2 + [68 - early] * 4
        bounds.append(round(sum(min(sum(load), people * 60)
                                for load, people in zip(hours, capacity)), 6))
    assert [x for x, val in enumerate(bounds) if val == max(bounds)] == [17, 18]
    starts = policy.initial(data["staff"], "roster")
    achieved = 0
    for h, load in enumerate(hours):
        present = [k for k, t in zip(data["staff"], starts) if t <= 60 * h < t + 360]
        deficit = sum(max(0, need - 60 * present.count(k)) for k, need in enumerate(load))
        achieved += sum(load) - max(0, deficit - 60 * present.count(3))
    assert round(achieved, 6) == max(bounds) == 18188.64


def test_false_alarm_can_cost_all_moved_workers_in_last_hour():
    # A hand-built stream mimics an early surge but still needs every late worker.
    data, _, _ = day(3401, "base")
    prefix = [dict(id=i, release=0, due=60, minutes=1, skill=0) for i in range(55)]
    late = [dict(id=i + 55, release=540, due=600, minutes=60, skill=k % 3)
            for i, k in enumerate(data["staff"][17:])]
    data["jobs"] = prefix + late
    adaptive, guarded = events.simulate(data, lambda _: False, policy.METHODS["candidate"])
    _, reference = events.simulate(data, lambda _: False, policy.METHODS["reference"])
    assert adaptive["review"]["moved"] == 24
    assert reference["on_time"] == 106 and guarded["on_time"] == 82
    assert guarded["backlog"] == 24
    data["jobs"] = prefix
    shorter, _ = events.simulate(data, lambda _: False, policy.METHODS["candidate"])
    assert adaptive["review"] == shorter["review"]


def test_minute_ledger(record):
    data, repeat, _ = day(3401, "shift")
    log = []
    d = record["decisions"]["candidate"]
    check.replay("candidate", data, repeat, d, record["methods"]["candidate"], ledger=log)
    assert len(log) == 601
    assert [x["minute"] for x in log if x["review"]] == [30]
    assert [r for x in log for r in x["actions"]] == d["actions"]
    for x in log:
        assert x["arrived"] == x["open_count"] + x["late_completed"] + x["on_time"]


def test_paired_shift_clips_hour_and_keeps_original_attributes():
    base, flag, digest = day(3430, "base")
    shifted, shifted_flag, other = day(3430, "shift")
    assert flag == shifted_flag and digest != other
    assert base["staff"] == shifted["staff"] and base["history"] == shifted["history"]
    for q, r in zip(base["jobs"], shifted["jobs"], strict=True):
        assert all(q[k] == r[k] for k in ("id", "skill", "minutes"))
        hour, minute = divmod(q["release"], 60)
        assert r["release"] == max(0, hour - 2) * 60 + minute
        # The same nominal SLA may be capped at minute 600 in either or both streams.
        assert any(all(job["due"] == min(600, job["release"] + allowance) for job in (q, r))
                   for allowance in (60, 90, 120, 180))


def test_wrong_choice_with_valid_skill_and_duration_is_rejected(record):
    data, repeat, _ = day(3401, "shift")
    d = deepcopy(record["decisions"]["candidate"])
    # Two simultaneous assignments can be swapped while keeping worker eligibility.
    for a, b in zip(d["actions"], d["actions"][1:]):
        if a[0] == b[0] and data["staff"][a[1]] == data["staff"][b[1]]:
            a[2], b[2] = b[2], a[2]
            break
    else:
        pytest.fail("expected simultaneous assignments")
    with pytest.raises(ValueError, match="action"):
        check.replay("candidate", data, repeat, d, record["methods"]["candidate"])
