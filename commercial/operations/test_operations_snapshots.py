"""Owner checks for nonlocal state corruption. Input and output stay synthetic."""
import json
from unittest.mock import patch

import pytest

from . import api, cli, gate
from .source import Request, NOTICE


def assert_stop(capsys):
    assert cli.main(["compare", "--calendar=studio"]) == 3
    captured = capsys.readouterr()
    assert not captured.err
    result = json.loads(captured.out)
    assert set(result) == {"status", "disclaimer", "feedback"}
    assert result["status"] == "STOP" and result["disclaimer"] == NOTICE


@pytest.mark.parametrize("field", ["history", "flags", "flags_type"])
def test_context_must_agree_between_both_generations(field, capsys):
    produce = gate.generate
    calls = []

    def changed(req):
        batch, history, flags = produce(req)
        calls.append(req)
        if len(calls) == 2:
            if field == "history":
                history[-1][-1] += .01
            elif field == "flags":
                flags = (*flags[:-1], not flags[-1])
            else:
                flags = (*flags[:-1], int(flags[-1]))
        return batch, history, flags

    with patch.object(gate, "generate", changed), patch.object(api, "dispatch") as dispatch:
        assert_stop(capsys)
    assert len(calls) == 2 and not dispatch.called


@pytest.mark.parametrize("field", ["staff", "jobs", "visits", "subset", "excess", "peak", "gate"])
def test_capacity_is_not_a_second_input_or_a_second_decision(field, capsys):
    count = gate.capacity

    def changed(normal):
        result = count(normal)
        if field in normal:
            normal[field].reverse()
        elif field == "subset":
            result["subsets"][0]["skills"].append(2)
        elif field == "excess":
            result["hourly"][0]["excess_min"] += 1
        elif field == "peak":
            result["peak_hours"] = float(result["peak_hours"])
        else:
            result["insufficient"] = True
        return result

    with patch.object(gate, "capacity", changed), patch.object(api, "dispatch") as dispatch:
        assert_stop(capsys)
    assert not dispatch.called


@pytest.mark.parametrize("checker,index", [
    ("audit", 0), ("audit", 1), ("audit", 2), ("audit", 4),
    ("check_actions", 0), ("check_actions", 1), ("check_actions", 2), ("check_actions", 3),
    ("studio_match", 0), ("studio_match", 3), ("studio_match", 4), ("studio_match", 5)])
def test_no_checker_can_rewrite_arguments_after_certification(checker, index, capsys):
    original = getattr(api, checker)
    called = []

    def altered(*args):
        answer = original(*args)
        called.append(True)
        args[index].clear()
        return answer

    with patch.object(api, checker, altered):
        assert_stop(capsys)
    assert called == [True]


def test_old_references_cannot_change_later_results():
    expected = api.run(Request(), True)
    old = []
    real_measure = api.measure
    real_actions = api.check_actions

    def retained(*args):
        m = real_measure(*args)
        old.extend([m, *args])
        return m

    def mutate_late(*args):
        for ref in old:
            ref.clear()
        return real_actions(*args)

    with patch.object(api, "measure", retained), patch.object(api, "check_actions", mutate_late):
        result = api.run(Request(), True)
    assert old and all(not x for x in old)
    assert result == expected
