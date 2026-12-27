"""Contracts for dominance, adverse inputs and interrupted planners."""

from __future__ import annotations

from copy import deepcopy
from json import dumps, loads
from random import Random

import pytest

from dispatch import audit, optimizer
from dispatch.test_optimizer import random_campaign

from . import cases, exact, review, solve, solver


def check(p, mode="guard"):
    untouched = deepcopy(p)
    fresh = optimizer.solve(p)
    result, record = solver.run(p, mode=mode, strict=True)
    assert untouched == p and result["score"] >= fresh["score"]
    payload = loads(dumps([result, record], allow_nan=False))
    r = review.verify(p, *payload, reference=fresh)
    assert r["reference_checked"] and r["basis"] != "degraded"
    assert r["upper"] >= result["score"]
    if mode == "compare":
        assert r["v0_called"] and result["ceiling"] <= fresh["ceiling"]
    return result, record


def test_adverse_101():
    p = cases.exchange()
    result, record = check(p)
    assert result["score"] == 10_074_999 and result["rows"] == [[1, None], [150, None]]
    assert record["summary"]["basis"] == "optimal"
    assert not record["summary"]["v0_called"]
    assert result["status"] == "FEASIBLE"
    r, rec = check(p, "compare")
    assert rec["summary"]["winner"] == "v0" and r["rows"] == result["rows"]
    assert solve(p) == result


def test_sparse_complements_fall_outside_both_neighbourhoods():
    p = cases.last_place(3)
    x, r = check(p, "compare")
    assert x["score"] == 10_089_995
    assert review.exact_score(p, "sparse") == x["score"]
    assert r["summary"]["basis"] == "optimal"


def test_limited_frontier_remains_honest_when_the_candidates_are_not_optimal():
    p = cases.last_place(48)
    x, r = check(p)
    optimum = 163_086_710
    assert x["score"] <= optimum <= r["summary"]["upper"]
    if x["score"] < optimum:
        assert r["summary"]["basis"] == "compared"


def test_zero_reserve_and_prior_do_not_duplicate_a_person():
    p = cases.remote([(0, 20), (5, 100), (5, 100), (11, 100)], 10)
    p["capacity"][2] = 3
    p["offers"].append(dict(p["offers"][0], gain=30, channel=2))
    p["prior"] = [[0, None], [1, None]]
    p["blocked"] = [1]
    p["penalties"] = [600, 200, 50]
    for method in ("grid", "sparse", "pair"):
        assert review.exact_score(p, method) == 120
    assert exact.try_solve(p)[2] == 120
    assert check(p)[0]["score"] == 120


def test_high_range_gcd_and_irregular_pair():
    p = cases.exchange(600, 12_000_000)
    assert exact.try_solve(p)[0] == "grid"
    p["offers"][-1]["reserve"] += 1
    p["budget"] += 1
    assert exact.try_solve(p) == ("pair", [[1, None], [599, None]], 10_074_999)
    assert review.exact_score(p, "pair") == check(p)[0]["score"] == 10_074_999


def test_specialists_refuse_mismatched_domains():
    for kind in ("pair", "grid", "sparse"):
        with pytest.raises(ValueError):
            review.exact_score(cases.phone(), kind)
    p = cases.remote([(0, 45)] * 7, 14, 4)
    with pytest.raises(ValueError):
        review.exact_score(p, "grid")
    with pytest.raises(ValueError):
        review.exact_score(p, "pair")
    assert exact.try_solve(p)[0] == "sparse"


def test_root_bound_skips_reference_but_comparison_always_runs(monkeypatch):
    p = cases.remote([(1, 8)], 1)
    runs = []
    original = optimizer.solve

    def spy(q):
        runs.append(1)
        return original(q)

    monkeypatch.setattr(solver.optimizer, "solve", spy)
    assert solve(p)["score"] == 8 and not runs
    assert solve(p, mode="compare")["score"] == 8 and runs == [1]


def test_unproved_reference_is_required_and_preserved_on_tie():
    p = cases.phone()
    x, rec = check(p)
    assert rec["summary"] == dict(winner="v0", price="v0", basis="compared", upper=60,
                                  v0_called=True)
    assert x["score"] == 40


def fail(*args, **kw):
    raise RuntimeError("simulated outage")


def test_unavailable_reference_marks_degraded_and_strict_raises(monkeypatch):
    p = cases.phone()
    monkeypatch.setattr(solver.optimizer, "solve", fail)
    x, rec = solver.run(p)
    assert x["strategy"] == "guard_v1_degraded" and rec["errors"] == ["v0"]
    assert review.verify(p, x, rec)["basis"] == "degraded"
    with pytest.raises(solver.ReferenceUnavailable):
        solver.run(p, strict=True)


def test_no_assurance_if_both_planners_fail(monkeypatch):
    p = cases.phone()
    monkeypatch.setattr(solver.optimizer, "solve", fail)
    monkeypatch.setattr(solver.challenger, "run", fail)
    x, rec = solver.run(p)
    assert x["rows"] == [] and x["strategy"] == "guard_empty_degraded"
    assert review.verify(p, x, rec)["basis"] == "degraded"


def test_invalid_candidate_does_not_enter_comparison(monkeypatch):
    p = cases.phone()
    monkeypatch.setattr(solver.challenger, "run", lambda *a, **kw: {"score": 100000000})
    x, rec = check(p)
    assert x["score"] == 40 and "v1" in rec["errors"] and "v1" not in rec["solutions"]


def test_incorrect_exact_answer_is_dropped(monkeypatch):
    p = cases.phone()
    monkeypatch.setattr(solver.exact, "try_solve", lambda q: ("grid", [[0, 0]], 40))
    _, rec = check(p)
    assert "specialist" in rec["errors"] and "grid" not in rec["solutions"]


def test_bad_tree_falls_back_to_comparison(monkeypatch):
    monkeypatch.setattr(solver.challenger, "witness", lambda *a: {"split": False})
    _, rec = check(cases.phone())
    assert "tree" in rec["errors"] and rec["summary"]["v0_called"]


@pytest.mark.parametrize("key", ["missing", "bound", "summary", "forged", "status", "tree"])
def test_tampered_records_are_rejected(key):
    p = cases.phone()
    x, record = solver.run(p, mode="compare")
    if key == "missing":
        del record["solutions"]["v0"]
    if key == "bound":
        record["checks"][0]["upper"] = 40
    if key == "summary":
        record["summary"]["basis"] = "optimal"
    if key == "forged":
        record["solutions"]["v0"]["strategy"] = "forged"
    if key == "status":
        x["status"] = "BOUND_MET"
    if key == "tree":
        record["checks"][0]["tree"]["upper"] -= 1
    with pytest.raises(ValueError):
        review.verify(p, x, record, reference=optimizer.solve(p))


def test_best_price_can_come_from_a_lower_scoring_strategy(monkeypatch):
    p = cases.phone()
    ref = optimizer.solve(p)
    weaker = dict(ref, rows=[], score=0, strategy="baseline")
    looser = dict(ref, proof=dict(budget=0, capacity=[0, 0, 0], staff=[0]), ceiling=80)
    monkeypatch.setattr(solver.optimizer, "solve", lambda q: weaker)
    monkeypatch.setattr(solver.challenger, "run", lambda q, stats: looser)
    x, rec = solver.run(p, mode="compare")
    assert rec["summary"]["winner"] == "v1" and rec["summary"]["price"] == "v0"
    assert x["score"] == 40 and x["ceiling"] == 60
    review.verify(p, x, rec, reference=weaker)


def test_independent_random_digital_and_multi_channel_oracle():
    for seed in range(80):
        rng = Random(seed)
        p = cases.remote([(rng.randint(0, 8), rng.randint(1, 12)) for _ in range(5)], 12)
        p["capacity"][2] = rng.randint(0, 5)
        p["offers"] += [dict(o, channel=2, reserve=rng.randrange(5), gain=rng.randrange(15))
                        for o in p["offers"]]
        p["prior"] = [[i, None] for i in range(5) if rng.random() < .4]
        p["penalties"] = [rng.randint(0, 10), rng.randint(0, 10), 5]
        answer = audit.oracle(p)
        name, rows, score = exact.try_solve(p)
        assert score == review.exact_score(p, name) == answer
        for mode in ("guard", "compare"):
            result, record = check(p, mode)
            assert result["score"] == answer == record["summary"]["upper"]
    for seed in range(120):
        p = random_campaign(seed, 1 if seed < 60 else 80_000_000)
        x, r = check(p)
        assert x["score"] <= audit.oracle(p) <= r["summary"]["upper"]


@pytest.mark.parametrize("mode", ["guard", "compare"])
@pytest.mark.parametrize("outage", [RuntimeError, TimeoutError, None])
def test_candidate_input_mutation_is_isolated_even_when_an_error_occurs(monkeypatch, mode, outage):
    p = cases.phone()
    before = deepcopy(p)
    fresh = optimizer.solve(p)

    def corrupt(q, *, stats):
        q["capacity"][0] = 0
        q["staff"][0]["skills"].append(1)
        if outage:
            raise outage("fault")
        return optimizer.solve(q)

    monkeypatch.setattr(solver.challenger, "run", corrupt)
    x, record = solver.run(p, mode=mode, strict=True)
    assert p == before and x["score"] == 40 and record["errors"] == ["v1"]
    assert record["solutions"]["v0"] == fresh
    review.verify(p, x, record, reference=fresh)


@pytest.mark.parametrize("outage", [RuntimeError, TimeoutError, None])
def test_reference_mutation_rejected_without_poisoning_candidate(monkeypatch, outage):
    p = cases.phone()
    before = deepcopy(p)
    fresh = optimizer.solve(p)

    def corrupt(q):
        q["staff"][0]["minutes"] = 0
        if outage:
            raise outage("fault")
        return fresh

    monkeypatch.setattr(solver.optimizer, "solve", corrupt)
    x, record = solver.run(p, mode="compare")
    assert p == before and x["score"] == 40 and record["errors"] == ["v0"]
    assert review.verify(p, x, record)["basis"] == "degraded"
    with pytest.raises(solver.ReferenceUnavailable):
        solver.run(p, mode="compare", strict=True)
    assert p == before


def test_specialist_changes_only_its_copy_even_when_boolean_equals_zero(monkeypatch):
    p = cases.phone()

    def corrupt(q):
        q["budget"] = False

    monkeypatch.setattr(solver.exact, "try_solve", corrupt)
    x, rec = solver.run(p, strict=True)
    assert x["score"] == 40 and type(p["budget"]) is int
    assert rec["errors"] == ["specialist"]
    review.verify(p, x, rec)


def test_bad_inputs_and_unknown_mode():
    p = cases.phone()
    with pytest.raises(ValueError):
        solve(dict(p, budget=True))
    with pytest.raises(ValueError):
        solve(p, mode="unknown")
