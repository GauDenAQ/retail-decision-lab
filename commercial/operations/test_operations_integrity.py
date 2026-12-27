"""Owner regressions for internal data drift, policy drift and dishonest ledgers."""
import json
from unittest.mock import patch

import pytest

from . import api, cli, engine, verify
from .source import NOTICE, Request


def stopped(capsys, command):
    assert cli.main(command) == 3
    stream = capsys.readouterr()
    assert not stream.err and "PRIVATE_SENTINEL" not in stream.out
    response = json.loads(stream.out)
    assert set(response) == {"disclaimer", "status", "feedback"}
    assert response["status"] == "STOP" and response["disclaimer"] == NOTICE


@pytest.mark.parametrize("fault", (
    "due", "staff", "history", "history_type", "minutes", "id_type",
    "drop_trace", "reorder_ties", "wrong_time", "float_time", "replace_worker",
    "all_pending", "consistent_empty", "wrong_rule", "bool_attempt", "float_ready",
    "float_break", "bool_staff", "unknown_key",
))
def test_dispatch_boundary_is_fail_closed(fault, capsys):
    seen = []

    def perturb(data, reveal, calendar, method):
        people, visits, actions = engine.dispatch(data, reveal, calendar, method)
        if method != "candidate":
            return people, visits, actions
        seen.append(method)
        if fault == "due":
            for q in data["jobs"]:
                q["due"] = min(600, q["release"]+180)
        elif fault == "staff":
            data["staff"][0] = 0
        elif fault == "history":
            data["history"][0][0] += .01
        elif fault == "history_type":
            data["history"][0] = tuple(data["history"][0])
        elif fault == "minutes":
            data["jobs"][0]["minutes"] += 5
        elif fault == "id_type":
            data["jobs"][0]["id"] = False
        elif fault == "drop_trace":
            actions.clear()
        elif fault == "reorder_ties":
            i = next(i for i in range(1, len(actions)) if actions[i][0] == actions[i-1][0])
            actions[i-1], actions[i] = actions[i], actions[i-1]
        elif fault == "wrong_time":
            actions[0][0] += 1
        elif fault == "float_time":
            actions[0][0] = float(actions[0][0])
        elif fault == "replace_worker":
            actions[0][1] = (actions[0][1]+4) % 68
        elif fault in ("all_pending", "consistent_empty"):
            visits = [engine.pending(v["id"], 0, v["ready"]) for v in visits if not v["attempt"]]
            if fault == "consistent_empty":
                actions.clear()
        elif fault == "wrong_rule":
            return engine.dispatch(data, reveal, calendar, "adaptive_edf")
        elif fault == "bool_attempt":
            visits[0]["attempt"] = False
        elif fault == "float_ready":
            visits[0]["ready"] = float(visits[0]["ready"])
        elif fault == "float_break":
            people[0]["pause"] = float(people[0]["pause"])
        elif fault == "bool_staff":
            people[0]["id"] = False
        elif fault == "unknown_key":
            visits[-1]["PRIVATE_SENTINEL"] = 1
        else:
            raise AssertionError("unrecognized test")
        return people, visits, actions

    with patch.object(api, "dispatch", perturb):
        stopped(capsys, ["compare", "--calendar=night"])
    assert seen == ["candidate"]


@pytest.mark.parametrize("target", ["candidate", "adaptive_edf", "reference", "baseline"])
def test_each_method_gets_an_isolated_world(target):
    seen = []
    original = api.dispatch

    def mutate(data, reveal, calendar, method):
        seen.append(method)
        result = original(data, reveal, calendar, method)
        if method == target:
            data["history"][1][2] *= 1.02
        return result

    with patch.object(api, "dispatch", mutate), pytest.raises(verify.Mismatch):
        api.run(Request(calendar="studio"), compare=True)
    assert seen == list(engine.METHODS_IN_SCOPE[:engine.METHODS_IN_SCOPE.index(target)+1])


@pytest.mark.parametrize("target", ["job", "visits"])
def test_scorer_cannot_rewrite_source_even_when_totals_match(target, capsys):
    original = api.measure
    called = []

    def perturb(jobs, visits):
        called.append(True)
        m = original(jobs, visits)
        if target == "job":
            jobs[0]["due"] += 1
        else:
            visits.reverse()
        return m

    with patch.object(api, "measure", perturb):
        stopped(capsys, ["compare", "--calendar=night"])
    assert called == [True]


def test_checker_can_detect_wrong_rule_without_a_second_dispatch():
    from .gate import prepare
    from .metrics import measure

    _, normal, history, flags = prepare(Request())
    data = dict(jobs=normal["jobs"], staff=[p["skill"] for p in normal["staff"]], history=history)
    people, ledger, actions = engine.dispatch(data, flags.__getitem__, "night", "adaptive_edf")
    stats = measure(data["jobs"], ledger)
    # Valid timing and KPI alone do not certify the priority rule.
    with patch.object(engine, "dispatch", side_effect=AssertionError), \
         patch.object(engine, "priority", side_effect=AssertionError):
        verify.audit(data["jobs"], people, ledger, flags, stats, "candidate", "night")
        verify.check_actions(data["jobs"], people, ledger, actions, "adaptive_edf")
        with pytest.raises(verify.Mismatch):
            verify.check_actions(data["jobs"], people, ledger, actions, "candidate")
