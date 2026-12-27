"""Independent small examples, exhaustive scheduling checks and future blindness."""

from copy import deepcopy
from fractions import Fraction
from itertools import permutations, product
import json
from unittest.mock import patch

import pytest

from . import api, check, events, planning, world


@pytest.fixture(scope="module")
def sample():
    return {s: json.loads(json.dumps(api.run(4301, s), allow_nan=False))
            for s in ("base", "shift", "reversal")}


def test_paired_world_and_analytic_checks(sample):
    assert len({r["world_hash"] for r in sample.values()}) == 1
    assert len({r["input_hash"] for r in sample.values()}) == 3
    for scenario, record in sample.items():
        assert api.audit(record) == []
        assert api.run(4301, scenario) == record
        for name, m in record["methods"].items():
            assert m["on_time"] + m["late_completed"] + m["backlog"] == 750
            assert m["repeat_done"] + m["repeat_pending"] == m["repeat_required"]
            assert m["service_min"] <= m["paid_min"] - m["break_min"] == 23460
            assert 0 <= m["moved_staff"] <= 24
            assert m["score"] == pytest.approx(m["on_time"] - m["total_cost"])
            assert m["option_cost"] == (0 if name == "baseline" else 2.4)
    assert sample["base"]["methods"]["candidate"]["score"] == pytest.approx(
        sample["base"]["methods"]["baseline"]["score"] - 2.4)


def test_early_prefix_identical_and_when_second_signal_lies():
    hidden_until_second = 0
    for seed in range(4301, 4331):
        shift, flags, identity, _ = world.generate(seed, "shift")
        reversal, repeats, other, _ = world.generate(seed, "reversal")
        assert identity == other and flags == repeats
        for cutoff in (30, 90):
            a = [q for q in shift["jobs"] if q["release"] < cutoff]
            b = [q for q in reversal["jobs"] if q["release"] < cutoff]
            if cutoff == 30:
                assert a == b
            if a == b and cutoff == 90:
                hidden_until_second += 1
                first, _ = events.simulate(shift, flags.__getitem__, "candidate")
                second, _ = events.simulate(reversal, repeats.__getitem__, "candidate")
                assert first["reviews"] == second["reviews"]
                assert [r for r in first["actions"] if r[0] < cutoff] == [
                    r for r in second["actions"] if r[0] < cutoff]
    assert 0 < hidden_until_second < 30


@pytest.mark.parametrize("name", planning.METHODS)
def test_replacing_future_does_not_change_prefix(name):
    data, flags, _, _ = world.generate(4302, "shift")
    d, stats = events.simulate(data, flags.__getitem__, name)
    assert (d, stats) == events.simulate(dict(data, jobs=data["jobs"][::-1]), flags.__getitem__, name)
    for t in (30, 90, 241):
        changed = deepcopy(data)
        for q in changed["jobs"]:
            if q["release"] >= t:
                q.update(release=599, skill=2, minutes=1, due=600)
        known = {i for start, j, i in d["actions"] if start + data["jobs"][i]["minutes"] < t}
        alt, _ = events.simulate(changed, lambda i: flags[i] if i in known else not flags[i], name)
        assert [a for a in d["actions"] if a[0] < t] == [a for a in alt["actions"] if a[0] < t]
        assert [r for r in d["reviews"] if r["at"] <= t] == [r for r in alt["reviews"] if r["at"] <= t]


def test_gate_and_two_review_certificates():
    for z in (22, 23, 31, 55, 85):
        x = planning.review("candidate", (z,), [])
        check.certify([z], x)
        for n in (0, 29, 30, 59, 60, 65, 66, 90):
            observed = (z, n//2, n-n//2)
            y = planning.review("candidate", observed, [], x)
            check.certify(observed, x, y)
            assert x + y <= 24
            assert planning.review("staged", observed, [], 12) == (12 if z >= 23 and n >= 60 else 0)
    with pytest.raises(ValueError, match="regret"):
        check.certify([55], 24)
    for counts in [(0, 1), (True,), (-1,), (751,)]:
        with pytest.raises(ValueError):
            planning.review("candidate", counts, [])


def test_independent_policy_enumeration():
    # Enumerate all 140 contingent policies (x, y_if_early, y_if_late), not a fixed pair.
    schedules = [(x, y) for x, y in product(range(0, 25, 4), repeat=2) if x+y <= 24]
    assert len(schedules) == 28
    for z in (23, 52, 95):
        table = {(x, y, e): check.proxy([z], e, x, y) for x, y in schedules for e in [True, False]}
        lower = {e: min(table[x, y, e] for x, y in schedules) for e in [True, False]}
        rules = [(max(table[x, u, True]-lower[True], table[x, v, False]-lower[False]), x)
                 for x, u in schedules for xx, v in schedules if xx == x]
        assert len(rules) == 140
        assert planning.min_regret((z,), None) == min(rules)[1]
        for (x, y, e), expected in table.items():
            assert Fraction(*planning.losses((z,), planning.PATHS[int(not e)], x, y)) == expected


def tiny(rows, repeats=(), name="baseline"):
    data = dict(staff=[3, 0, 1, 2]*17, rework_delay=12, history=[],
                jobs=[dict(id=i, release=r, skill=k, minutes=p, due=d)
                      for i, (r, k, p, d) in enumerate(rows)])
    return events.simulate(data, repeats.__contains__, name)


def test_tiny_break_and_repeat_edges():
    # First specialist's mandatory break is [150,165).
    d, m = tiny([(130, 0, 20, 150)])
    assert d["actions"] == [[130, 1, 0]] and m["score"] == 1
    d, m = tiny([(131, 0, 20, 151)])
    assert d["actions"] == [[131, 5, 0]] and m["score"] == 1
    assert events.remaining(150, 0, 1) == events.remaining(164, 0, 1) == 0
    assert events.remaining(165, 0, 1) == 195
    d, m = tiny([(572, 0, 10, 599)], (0,))
    assert [row[0] for row in d["actions"]] == [572, 594]
    assert m["repeat_min"] == 5 and m["score"] == .95 and m["max_wait_min"] == 0
    d, m = tiny([(590, 0, 10, 600)], (0,))
    assert d["queue"] == [0] and m["repeat_pending"] == 1 and m["score"] == -.75
    assert tiny([(590, 0, 11, 600)])[1]["score"] == -.25
    assert tiny([])[1]["score"] == 0


def test_small_exhaustive_dispatch_counterexample():
    # All but one of the late staff available to skill 0 are occupied until closing.
    # At minute 570 there are 13 specialists and 12 flexible workers on that shift.
    blockers = [(569, 0, 31, 600)] * 24
    tasks = [(570, 0, 30, 589), (570, 0, 10, 590), (570, 0, 10, 591)]
    scores = []
    for order in permutations(tasks):
        now = 570
        ok = 0
        for _, _, m, due in order:
            if now + m <= 600:
                now += m
                ok += int(now <= due)
        scores.append(ok)
    assert scores == [0, 0, 2, 2, 2, 2]
    d, m = tiny(blockers + tasks)
    assert m["on_time"] == len(blockers) and d["queue"] == [25, 26]
    assert m["on_time"] < len(blockers) + max(scores)


def test_auditor_independent_and_forgeries(sample):
    r = sample["shift"]
    with patch.object(api, "run", side_effect=AssertionError), \
         patch.object(events, "simulate", side_effect=AssertionError), \
         patch.object(planning, "review", side_effect=AssertionError), \
         patch.object(planning, "min_regret", side_effect=AssertionError):
        assert api.audit(r) == []
    changed = deepcopy(r)
    d = changed["decisions"]
    d["baseline"]["actions"].pop()
    d["reference"]["starts"][17] = 240
    d["old_candidate"]["reviews"][0]["observed"][0] += 1
    d["staged"]["rework"].pop()
    d["candidate"]["reviews"][0]["moved"] = 4
    d["threshold"]["actions"][0][1] = True
    changed["methods"]["delayed"]["score"] += .01
    assert {e.split(":")[0] for e in api.audit(changed)} == set(planning.METHODS)
    for key in ("world_hash", "input_hash", "scenario", "seed", "n", "methods", "decisions"):
        assert api.audit({**r, key: None})
    assert api.audit(None) and api.audit({})
    data, flags, _, _ = world.generate(4301, "base")
    for key in ("history", "rework_delay"):
        with pytest.raises((KeyError, ValueError)):
            events.simulate({k: v for k, v in data.items() if k != key}, flags.__getitem__, "candidate")


@pytest.mark.parametrize("seed,scenario", [(True, "base"), (-1, "shift"), (4301, "unknown"), (None, "base")])
def test_invalid_inputs(seed, scenario):
    with pytest.raises(ValueError):
        api.run(seed, scenario)


def test_reference_schedule_lookup_for_every_count():
    history = world.generate(4301, "base")[0]["history"]
    for a in range(751):
        moved = planning.review("reference", (a,), history)
        witness = dict(reviews=[dict(at=30, observed=[a], moved=moved),
                                dict(at=90, observed=[a, 0, 0], moved=0)],
                       starts=[0]*17 + [60]*moved + [240]*(51-moved),
                       actions=[], queue=[], rework=[])
        check.verify_plan("reference", [{"release": 0}]*a, witness)


def test_grid_calendar_and_break_tampering(sample):
    data, flags, _, _ = world.generate(4301, "shift")
    d, m = events.simulate(data, flags.__getitem__, "grid", frozen=(8, 16))
    check.replay("grid", data, flags, d, m, pair=(8, 16))
    for pair in ((8, 20), (2, 4), (True, 4), (-4, 4)):
        with pytest.raises(ValueError):
            events.simulate(data, flags.__getitem__, "grid", frozen=pair)
    r = deepcopy(sample["shift"])
    for name, d in r["decisions"].items():
        row = d["actions"][0]
        row[0] = events.pause(row[1], d["starts"][row[1]])
    assert len(api.audit(r)) == len(planning.METHODS)


def test_break_even_domain_and_paired_summary():
    from .analysis import describe, line
    assert line(-33, 3, [0, 1, 10])["root"] == 11
    assert line(-33, 3, [0, 1], upper_bound=1)["root"] is None
    assert line(5, 1, [0, 1])["root"] is None
    assert line(0, 0, [0, 1])["root"] is None
    assert describe([0, 0])["ci95"] is None
    row = describe([1, 2, 3, -1, 0])
    assert (row["wins"], row["ties"], row["losses"]) == (3, 1, 1)
    assert row["p10"] == -.6 and row["median"] == 1 and row["mean"] == 1


def test_development_lock_and_evidence():
    import csv
    from hashlib import sha256
    from .evidence import HERE, SEEDS, CASES, locks, wire
    assert json.loads((HERE/"lock.json").read_bytes()) == locks()
    with (HERE/"days.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [(int(r["seed"]), r["scenario"]) for r in rows] == [
        (i, s) for i in SEEDS for s in CASES]
    for r in rows:
        assert r["disclaimer"] == world.NOTICE
        for name in ("candidate", "reference", "threshold", "staged", "delayed"):
            gap = float(r["best_score"]) - float(r[name+"_score"])
            assert gap >= -1e-8 and gap == pytest.approx(float(r["regret_"+name]))
        if r["seed"] == "4301":
            record = api.run(4301, r["scenario"])
            assert sha256(wire(record)).hexdigest() == r["record_hash"]
