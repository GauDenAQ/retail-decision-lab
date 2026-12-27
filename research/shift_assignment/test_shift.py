from copy import deepcopy
import csv
import io
import json

import pytest

from . import api, market, nominal, plan


@pytest.mark.parametrize("case", ["deadline", "locked", "spill"])
def test_hand_cases(case):
    r = api.example(case)
    assert api.audit(json.loads(market.encode(r))) == []
    base, best = (r["methods"][k] for k in ("baseline", "candidate"))
    if case == "deadline":
        assert [base["score"], best["score"]] == [105000, 135000]
        assert best["on_time"] == 1
        assert r["decisions"]["candidate"]["routes"] == [[1, 0]]
        assert r["proof"]["ceiling"] == 135000
    elif case == "locked":
        assert all(q["score"] == 118000 for q in r["methods"].values())
        assert best["owner_fee"] == 18000 and best["change_fee"] == 6000
        assert best["queue_fee"] == 8000 and best["late_fee"] == 0
        assert best["moves"] == best["switches"] == 1
        assert [q["reason"] for q in best["items"]] == ["active", "absence", "no_skill"]
        assert r["problem"]["locked"][0][-1] is None
        assert best["items"][0]["end_planned"] == 25 and best["items"][0]["end"] == 20
        assert r["decisions"]["candidate"]["nominal"] == 38000
    else:
        assert r["decisions"]["candidate"]["expected"] == 137600
        assert r["decisions"]["baseline"]["expected"] == 130000
        assert [base["score"], best["score"]] == [150000, 100000]
        assert best["items"][1]["reason"] == "guard"
        assert best["queued"] == best["guarded"] == 1
        assert best["overtime"] == 0
    rows = list(csv.DictReader(io.StringIO(api.export_csv(r))))
    assert len(rows) == 4 * r["n"]
    assert sum(int(row["net"]) for row in rows if row["method"] == "candidate") == best["score"]


def test_protected_prefix_and_event_order():
    p, times = market.golden("locked")
    # Finishing precisely at the cut counts as complete. Staff cannot take another item.
    p["locked"][0][-1] = p["cut"]
    times[0] = p["cut"]
    d = api.decide(p)[0]
    metrics = api.score(p, times, d)
    assert all(k["items"][0]["phase"] == "done" for k in metrics.values())
    assert all(q["routes"][0] == [] for q in d.values())
    # Same observation of a busy employee, different unobserved end.
    p, _ = market.golden("locked")
    p["absent"] = []
    first = api.decide(p)
    one = api.score(p, [20, 20, 40], first[0])
    two = api.score(p, [25, 20, 40], first[0])
    assert one["candidate"]["items"][0]["end"] != two["candidate"]["items"][0]["end"]
    with pytest.raises(ValueError, match="Duration"):
        api.score(p, [16, 20, 40], first[0])
    assert first == api.decide(p)


def test_guard_does_not_consult_hidden_duration_and_accepts_exact_end():
    p, _ = market.golden("spill")
    p["jobs"].append(dict(p["jobs"][0], id=2, minutes=10))
    p["horizon"] = 70
    # Two long preceding jobs may overrun their common 5-minute buffer.
    p["jobs"][1]["minutes"] = 30
    d = {"manual": dict(routes=[[0, 1, 2]])}
    a = api.score(p, [30, 35, 5], d)["manual"]
    b = api.score(p, [30, 35, 15], d)["manual"]
    assert a == b and a["items"][2]["reason"] == "guard"
    assert a == api.score(p, [30, 35, None], d)["manual"]
    # If the last job takes its exact upper bound to the end, it may start.
    c = api.score(p, [20, 35, 15], d)["manual"]
    assert c["items"][2]["end"] == 70 and c["overtime"] == 0


def test_zero_time_and_timeout_paths(monkeypatch):
    p, times = market.golden("deadline")
    result = api.decide(p, seconds=0, passes=0)
    r = api.assemble(None, "deadline", "gold", p, times, result)
    assert not api.audit(r)
    assert r["diagnostics"]["p07"] == "TIME_LIMIT_FEASIBLE"
    assert r["diagnostics"]["nominal"]["mip"] == "limit"
    assert r["decisions"]["candidate"] == r["diagnostics"]["screen"]

    def fail(*a, **kw):
        raise RuntimeError("offline fallback")

    monkeypatch.setattr(market.p07, "solve", fail)
    monkeypatch.setattr(nominal, "milp", fail)
    monkeypatch.setattr(nominal, "linprog", fail)
    r = api.example("deadline")
    assert r["diagnostics"]["p07"] == "error"
    assert r["diagnostics"]["nominal"]["lp"] == r["diagnostics"]["nominal"]["mip"] == "error"
    assert not api.audit(r)
    assert r["methods"]["candidate"]["score"] == 135000


def test_interaction_and_replay_have_identical_information(monkeypatch):
    records = {s: api.run(19701, s, "smoke") for s in market.SCENARIOS}
    assert len({market.digest(r["problem"]["locked"]) for r in records.values()}) == 1
    for field in ("input_hash", "decisions_hash", "problem", "decisions", "proof"):
        assert records["slowdown"][field] == records["cluster"][field]
    assert records["slowdown"]["methods"] != records["cluster"]["methods"]

    def forbidden(*args, **kwargs):
        pytest.fail("auditor called a solver or main scorer")

    for obj, names in ((market.p07, ("greedy", "solve", "evaluate")), (api, ("decide", "simulate", "run")),
                       (nominal, ("solve", "linprog", "milp", "certificate")),
                       (plan.Board, ("expected", "nominal")), (market, ("prepare",))):
        for name in names:
            monkeypatch.setattr(obj, name, forbidden)
    for r in records.values():
        assert api.audit(r) == []
        for m in r["methods"].values():
            assert m["on_time"] + m["late"] + m["queued"] == r["n"]
            assert m["overtime"] == m["violations"] == 0
            assert m["queued"] >= m["guarded"]
            assert m["moves"] + m["retained"] + m["cancelled"] == sum(map(len, r["problem"]["prior"]))


def test_tamper_even_if_rehashed():
    original = api.example("deadline")
    for fields, value in (
        (("methods", "baseline", "score"), 1),
        (("methods", "reference", "items", 0, "worker"), False),
        (("decisions", "candidate", "expected"), 129001),
        (("decisions", "candidate", "queue"), [0]),
        (("decisions", "reference", "routes"), [[0, 0]]),
        (("decisions", "reference", "status"), "OPTIMAL"),
        (("problem", "jobs", 1, "due"), 100),
        (("proof", "prices", 1), -1),
        (("proof", "ceiling"), 134999),
        (("proof", "staff", 0), 0.5),
        (("diagnostics", "search", "accepted"), 1),
        (("diagnostics", "search", "checked"), 0),
        (("diagnostics", "nominal", "lp"), "empty"),
        (("diagnostics", "nominal", "edges"), 2),
        (("diagnostics", "search", "rounds", 0, "examined"), 0),
        (("diagnostics", "seconds"), 0.0),
    ):
        r = deepcopy(original)
        item = r
        for f in fields[:-1]:
            item = item[f]
        item[fields[-1]] = value
        r["input_hash"] = market.digest(r["problem"])
        r["decisions_hash"] = market.digest(r["decisions"])
        assert api.audit(r), fields
    r = api.example("locked")
    for source in ("mip", "p07"):
        bad = deepcopy(r)
        bad["diagnostics"]["nominal"]["region_sources"][0] = source
        assert api.audit(bad)
    r["decisions"]["candidate"]["routes"][1].append(0)
    r["decisions_hash"] = market.digest(r["decisions"])
    assert api.audit(r)
    with pytest.raises(ValueError):
        api.export_csv(r)


def test_invalid_input_empty_and_extremes():
    p, _ = market.golden("locked")
    before = deepcopy(p)
    api.decide(p)
    assert p == before
    for patch in (dict(seed=19701), dict(future=[123]), dict(locked=[]),
                  dict(locked=[[0, 0, 0, 20]]), dict(absent=[False]),
                  dict(horizon=10**10), dict(locked=[[False, 0, 0, None]])):
        with pytest.raises(ValueError):
            api.decide(dict(p, **patch))
    for v in (-1, True, 1.23, 2**31):
        with pytest.raises(ValueError):
            api.run(v)
    for v in (-1, True, float("nan"), 6):
        with pytest.raises(ValueError):
            api.decide(p, seconds=v)
    empty = dict(p, jobs=[], staff=[], absent=[], prior=[], locked=[])
    plans, bounds, _ = api.decide(empty)
    assert bounds["ceiling"] == 0 and all(d["nominal"] == 0 for d in plans.values())
    p.update(absent=[0, 1])
    decisions = api.decide(p)[0]
    assert all(d["queue"] == [1, 2] for d in decisions.values())
