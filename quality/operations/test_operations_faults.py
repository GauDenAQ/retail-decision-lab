"""Inject one fault in a generated run. No files, raw outputs, or production changes."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from unittest.mock import patch

import lab  # noqa: F401
import pytest

from commercial.operations import api, cli, gate, source

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def command(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(args))
    assert not err.getvalue() and "P09_PRIVATE_TEST" not in out.getvalue()
    report = json.loads(out.getvalue())
    assert report["disclaimer"] == NOTICE
    return code, report


def stop(code, report, fault):
    brief = report.get("methods", {}).get("candidate", {})
    assert code == 3 and report["status"] == "STOP", (
        NOTICE, fault, code, report["status"], brief.get("on_time"), brief.get("backlog"))
    assert set(report) == {"status", "disclaimer", "feedback"}


@pytest.mark.parametrize("fault", [
    "relax_due", "clear_actions", "pending_all", "different_rule", "boolean_attempt",
    "lost_retry", "minus_one_waiting", "same_total_wrong_minute", "extra_retry_minute",
])
def test_reject_corrupted_night_replay(fault):
    """At the inner dispatch boundary, compare must not certify a changed simulation."""
    real = api.dispatch
    injected = []

    def altered(data, reveal, calendar, method):
        people, visits, actions = real(data, reveal, calendar, method)
        if method != "candidate":
            return people, visits, actions
        injected.append(fault)
        if fault == "relax_due":
            # A valid-looking due window, changed AFTER dispatch and before both scorers.
            for job in data["jobs"]:
                job["due"] = min(600, job["release"] + 180)
        elif fault == "clear_actions":
            actions = []
        elif fault == "pending_all":
            # Preserve the 750 first keys, but erase all service and leave the action log.
            visits = [dict(v, worker=None, start=None, end=None, returned=None)
                      for v in visits if v["attempt"] == 0]
        elif fault == "different_rule":
            return real(data, reveal, calendar, "adaptive_edf")
        elif fault == "boolean_attempt":
            visits[0]["attempt"] = False
        elif fault == "lost_retry":
            visits.remove(next(v for v in visits if v["attempt"] == 1))
        elif fault == "minus_one_waiting":
            visits.remove(next(v for v in visits if v["start"] is None))
        elif fault == "same_total_wrong_minute":
            actions[0][0] += 1
        elif fault == "extra_retry_minute":
            next(v for v in visits if v["attempt"] and v["end"] is not None)["end"] += 1
        return people, visits, actions

    with patch.object(api, "dispatch", altered):
        code, report = command("compare", "--calendar=night", "--scenario=base", "--seed=3401")
    assert injected == [fault]
    stop(code, report, fault)


@pytest.mark.parametrize("fault", [
    "completed_only", "strict", "first_only", "only_done", "lose_wait", "exclude_retry",
    "add_preparation", "hide_open_retry", "same_pct_wrong_type", "quantile", "boolean_count"
])
def test_reject_repriced_kpi(fault):
    real = api.measure
    observed = []

    def altered(jobs, visits):
        m = real(jobs, visits)
        observed.append(True)
        if fault == "completed_only":
            m["on_time_pct"] = m["completed_only_pct"]
        elif fault == "strict":
            m["on_time"] = m["strict"]
        elif fault == "first_only":
            m["on_time"] = m["first_only"]
        elif fault == "only_done":
            m["n"], m["backlog"] = m["completed_denominator"], 0
            m["on_time_pct"] = m["completed_only_pct"]
        elif fault == "lose_wait":
            m["wait_min"] -= 1
        elif fault == "exclude_retry":
            m["service_min"] -= m["repeat_min"]
        elif fault == "add_preparation":
            m["repeat_min"] += m["repeat_done"] * 12
        elif fault == "hide_open_retry":
            m["repeat_pending"] = 0
            m["repeat_required"] = m["repeat_done"]
        elif fault == "same_pct_wrong_type":
            m["on_time"] = float(m["on_time"])
        elif fault == "quantile":
            m["p95_wait_min"] += .001
        elif fault == "boolean_count":
            m["backlog"] = True
        return m

    with patch.object(api, "measure", altered):
        code, report = command("compare", "--seed=3401")
    assert observed
    stop(code, report, fault)


def test_no_sensitive_fields_in_error_stream_or_aggregate(caplog):
    with patch.object(api, "dispatch", side_effect=ValueError("P09_PRIVATE_TEST")):
        stop(*command("compare"), "internal")
    code, report = command("compare", "--path=P09_PRIVATE_TEST")
    assert code == 2 and report["status"] == "INVALID_REQUEST"
    batch = source.generate(source.Request())[0]
    batch["visits"][0]["P09_PRIVATE_TEST"] = "P09_PRIVATE_TEST"
    detail, normalized = gate.validate(batch, source.Request())
    assert normalized is None and "P09_PRIVATE_TEST" not in json.dumps(detail)
    assert "P09_PRIVATE_TEST" not in caplog.text



@pytest.mark.parametrize("fixture,code,status", [
    ("clean", 0, "READY"), ("dirty", 1, "BLOCK_DATA"), ("overload", 1, "BLOCK_LOAD"),
])
def test_check_only_never_dispatches_alternatives_or_exposes_visits(fixture, code, status):
    with patch.object(api, "dispatch", side_effect=AssertionError("P09_PRIVATE_TEST")) as mocked:
        actual, report = command("check", "--fixture="+fixture)
    assert actual == code and report["status"] == status and not mocked.called
    assert set(report) == {"disclaimer", "request", "status", "quality", "load"}
    assert all(type(n) is int for n in report["quality"]["rows"].values())
    assert (report["load"] is None) == (fixture == "dirty")
    if report["load"]:
        assert report["load"]["insufficient"] == (fixture == "overload")

