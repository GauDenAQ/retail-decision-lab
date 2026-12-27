"""Independent CLI tests on P09 synthetic batches only. No external inputs or files."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import lab  # noqa: F401
import pytest

from commercial.operations import engine, gate, source
from .oracle import NOTICE, POLICIES, minutes, normalize, schedule, score
from .review import invoke, reconcile, request_args, same

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def generated():
    return source.generate(source.Request())


@pytest.mark.parametrize("seed,scenario,calendar,fixture", [
    (3401, "base", "night", "clean"), (3414, "shift", "night", "clean"),
    (3420, "base", "studio", "clean"), (3430, "shift", "studio", "clean"),
    (3404, "base", "night", "dirty"), (3401, "shift", "studio", "overload")
])
def test_real_process_matches_oracle(seed, scenario, calendar, fixture):
    req = source.Request(seed, scenario, calendar, fixture)
    p = subprocess.run([sys.executable, "-B", "-m", "commercial.operations.cli", *request_args(req)],
                       stdin=subprocess.DEVNULL, capture_output=True, cwd=ROOT, timeout=25, check=False)
    assert p.stderr == b"" and p.stdout.count(b"\n") == 1
    result = json.loads(p.stdout.decode("utf-8"))
    assert result["disclaimer"] == NOTICE
    counts = reconcile(req, p.returncode, result)
    if fixture == "clean":
        assert counts["methods"] == 4 and counts["cross_midnight"] > 0


@pytest.mark.parametrize("scenario", ["base", "shift"])
@pytest.mark.parametrize("calendar", ["night", "studio"])
def test_dispatch_trace_by_event_not_just_aggregate(scenario, calendar):
    batch, history, flags = source.generate(source.Request(3401, scenario, calendar))
    jobs, staff, _ = normalize(batch)
    data = dict(jobs=jobs, staff=[p["skill"] for p in staff], history=history,
                rework_delay=12, long_wait=120)
    for method in POLICIES:
        predicted = schedule(jobs, data["staff"], history, flags, calendar, method)
        actual = engine.dispatch(deepcopy(data), flags.__getitem__, calendar, method)
        for label, observed, expected in zip(("roster", "ledger", "action order"), actual, predicted):
            same(observed, expected, method+" "+label)


def test_overnight_closure_and_repair_examples_from_batch(generated):
    jobs, _, visits = normalize(generated[0])
    table = {(v["id"], v["attempt"]): v for v in visits}
    by_id = {q["id"]: q for q in jobs}
    cross = table[39, 0]
    assert (by_id[39]["release"], cross["start"], cross["end"]) == (224, 230, 270)
    assert table[22, 0]["end"] == by_id[22]["due"] == 600 and table[22, 0]["returned"] is False
    # Return at closing: this is still backlog and must add no negative waiting time.
    assert table[128, 0]["end"] == by_id[128]["due"] == 600
    assert table[128, 1]["ready"] == 612 and table[128, 1]["start"] is None
    assert table[542, 1]["ready"] == 600 and table[542, 1]["start"] is None
    assert sum(v["ready"] > 600 for v in visits) == 9
    # Odd original service, 12-minute preparation and completed late repair.
    a, b = table[43, 0], table[43, 1]
    assert (a["start"], a["end"], b["ready"], b["start"], b["end"]) == (565, 580, 592, 592, 600)
    assert by_id[43]["minutes"] == 15 and b["end"]-b["start"] == 8
    assert b["end"]-by_id[43]["release"]-15-12-8 == 114
    m = score(jobs, list(reversed(visits)))
    assert [m[k] for k in ("on_time", "late_completed", "backlog")] == [472, 90, 188]
    assert (m["on_time_pct"], m["completed_only_pct"]) == (62.933333, 83.985765)
    assert (m["first_only"], m["strict"], m["paused"]) == (499, 466, 481)
    assert (m["repeat_required"], m["repeat_done"], m["repeat_pending"]) == (100, 89, 11)
    assert (m["service_min"], m["repeat_min"], m["wait_min"]) == (16336, 1191, 32974)
    assert (m["p95_wait_min"], m["max_wait_min"], m["long_wait_count"]) == (157., 205, 72)


@pytest.mark.parametrize("fault,expected", [
    ("next_day_same_clock", "visits.outside_shift"),
    ("missing_zone", "visits.timestamp"), ("other_date", "jobs.window"),
    ("stamp_fraction", "visits.timestamp"), ("ready_after_return", "visits.rework_ready"),
    ("round_down", "visits.duration"), ("drop_backlog", "jobs.no_initial"),
    ("drop_after_close", "visits.missing_rework"), ("same_worker", "visits.overlap"),
    ("later_pause", "staff.break"), ("partial", "visits.partial"),
    ("unrecorded_day", "header.window"), ("bad_attempt_type", "visits.attempt"),
    ("hidden_earlier", "visits.premature")
])
def test_bad_timestamps_and_missing_entries_are_diagnosed(generated, fault, expected):
    raw = deepcopy(generated[0])
    entries = {(v["id"], v["attempt"]): v for v in raw["visits"]}
    v = entries[39, 0]
    if fault == "next_day_same_clock":
        # Duration still 40 minutes, both local clock times preserved.
        for k in ("start", "end"):
            v[k] = source.stamp(minutes(v[k])+1440)
    elif fault == "missing_zone":
        v["start"] = v["start"][:19]
    elif fault == "other_date":
        q = next(q for q in raw["jobs"] if q["id"] == 39)
        q["release"] = source.stamp(minutes(q["release"])-1440)
    elif fault == "stamp_fraction":
        v["end"] = v["end"][:19]+".000Z"
    elif fault == "ready_after_return":
        entries[43, 1]["ready"] = source.stamp(591)
    elif fault == "round_down":
        entries[43, 1]["end"] = source.stamp(599)
    elif fault == "drop_backlog":
        raw["visits"].remove(next(t for t in raw["visits"] if not t["attempt"] and t["end"] is None))
    elif fault == "drop_after_close":
        raw["visits"].remove(entries[128, 1])
    elif fault == "same_worker":
        target = next(t for t in raw["visits"] if t["worker"] == v["worker"] and t is not v)
        target.update(start=v["start"], end=v["end"])
    elif fault == "later_pause":
        x = raw["staff"][0]
        for k in ("pause", "resume"):
            x[k] = source.stamp(minutes(x[k])+1)
    elif fault == "partial":
        entries[128, 1]["returned"] = False
    elif fault == "unrecorded_day":
        raw["closed"] = source.stamp(600-1440)
    elif fault == "bad_attempt_type":
        v["attempt"] = False
    elif fault == "hidden_earlier":
        entries[43, 1].update(start=source.stamp(591), end=source.stamp(599))
    detail, accepted = gate.validate(raw, source.Request())
    assert accepted is None
    assert detail["errors"].get("header.source_mismatch") == 1
    assert detail["errors"].get(expected, 0) > 0
    assert all(n <= detail["rows"][table] for table, n in detail["affected"].items() if table != "header")


def test_aggregate_log_rejects_extraneous_fields_and_loss_of_precision():
    req = source.Request()
    code, report = invoke(req)
    for key, value in (("on_time_pct", report["methods"]["baseline"]["completed_only_pct"]),
                       ("delta_pp", .000001), ("n", 750.0), ("retry_raw", "P09_PRIVATE_TEST")):
        changed = deepcopy(report)
        changed["methods"]["baseline"][key] = value
        with pytest.raises(AssertionError, match="KPI baseline"):
            reconcile(req, code, changed)


def test_mixed_cli_flags_rejected_without_revealing_values():
    for key, value in (("seed", "3401"), ("calendar", "night"), ("scenario", "base"), ("fixture", "clean")):
        p = subprocess.run([sys.executable, "-B", "-m", "commercial.operations.cli", "compare",
                            "--"+key+"="+value, "--"+key, value],
                           cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL, timeout=20)
        assert p.returncode == 2 and not p.stderr and b"P09_PRIVATE_TEST" not in p.stdout
        payload = json.loads(p.stdout.decode("utf-8"))
        assert payload["status"] == "INVALID_REQUEST" and payload["disclaimer"] == NOTICE



@pytest.mark.parametrize("fault", ["wrong_log_minute", "truncated_log", "wrong_policy", "altered_jobs"])
def test_independent_monitor_catches_equal_length_or_equal_score(fault):
    from .review import monitor

    req = source.Request()
    code, payload, observations = monitor(req)
    assert code == 0 and payload["status"] == "READY"
    if fault == "altered_jobs":
        observations["candidate"] = (observations["candidate"][1], observations["candidate"][1])
    elif fault == "wrong_policy":
        observations["candidate"] = observations["adaptive_edf"]
    else:
        from .review import fingerprint

        batch, history, flags = source.generate(req)
        jobs, staff, _ = normalize(batch)
        people, ledger, actions = schedule(jobs, [s["skill"] for s in staff], history,
                                           flags, "night", "candidate")
        if fault == "truncated_log":
            actions.pop()
        else:
            actions[0][0] += 1
        observations["candidate"] = (observations["candidate"][0],
                                     fingerprint((people, ledger, actions)))
    # Leave the complete CLI payload, including SLA, untouched.
    with pytest.raises(AssertionError, match="dispatch input, roster, visits or actions"):
        reconcile(req, code, payload, observations)

