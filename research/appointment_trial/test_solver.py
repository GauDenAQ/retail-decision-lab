"""Independent counterexamples for the narrow SciPy 1.15.3 exception."""
from copy import deepcopy
from pathlib import Path

import pytest

from research.shift_assignment import api, market
from research.shift_assignment.plan import Board

from . import NOTICE, cases, journal, registry, runner, solver


def frozen():
    raw = Path(__file__).with_name("diagnostic.json").read_bytes().replace(b"\r\n", b"\n")
    doc = registry.decode(raw[:-1])
    assert doc["notice"] == NOTICE and doc["schema"] == "p07-appointment-diagnostic/1"
    a = doc["frozen"]
    assert doc["commitment"] == registry.digest(a)
    assert a["seed"] == 220950 and doc["scenario"] == "absence" and doc["profile"] == "small"
    return a


def check(a):
    p = market.prepare(220950, "absence", "small")[0]
    assert registry.digest(p) == a["input_hash"]
    solver.replay(p, a["decisions"], a["proof"], a["diagnostics"], a["solver"])


def test_exact_stored_incumbent_and_both_winning_and_losing_proposals():
    a = frozen()
    check(a)
    r = a["solver"]["regions"]
    assert a["solver"]["scipy"] == "1.15.3"
    assert r[1]["message"] == (
        "The HiGHS status code was not recognized. (HiGHS Status 16: Solution limit reached)")
    assert (r[1]["status"], r[1]["nodes"], r[1]["kind"]) == (4, 160, "limit")
    assert len(r[1]["x"]) == 42 and len(r[1]["chosen"]) == 14 and r[1]["source"] == "mip"
    assert r[2]["source"] == "baseline" and r[2]["chosen"]
    assert a["diagnostics"]["nominal"]["nodes"] == 161
    assert a["diagnostics"]["nominal"]["mip"] == "limit"
    b = Board(market.prepare(220950, "absence", "small")[0])
    # Rebuild columns and all capacity and deadline conditions by direct enumeration.
    columns = []
    for i in b.ids:
        for j in range(b.m):
            if (i, j) not in b.gain:
                continue
            if b.ready[j] + b.period[i] <= b.jobs[i]["due"] and b.gain[i, j] > 0:
                columns.append((i, j, True))
            if b.ready[j] + b.cap[j] > b.jobs[i]["due"] and b.gain[i, j] > b.loss[i]:
                columns.append((i, j, False))
    assert len(columns) == 121
    jobs = []
    for q in r:
        cols = [k for k, (_, j, _) in enumerate(columns) if b.staff[j]["region"] == q["region"]]
        assert all(abs(x-round(x)) <= 1e-6 and round(x) in (0, 1) for x in q["x"])
        assert [k for k, x in zip(cols, q["x"], strict=True) if round(x)] == q["chosen"]
        jobs.extend(columns[k] for k in q["chosen"])
    assert len({i for i, _, _ in jobs}) == len(jobs)
    for j in range(b.m):
        assert sum(b.period[i] for i, s, _ in jobs if s == j) <= b.cap[j]
        for d in {b.jobs[i]["due"] for i, s, u in jobs if s == j and u}:
            assert b.ready[j] + sum(b.period[i] for i, s, u in jobs
                                    if s == j and u and b.jobs[i]["due"] <= d) <= d


@pytest.mark.parametrize("key,bad", [
    ("message", solver.LIMIT + " "), ("message", solver.LIMIT.lower()),
    ("status", 1), ("status", 0), ("status", 3), ("status", 4.0),
    ("nodes", 159), ("nodes", 161), ("nodes", 160.0), ("nodes", None),
    ("x", None), ("x", []), ("x", [0.0] * 41), ("x", [0.5] * 42),
    ("x", [True] * 42), ("x", [float("nan")] * 42), ("x", [float("inf")] * 42),
    ("x", [1.0] * 42), ("x", [-2e-6] * 42), ("x", [1.000002] * 42),
    ("source", "p07"), ("chosen", []), ("region", 2), ("kind", "finished"),
])
def test_unrecognized_or_infeasible_return_is_fatal(key, bad):
    a = frozen()
    a["solver"]["regions"][1][key] = bad
    with pytest.raises(ValueError):
        check(a)


def test_losing_region_cannot_hide_bad_solution_even_with_fresh_digest():
    a = frozen()
    q = a["solver"]["regions"][2]
    assert q["source"] == "baseline"
    q["x"] = [1.0] * len(q["x"])
    p, durations = market.prepare(a["seed"], "absence", "small")
    r = api.assemble(a["seed"], "absence", "small", p, durations,
                     (a["decisions"], a["proof"], a["diagnostics"]))
    assert not api.audit(r)  # the original package cannot see unselected solution vectors
    w = dict(index=0, notice=NOTICE, record=r, commitment=registry.digest(a), solver=a["solver"],
             visible_sha256=a["visible_sha256"], choices=a["choices"],
             timing={k: 1 for k in (*cases.PLAN_TIMES, *cases.GRADE_TIMES)})
    with pytest.raises(solver.SolverFailure, match="ràng buộc"):
        cases.readback(w, 0, a["seed"])


def test_late_prefix_not_detectable_by_route_capacity_alone():
    p, _ = market.golden("deadline")
    for job in p["jobs"]:
        job["due"] = 25
    b = Board(p)
    edges, _, A, rhs = solver.model._matrix(b)
    assert b.check([[0, 1]]) == []
    assert b.period[0] + b.period[1] == 40 <= b.cap[0]
    x = [float(early) for _, _, early in edges]  # two early copies exceed the 25-minute prefix
    raw = dict(status=4, nodes=160, message=solver.LIMIT, x=x)
    with pytest.raises(solver.SolverFailure, match="ràng buộc nguyên"):
        solver._proposal(b, edges, A, rhs, 0, list(range(len(edges))), raw)
    x = [float(i == 0 and early) for i, _, early in edges]
    x[x.index(0.0)] = 1e-6
    ok, picked, r = solver._proposal(b, edges, A, rhs, 0, list(range(len(edges))), dict(raw, x=x))
    assert (ok, len(picked), r) == ("limit", 1, ((0,),))


def test_versions_proofs_and_counters_must_agree():
    a = frozen()
    for field, value in [("scipy", "1.15.4"), ("regions", a["solver"]["regions"][::-1])]:
        other = deepcopy(a)
        other["solver"][field] = value
        with pytest.raises(ValueError):
            check(other)
    for field, value in [("nodes", 160), ("mip", "finished"), ("edges", 0)]:
        other = deepcopy(a)
        other["diagnostics"]["nominal"][field] = value
        with pytest.raises(ValueError):
            check(other)
    for field, value in [("nodes", 160), ("status", 4), ("prices", [-1] * 144)]:
        other = deepcopy(a)
        other["solver"]["lp"][field] = value
        with pytest.raises(ValueError):
            check(other)
    a["proof"]["ceiling"] += 1
    with pytest.raises(ValueError):
        check(a)


def test_normal_timeout_paths_and_no_call_have_distinct_receipts():
    b = Board(market.golden("deadline")[0])
    edges, _, A, rhs = solver.model._matrix(b)
    no = dict(status=None, message=None, nodes=None, x=None)
    msg = "Time limit reached. (HiGHS Status 13: model_status is Time limit reached; primal_status is None)"
    timeout = dict(no, status=1, message=msg)
    all_cols = list(range(len(edges)))

    def proposal(q, cols=all_cols):
        return solver._proposal(b, edges, A, rhs, 0, cols, q)

    assert proposal(no, [])[0] == "empty"
    assert proposal(no)[0] == "skipped"
    assert proposal(timeout)[0] == "limit"
    assert proposal(dict(timeout, x=[0.0] * len(edges), nodes=0))[0] == "limit"
    for invalid in (dict(no, nodes=0), dict(no, status=0, message=solver.FINISHED),
                    dict(timeout, status=4), dict(timeout, status=True)):
        with pytest.raises(solver.SolverFailure):
            proposal(invalid)
    assert solver._status(timeout, None) == "limit"
    with pytest.raises(solver.SolverFailure):
        solver._status(dict(timeout, status=4, message=solver.LIMIT, nodes=160), None)


def test_failure_records_technical_fields_without_outcomes(tmp_path):
    a = frozen()
    a["solver"]["regions"][1]["x"][0] = 0.4
    with journal.session(tmp_path / "store", False, {}) as store:
        with pytest.raises(solver.SolverFailure):
            runner._capture(store, journal.PLAN, 0, check, a)
        issue = store.load(journal.FAILED, 0)
        info = issue["solver"]
        assert (info["part"], info["region"], info["status"], info["nodes"], info["width"]) == (
            "MIP", 1, 4, 160, 42)
        assert info["message"] == solver.LIMIT
        assert issue["file"] == "solver.py" and issue["line"] > 0
        assert not (set(info) & {"score", "fun", "x", "seed", "gain", "objective", "utility"})
        with pytest.raises(ValueError, match="điều tra"):
            store.progress(1)


def test_live_development_problem_checks_before_selecting():
    # A machine hitting an ordinary time limit first may have a different status.
    with registry.one_thread():
        saved = cases.decision(0, 220950)
        f = saved["frozen"]
        check(f)
        assert f["diagnostics"]["nominal"]["mip"] in ("finished", "limit")
        w = cases.grade(saved, 0, 220950)
        assert cases.readback(w, 0, 220950) == saved["commitment"]
