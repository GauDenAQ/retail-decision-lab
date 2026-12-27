"""P09 workshop control tests. No file uploads or external samples."""
from copy import deepcopy
from decimal import Decimal
import json
import subprocess
import sys
from unittest.mock import patch

import pytest

from . import api, cli, engine, gate, report, source, verify
from .metrics import measure
from .source import Request, NOTICE, elapsed, stamp


@pytest.fixture(scope="module")
def archived():
    return source.generate(Request())[0]


def test_dates_are_instants_and_cross_midnight():
    assert elapsed("2026-09-30T23:59:00+07:00") == 239
    assert elapsed("2026-10-01T00:00:00+07:00") == elapsed("2026-09-30T17:00:00Z") == 240
    assert elapsed("2026-09-30T19:00:00+07:00") == -60
    for n in (-1, 0, 30, 239, 240, 599, 600, 612):
        assert elapsed(stamp(n)) == n == elapsed(stamp(n, True))
    for v in (None, 240, "2026-09-30T22:05:00", "2026-09-30T20:00:00+06:00",
              "2026-02-30T17:00:00Z", "2026-09-30T17:00:59Z", " 2026-09-30T17:00:00Z"):
        with pytest.raises(ValueError):
            elapsed(v)


def test_window_end_and_rest():
    person = dict(start=240, end=600, pause=390, resume=405)
    assert [engine.free_minutes(person, t) for t in (239, 240, 389, 390, 404, 405, 599, 600)] == [
        0, 150, 1, 0, 0, 195, 1, 0]
    # Manual oracle. Worker 1 has skill zero and a rest [150,165).
    data = dict(staff=[3, 0, 1, 2]*17, jobs=[dict(id=0, release=130, skill=0, due=150, minutes=20)])
    _, _, actions = engine.dispatch(data, lambda _: False, "night", "reference")
    assert actions == [[130, 1, 0]]
    data["jobs"][0]["release"] += 1
    _, _, actions = engine.dispatch(data, lambda _: False, "night", "reference")
    assert actions == [[131, 5, 0]]


def test_hand_oracle_deadlines_waiting_and_returns():
    jobs = [dict(id=i, due=d) for i, d in enumerate([40, 60, 600, 600, 600])]
    def row(i, a, r, s, e):
        return dict(id=i, attempt=a, ready=r, start=s, end=e)
    visits = [
        row(0, 0, 0, 20, 40),             # finishes at deadline
        row(1, 0, 0, 10, 40), row(1, 1, 52, 57, 72),  # late, becomes timely if paused
        row(2, 0, 550, 575, 595), row(2, 1, 607, None, None),
        row(3, 0, 480, None, None), row(4, 0, 479, None, None)]
    m = measure(jobs, list(reversed(visits)))
    assert m["on_time"] == 1 and m["strict"] == 0 and m["first_only"] == 3
    assert m["paused"] == 2 and m["late_completed"] == 1 and m["backlog"] == 3
    assert m["completed_only_pct"] == 50 and m["on_time_pct"] == 20
    assert m["wait_min"] == 20+15+25+120+121
    assert m["p95_wait_min"] == 120.8 and m["long_wait_count"] == 1
    assert (m["repeat_required"], m["repeat_done"], m["repeat_pending"]) == (2, 1, 1)
    assert measure([jobs[3]], [visits[-2]])["completed_only_pct"] is None


def test_skill_bottleneck_even_if_total_fits():
    people = [dict(start=0, end=60, skill=k, pause=None, resume=None) for k in (0, 1, 2, 3)]
    jobs = [dict(release=0, minutes=100, skill=k) for k in (0, 1)]
    load = gate.capacity(dict(jobs=jobs, staff=people))
    assert len(load["subsets"]) == 7
    assert load["subsets"][-1]["deficit_min"] == 0
    assert [c["skills"] for c in load["subsets"] if c["deficit_min"]] == [[0, 1]]
    assert load["subsets"][2]["deficit_min"] == 20 and load["insufficient"]


@pytest.mark.parametrize("key", ("jobs", "visits", "staff", "opened", "closed", "source"))
def test_missing_table_or_field_rejected(archived, key):
    bad = archived.copy()
    del bad[key]
    result, normal = gate.validate(bad, Request())
    assert normal is None and "header.fields" in result["errors"]


def test_source_mismatch_even_when_plausible(archived):
    other = deepcopy(archived)
    # Instant remains identical. A different serialization is not a generated batch.
    other["opened"] = stamp(0, True)
    result, normal = gate.validate(other, Request())
    assert normal is None and result["errors"] == {"header.source_mismatch": 1}
    other = deepcopy(archived)
    other["jobs"][0]["not_a_public_field"] = "DO_NOT_ECHO"
    result, normal = gate.validate(other, Request())
    assert normal is None and result["errors"]["jobs.fields"] == 1
    assert "DO_NOT_ECHO" not in json.dumps(result) and "not_a_public_field" not in json.dumps(result)
    with pytest.raises(ValueError):
        api.run(archived)
    with pytest.raises(ValueError):
        gate.validate(other, other)


def test_other_synthetic_world_is_not_a_valid_source(archived):
    result, normal = gate.validate(archived, Request(seed=3402))
    assert normal is None and result["errors"] == {"header.source_mismatch": 1}


def test_individual_row_mistakes_and_no_raw_feedback(archived):
    def check(table, index, key, value, code):
        bad = deepcopy(archived)
        bad[table][index][key] = value
        detail, normalized = gate.validate(bad, Request())
        assert normalized is None and code in detail["errors"]
    check("jobs", 0, "skill", True, "jobs.skill")
    check("jobs", 0, "id", False, "jobs.id")
    check("jobs", 0, "minutes", 3.0, "jobs.duration")
    check("jobs", 0, "due", stamp(601), "jobs.window")
    check("visits", 0, "attempt", False, "visits.attempt")
    check("visits", 0, "ready", "09:00", "visits.timestamp")
    check("staff", 0, "pause", None, "staff.break")
    repair = next(i for i, v in enumerate(archived["visits"]) if v["attempt"] and v["end"])
    check("visits", repair, "returned", True, "visits.rework_chain")
    check("visits", repair, "ready", stamp(0), "visits.rework_ready")
    i = next(i for i, v in enumerate(archived["visits"]) if v["worker"] is not None)
    worker = archived["staff"][archived["visits"][i]["worker"]]
    bad = deepcopy(archived)
    bad["visits"][i].update(start=worker["pause"], end=worker["resume"])
    detail, normal = gate.validate(bad, Request())
    assert normal is None and "visits.break" in detail["errors"]


def test_blocked_fixtures_never_enter_comparison():
    with patch.object(api, "dispatch", side_effect=AssertionError):
        bad = api.run(Request(fixture="dirty"), True)
        short = api.run(Request(fixture="overload"), True)
        ok = api.run(Request())
    assert all("methods" not in r for r in [bad, short, ok])
    assert bad["status"] == "BLOCK_DATA" and bad["load"] is None
    assert {"jobs.duplicate", "visits.overlap", "visits.missing_rework", "staff.shift",
            "header.source_mismatch", "jobs.timestamp"} <= bad["quality"]["errors"].keys()
    assert short["status"] == "BLOCK_LOAD" and short["quality"]["errors"] == {}
    assert short["load"]["subsets"][-1]["deficit_min"] == 8540
    assert ok["status"] == "READY" and ok["load"]["peak_hours"] == 4


@pytest.mark.parametrize("scenario", ("base", "shift"))
@pytest.mark.parametrize("calendar", ("studio", "night"))
def test_matched_samples_and_counterfactuals(calendar, scenario):
    r = api.run(Request(seed=3402, calendar=calendar, scenario=scenario), True)
    assert r["matched_studio"] == (calendar == "studio") and r["matched_baseline"]
    assert set(r["methods"]) == set(engine.METHODS_IN_SCOPE)
    assert r["load"]["subsets"][-1]["capacity_min"] == (23460 if calendar == "night" else 24480)
    for m in r["methods"].values():
        assert m["n"] == m["on_time"] + m["late_completed"] + m["backlog"] == 750
        assert m["strict"] <= m["on_time"] <= m["paused"]
        assert m["on_time"] <= m["first_only"]
        assert m["delta_cases"] == m["on_time"] - r["methods"]["baseline"]["on_time"]


def test_future_requests_and_unrevealed_rework_not_used():
    from studies.queueing.inputs import day
    data, flags, _ = day(3401, "shift")
    alt = deepcopy(data)
    for q in alt["jobs"]:
        if q["release"] >= 30:
            q.update(release=599, due=600, skill=1, minutes=30)
    roster, _, original = engine.dispatch(data, flags.__getitem__, "night", "candidate")
    known = {i for s, _, i in original if s+data["jobs"][i]["minutes"] < 30}
    roster2, _, changed = engine.dispatch(
        alt, lambda i: flags[i] if i in known else not flags[i], "night", "candidate")
    assert roster == roster2
    assert [row for row in changed if row[0] < 30] == [row for row in original if row[0] < 30]


def test_independent_reconciliation_flags_tampering():
    _, normal, _, flags = gate.prepare(Request())
    m = measure(normal["jobs"], normal["visits"])
    def check(stats):
        verify.audit(normal["jobs"], normal["staff"], normal["visits"], flags, stats, "baseline", "night")
    check(m)
    for key in ("on_time", "repeat_done", "p95_wait_min", "wait_min", "paused", "on_time_pct"):
        with pytest.raises(verify.Mismatch):
            check({**m, key: m[key]+1})
    row = next(row for row in normal["visits"] if row["worker"] is not None)
    row["start"] += 1
    with pytest.raises(verify.Mismatch):
        check(m)


def test_report_checked_against_public_anchors():
    current = report.render()
    assert current == (report.HERE/"REPORT.md").read_text(encoding="utf8")
    assert report.studio_anchors()["Thay đổi", "adaptive_edf"][-1] == Decimal("-1.130")
    assert "| night | base | baseline | 472 | 90 | 188 |" in current
    assert "| studio | shift | candidate | 743 | 7 | 0 |" in current


@pytest.mark.parametrize("args", [
    ["check", "--seed", "3401", "--seed=3402"], ["check", "--seed=3401", "--seed", "3401"],
    ["compare", "--scenario=base", "--scenario=shift"], ["check", "--fixture=dirty", "--fixture", "clean"],
    ["compare", "--calendar", "studio", "--calendar=night"], ["check", "--seed", "3431"],
    ["check", "--seed=3400"], ["check", "--seed=+3401"], ["check", "--calendar"],
    ["check", "--fixture", "DO_NOT_ECHO"], ["check", "--file=DO_NOT_ECHO"], ["report", "--seed=3401"],
    ["suite", "DO_NOT_ECHO"], [], ["upload"]])
def test_malformed_cli_never_reads_or_echoes(args, capsys):
    with patch.object(cli, "run", side_effect=AssertionError):
        assert cli.main(args) == 2
    out = capsys.readouterr()
    assert not out.err and "DO_NOT_ECHO" not in out.out
    assert json.loads(out.out)["disclaimer"] == NOTICE


def test_internal_error_not_disclosed(capsys):
    with patch.object(cli, "run", side_effect=ValueError("DO_NOT_ECHO")):
        assert cli.main(["compare"]) == 3
    out = capsys.readouterr()
    assert not out.err and "DO_NOT_ECHO" not in out.out and json.loads(out.out)["status"] == "STOP"
    with patch.object(cli, "render", return_value="altered"):
        assert cli.main(["verify"]) == 3
    with patch.object(cli, "certificate", return_value={"sha256": "altered"}):
        assert cli.main(["suite"]) == 3


def test_end_to_end_commands():
    for args, code, status in ((["compare", "--scenario=shift"], 0, "READY"),
                               (["compare", "--fixture", "dirty"], 1, "BLOCK_DATA"),
                               (["check", "--fixture=overload"], 1, "BLOCK_LOAD"),
                               (["check", "--input=DO_NOT_ECHO"], 2, "INVALID_REQUEST")):
        p = subprocess.run([sys.executable, "-B", "-m", "commercial.operations.cli", *args],
                           cwd=report.HERE.parents[1], input=b"DO_NOT_ECHO", capture_output=True,
                           timeout=20, check=False)
        assert p.returncode == code and not p.stderr and b"DO_NOT_ECHO" not in p.stdout
        response = json.loads(p.stdout.decode("utf8"))
        assert response["status"] == status and response["disclaimer"] == NOTICE
        assert ("methods" in response) == (status == "READY")
