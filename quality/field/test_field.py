"""Adversarial, synthetic P09 and P13 checks restricted to development seeds."""

from copy import deepcopy

import numpy as np
import pytest

from .review import (
    LOADS,
    MODES,
    check_refill,
    check_shifts,
    fingerprint,
    queue_day,
    refill_day,
    verify_bundle,
)
from pilots.refill import api as refill, engine, policy, spec
from pilots.shifts import api as shifts, events, world


@pytest.fixture(scope="module")
def fleet():
    return {s: refill.run(4401, s) for s in MODES}


@pytest.fixture(scope="module")
def queue():
    return {s: shifts.run(4301, s) for s in MODES}


def test_replay_and_clock(fleet, queue):
    for study, b in (("shifts", queue), ("refill", fleet)):
        verify_bundle(study, b)
        for r in b.values():
            assert (refill if study == "refill" else shifts).audit(r) == []


@pytest.mark.parametrize("x,y", [("reference", "state"), ("simple", "naive")])
def test_f01_reject_swapped_labels(fleet, x, y):
    r = deepcopy(fleet["reversal"])
    assert r["methods"][x]["score"] != r["methods"][y]["score"]
    for table in ("methods", "decisions", "updates"):
        t = r[table]
        t[x], t[y] = t[y], t[x]
    assert refill.audit(r)
    with pytest.raises(AssertionError, match="Unbound opening"):
        verify_bundle("refill", {**fleet, "reversal": r})
    if x == "reference":
        # A recomputed digest cannot hide a fixed calendar that varies by path.
        for key, m in r["methods"].items():
            src = "baseline" if key == "baseline" else "reference"
            m["initial_hash"] = fingerprint(
                ["P13/opening/v1", r["input_hash"], key, src, r["decisions"][src]]
            )
        with pytest.raises(AssertionError, match="fixed schedule"):
            verify_bundle("refill", {**fleet, "reversal": r})


def test_f01_schema(fleet):
    assert refill.audit({**fleet["base"], "unknown": False})


@pytest.mark.parametrize(
    "fault", ["capacity", "trip", "late_feedback", "budget", "duplicate"]
)
def test_impossible_inventory(fleet, fault):
    r = deepcopy(fleet["shift"])
    name = "candidate"
    d, m, u = (r[t][name] for t in ("decisions", "methods", "updates"))
    if fault == "capacity":
        d[0][2] = 40
    if fault == "trip":
        m["transport_k"] -= 25
        m["score"] += 25
    if fault == "late_feedback":
        u[1]["observed"] = u[2]["observed"]
    if fault == "budget":
        u[2]["remaining"] += 1
    if fault == "duplicate":
        d.insert(0, d[0])
    with pytest.raises(AssertionError):
        check_refill(name, refill_day(4401), "shift", d, u, m)
    assert refill.audit(r)


def test_hidden_shortage_only_changes_realized_cost():
    data, _ = spec.public(4402)
    forecast, initial = policy.initial(data)
    # Every morning all available bundles are taken, whether demand equals
    # availability or exceeds it. Future signals must agree in both cases.
    qty = np.full((180, 14), 40, dtype=np.int64)
    left, right = [engine.evaluate(data, forecast, initial, qty + b) for b in (0, 7)]
    for k in LOADS:
        assert left["decisions"][k] == right["decisions"][k]
        assert left["updates"][k] == right["updates"][k]
        assert (
            left["methods"][k]["score"] - right["methods"][k]["score"]
            == 12 * 7 * 180 * 14
        )


@pytest.mark.parametrize(
    "fault", ["skill", "fee", "clock", "worker", "delay", "repeat"]
)
def test_shift_rules(queue, fault):
    r = deepcopy(queue["shift"])
    d, m = (r[t]["candidate"] for t in ("decisions", "methods"))
    days, _ = queue_day(4301)
    if fault == "skill":
        action = next(a for a in d["actions"] if a[0] < 60)
        action[1] = 1 + (days["shift"][action[2]][2] + 1) % 3
    if fault == "fee":
        m["score"] += m["option_cost"]
        m["total_cost"] -= m["option_cost"]
        m["option_cost"] = 0.0
    if fault == "clock":
        d["reviews"][1]["observed"][1] += 1
    if fault == "worker":
        d["starts"][42] = 120
    if fault == "delay":
        d["actions"][0][0] = -1
    if fault == "repeat":
        d["rework"].pop()
    with pytest.raises(AssertionError):
        check_shifts("candidate", days["shift"], d, m)
    assert shifts.audit(r)


def test_latent_flags_cannot_affect_early_service_or_reviews():
    data, _, _, _ = world.generate(4302, "shift")
    results = []
    for flag in (True, False):
        calls = []

        def reveal(i):
            calls.append(i)
            return flag

        d, _ = events.simulate(data, reveal, "candidate")
        assert sorted(calls) == sorted(set(a[2] for a in d["actions"]))
        results.append(d)
    a, b = results
    assert a["reviews"] == b["reviews"]
    assert a["starts"] == b["starts"]
    assert a["actions"] != b["actions"]
    first = min(q["release"] + q["minutes"] + 12 for q in data["jobs"])
    assert [x for x in a["actions"] if x[0] < first] == [
        x for x in b["actions"] if x[0] < first
    ]


def test_closing_minute_does_not_hide_an_unfinished_repeat():
    day, _, _, _ = world.generate(4302, "base")
    day["jobs"] = [dict(id=0, skill=0, release=590, due=600, minutes=10)]
    a, m = events.simulate(day, lambda _: True, "baseline")
    assert len(a["actions"]) == 1 and a["queue"] == a["rework"] == [0]
    assert m["on_time"] == 0 and m["score"] == -0.75 and m["max_wait_min"] == 0
    assert m["repeat_pending"] == 1 and m["repeat_min"] == 0
    _, m = events.simulate(day, lambda _: False, "baseline")
    assert m["on_time"] == 1 and m["score"] == 1


def test_same_minute_arrivals_and_rework_are_excluded():
    day, _, _, _ = world.generate(4302, "base")
    day["jobs"] = [
        dict(id=i, skill=0, release=t, due=600, minutes=10)
        for i, t in enumerate([0] * 22 + [30, 59, 60, 89, 90])
    ]
    trace, m = events.simulate(day, lambda _: True, "threshold")
    assert trace["reviews"] == [
        dict(at=30, observed=[22], moved=0),
        dict(at=90, observed=[22, 2, 2], moved=0),
    ]
    assert m["option_cost"] == 2.40 and m["move_cost"] == 0
