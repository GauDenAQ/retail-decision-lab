"""Failure injection for protected scheduling and independent certificate checks."""
from __future__ import annotations

from copy import deepcopy
import json

import pytest

from dispatch import optimizer
from research.portfolio_solver import cases, exact, review, solver
from research.scheduling import solver as challenger

from .controls import challenge, tiny
from .independent import canonical, inspect, stress_value


def fail(*args, **kwargs):
    raise RuntimeError("simulated interruption")


@pytest.mark.parametrize("mode", ["guard","compare"])
@pytest.mark.parametrize("phase", ["abort","finish","timeout","wrong_type"])
def test_mutation_in_challenger_is_isolated(monkeypatch,mode,phase):
    p = cases.phone()
    original = canonical(p)
    reference = optimizer.solve(p)
    def incorrect(q, stats):
        if phase == "wrong_type":
            # In Python False == 0. Object equality alone would not distinguish this.
            q["budget"] = False
            return reference
        q["capacity"][0] = 0
        if phase == "timeout":
            raise TimeoutError()
        if phase == "abort":
            raise RuntimeError("failed after mutating the quota")
        return optimizer.solve(q)
    monkeypatch.setattr(challenger,"run",incorrect)
    plan,book = solver.run(p,mode=mode,strict=True)
    assert original == canonical(p)
    assert plan["score"] == reference["score"] == 40
    assert book["summary"]["basis"] == "compared" and book["errors"] == ["v1"]
    review.verify(p,plan,book,reference=reference)


@pytest.mark.parametrize("mode", ["guard","compare"])
@pytest.mark.parametrize("mutate", [True,False])
def test_unproved_and_missing_v0(monkeypatch,mode,mutate):
    p = cases.phone()
    original = canonical(p)
    def unavailable(q):
        if mutate:
            q["staff"][0]["minutes"] = 0
        raise TimeoutError()
    monkeypatch.setattr(optimizer,"solve",unavailable)
    with pytest.raises(solver.ReferenceUnavailable):
        solver.run(p,mode=mode,strict=True)
    plan,book = solver.run(p,mode=mode,strict=False)
    assert plan["score"] == 40 and original == canonical(p)
    assert review.verify(p,plan,book)["basis"] == "degraded"


def test_both_missing_and_no_exact_proof(monkeypatch):
    p = cases.phone()
    monkeypatch.setattr(optimizer,"solve",fail)
    monkeypatch.setattr(challenger,"run",fail)
    with pytest.raises(solver.ReferenceUnavailable):
        solver.run(p,strict=True)
    x,r = solver.run(p)
    assert x["rows"] == [] and r["summary"]["basis"] == "degraded"
    assert set(r["errors"]) == {"v0","v1"}


def test_fallback_reference_outage_but_certified_optimum(monkeypatch):
    p = cases.remote([(2,6),(3,7)],3)
    monkeypatch.setattr(optimizer,"solve",fail)
    monkeypatch.setattr(challenger,"run",fail)
    x,r = solver.run(p,strict=True)
    assert x["score"] == stress_value(p) == 7
    assert review.verify(p,x,r)["basis"] == "optimal" and r["summary"]["v0_called"]
    assert set(r["errors"]) == {"v0","v1"}


def test_specialist_cannot_change_book(monkeypatch):
    p = cases.phone()
    original = canonical(p)
    ref = optimizer.solve(p)
    def bad(q):
        q["offers"].clear()
        return ("grid",[],0)
    monkeypatch.setattr(exact,"try_solve",bad)
    x,r = solver.run(p,strict=True)
    assert "specialist" in r["errors"]
    assert x["score"] == ref["score"] and canonical(p) == original
    review.verify(p,x,r,reference=ref)


@pytest.mark.parametrize("bad", [0,1,"true",None,1.0])
def test_reject_strict_impostor(bad):
    with pytest.raises(ValueError):
        solver.run(cases.phone(),strict=bad)


def test_compare_tie_prefers_v0(monkeypatch):
    p = cases.phone()
    ref = optimizer.solve(p)
    other = deepcopy(ref)
    other["rows"][0][0] = 1-ref["rows"][0][0]
    monkeypatch.setattr(challenger,"run",lambda q,stats:other)
    x,r = solver.run(p,mode="compare",strict=True)
    assert x["score"] == ref["score"] and x["rows"] == ref["rows"] != other["rows"]
    assert r["summary"]["winner"] == "v0"
    inspect(p,x,r,v0=ref,v1=other,mode="compare",optimum=40,witnessed=1)


def test_root_optimum_survives_different_tie(monkeypatch):
    p = cases.remote([(2,9),(2,9)],2,1)
    ref = optimizer.solve(p)
    other = deepcopy(ref)
    other["rows"][0][0] = 1-ref["rows"][0][0]
    assert ref["score"] == ref["ceiling"] == 9
    monkeypatch.setattr(challenger,"run",lambda q,stats:other)
    x,r = solver.run(p,strict=True)
    assert x["score"] == ref["score"] and x["rows"] != ref["rows"]
    assert not r["summary"]["v0_called"]
    assert review.verify(p,x,r,reference=ref)["basis"] == "optimal"


def test_bogus_reference_demonstrates_need_to_replay():
    p = cases.phone()
    original = optimizer.solve(p)
    x,r = solver.run(p,mode="compare",strict=True)
    # A valid, feasible zero-score singleton record is not proof v0 generated it.
    for plan in [x,*r["solutions"].values()]:
        plan.update(rows=[],score=0,status="FEASIBLE")
    r["checks"] = []
    assert not review.verify(p,x,r)["reference_checked"]
    with pytest.raises(ValueError):
        review.verify(p,x,r,reference=original)
    with pytest.raises(ValueError):
        inspect(p,x,r,v0=original,v1=challenger.solve(p),mode="compare")


def test_false_claim_without_support(monkeypatch):
    # A corrupted verifier is outside the planner error model. Its receipt
    # must be rejected on replay; the strict flag by itself is not a signature.
    p = cases.phone()
    reference = optimizer.solve(p)
    empty = dict(reference,rows=[],score=0,status="FEASIBLE")
    monkeypatch.setattr(challenger,"run",lambda q,stats:empty)
    def incorrect_check(*args,**kwargs):
        return dict(secondary_ceiling=0,proved=True,leaves=[dict(reason="enumerated")])
    monkeypatch.setattr(solver.certificate, "verify", incorrect_check)
    x,r = solver.run(p,strict=True)
    assert x["score"] < reference["score"] and r["summary"]["basis"] == "optimal"
    with pytest.raises(ValueError):
        # review imported the real verifier at module load and detects the discrepancy.
        review.verify(p,x,r,reference=reference)
    with pytest.raises(ValueError):
        inspect(p,x,r,v0=reference,v1=empty,optimum=40)


def test_witness_change_rejected(monkeypatch):
    p = cases.phone()
    ref = optimizer.solve(p)
    def fake(x,trace):
        return dict(proof=x["proof"],upper=x["score"])
    monkeypatch.setattr(challenger,"witness",fake)
    x,r = solver.run(p,strict=True)
    assert "tree" in r["errors"] and "v0" in r["solutions"]
    assert review.verify(p,x,r,reference=ref)["basis"] == "compared"


@pytest.mark.parametrize("limit", [0,-1,100001,True,1.0])
def test_wrong_certificate_range(limit):
    p = cases.phone()
    x,r = solver.run(p,strict=True)
    r["checks"][0]["limit"] = limit
    with pytest.raises(ValueError):
        review.verify(p,x,r,reference=optimizer.solve(p))


def test_unrecorded_limit_is_not_an_arithmetic_failure():
    p = cases.phone()
    v0 = optimizer.solve(p)
    v1 = challenger.solve(p)
    x,r = solver.run(p,strict=True)
    r["checks"][0]["limit"] = 1
    # The regular verifier accepts any valid verification budget giving the same bound.
    assert review.verify(p,x,r,reference=v0)["basis"] == "compared"
    with pytest.raises(ValueError,match="limit"):
        inspect(p,x,r,v0=v0,v1=v1,optimum=40)


@pytest.mark.parametrize("where", ["summary","record","method","date","phase"])
def test_inconsistent_record(where):
    p = cases.phone()
    v0 = optimizer.solve(p)
    x,r = solver.run(p,strict=True)
    if where == "summary":
        r["summary"]["upper"] -= 1
    if where == "record":
        r["solutions"]["v0"]["score"] += 1
    if where == "method":
        x["strategy"] = x["strategy"].replace("compared","optimal")
    if where == "date":
        r["checks"][0]["timestamp"] = 1
    if where == "phase":
        r["checks"][0]["upper"] = False
    with pytest.raises(ValueError):
        review.verify(p,x,r,reference=v0)


def test_stress_formula_independently_verified():
    cases_seen = set()
    for name,p,known in cases.stress():
        assert name not in cases_seen and stress_value(p) == known
        cases_seen.add(name)
    assert len(cases_seen) == 21


def test_exact_controls():
    out = tiny(12)
    assert out["counts"]["cases"] == 24
    assert out["counts"]["compare_different_tie"] == 0
    assert out["counts"]["compare_v0"] == 24


@pytest.mark.parametrize("mode", ["guard","compare"])
def test_silent_reference_mutation_after_computation(monkeypatch,mode):
    p = cases.phone()
    before = canonical(p)
    solve = optimizer.solve
    def contaminate(q):
        valid = solve(q)
        q["offers"][0]["product"] = False
        return valid
    monkeypatch.setattr(optimizer,"solve",contaminate)
    with pytest.raises(solver.ReferenceUnavailable):
        solver.run(p,mode=mode,strict=True)
    assert canonical(p) == before


def test_degraded_is_outside_the_reference_floor():
    p = cases.phone()
    ref = optimizer.solve(p)
    x,r = solver.run(p)
    del r["solutions"]["v0"]
    r["summary"].update(winner="v1", price="v1", basis="degraded")
    r["errors"].append("v0")
    r["checks"] = []
    x = dict(r["solutions"]["v1"],strategy="guard_v1_degraded")
    r["summary"]["upper"] = x["ceiling"]
    assert review.verify(p,x,r,reference=ref)["basis"] == "degraded"
    with pytest.raises(ValueError):
        inspect(p,x,r,v0=ref,v1=challenger.solve(p))


def test_cut_at_budget_and_quota_boundaries():
    for budget in (0,1,2,3,4):
        for cap in range(4):
            p = cases.remote([(0,1),(2,6),(2,6)],budget,cap)
            best = stress_value(p)
            result,book = solver.run(p,strict=True)
            assert best == result["score"] <= book["summary"]["upper"]
            review.verify(p,result,book,reference=optimizer.solve(p))


def test_rounding_cannot_create_a_free_offer():
    p = cases.remote([(500_000_000,10**9),(500_000_001,10**9-1)],10**9,2)
    for expected in (10**9,2*10**9-1):
        value = stress_value(p)
        assert expected == value and solver.solve(p,strict=True)["score"] == value
        p["budget"] += 1


def test_public_stress_formulas_cover_a_nonoptimal_compared_schedule():
    p = cases.last_place(64)
    optimum = stress_value(p)
    x,r = solver.run(p,strict=True)
    assert r["summary"]["basis"] == "compared"
    assert x["score"] < optimum <= r["summary"]["upper"]


def test_independent_positive_call_can_disable_the_grid():
    closed, mixed = challenge()
    assert closed["guard"]["points"] == closed["optimum"] == 10_074_999
    assert mixed["optimum"] == closed["optimum"] + 1
    for m in ("guard","compare"):
        assert mixed[m]["points"] == mixed["v0"] == mixed["v1"] == 5_200_001
        assert mixed[m]["basis"] == "compared" and mixed[m]["v0_called"]

