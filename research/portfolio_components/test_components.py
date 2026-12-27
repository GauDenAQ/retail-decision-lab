"""Check the new decision procedure against tiny integral oracles and raw ledgers."""

from copy import deepcopy
from itertools import product
import json
from random import Random

import pytest

from dispatch import audit, optimizer
from dispatch.opt_model import Campaign, Prices
from research.portfolio_solver import cases as prior_cases, solver as portfolio

from . import cases, frontier, review, solver
from .limits import Budget, DEFAULT, Interrupted, Limits


def _root(p, units):
    campaign = Campaign(p)
    price = Prices(campaign, units)
    return dict(rows=[], proof=price.proof, score=campaign.base, ceiling=price.ceiling,
                strategy="empty", status="BOUND_MET" if campaign.base == price.ceiling else "FEASIBLE")


def _propose(p, x, method):
    result = method(p, x, Budget())
    if result is None:
        return x
    rows, score = result
    assert score > x["score"]
    z = dict(x, rows=rows, score=score,
             status="BOUND_MET" if score == x["ceiling"] else "FEASIBLE")
    audit.audit(p, z)
    return z


def _small(rng):
    """Prior staff credentials must hold but their current minutes may have vanished."""
    n = rng.randrange(1, 8)
    p = dict(n=n, capacity=[rng.randint(0, n) for _ in range(3)], budget=rng.randint(0, 25),
             offers=[], staff=[], prior=[], blocked=[], penalties=[rng.randint(0, 9) for _ in range(3)])
    for s in range(rng.randrange(5)):
        p["staff"].append(dict(region=rng.randrange(2), minutes=rng.choice([0, 12, 19, 29, 37, 60]),
                               skills=sorted(rng.sample(range(3), rng.randint(1, 3)))))
    for i in range(n):
        if rng.random() < .15:
            p["blocked"].append(i)
        region = rng.randrange(2)
        possible = []
        allowed = [(k, c) for k in range(3) for c in range(3) if k != 2 or not c]
        for k, c in rng.sample(allowed, rng.randrange(5)):
            j = len(p["offers"])
            p["offers"].append(cases._entry(i, k, c, region, rng.randint(-12, 12), rng.randrange(11)))
            if c:
                possible.append([j, None])
            else:
                possible += [[j, s] for s, w in enumerate(p["staff"])
                             if w["region"] == region and k in w["skills"]]
        if possible and rng.random() < .55:
            p["prior"].append(rng.choice(possible))
    return p


@pytest.mark.parametrize("pattern", ["zero", "tied", "arbitrary", "large"])
def test_finite_problem_against_exhaustive_search(pattern):
    rng = Random(7404)
    improved = 0
    for _ in range(160):
        p = _small(rng)
        before = deepcopy(p)
        optimal = audit.oracle(p)
        count = 4 + len(p["staff"])
        units = {"zero": [0]*count, "tied": [10**6]*count,
                 "arbitrary": [rng.randint(0, 10**6) for _ in range(count)],
                 "large": [10**18]*count}[pattern]
        start = _root(p, units)
        optimum = _propose(p, start, frontier.improve)
        assert optimum["score"] == optimal
        assert review.proves(p, optimum)
        assert review.proves(p, start) == (start["score"] == optimal)
        if optimal > start["score"]:
            improved += 1
            alternate = _propose(p, start, frontier.recover)
            assert start["score"] <= alternate["score"] <= optimal
        assert p == before
    assert improved >= 20


def test_varied_incumbents_and_extreme_mixed_prices():
    rng = Random(7405)
    nonempty = 0
    for k in range(3000):
        p = _small(rng)
        oracle = audit.oracle(p)
        x = _root(p, [rng.choice([0, 1, 321446, 10**6, 10**18])
                      for _ in range(4 + len(p["staff"]))])
        if k % 3 == 1:
            for j, item in enumerate(p["offers"]):
                if (item["channel"] and p["capacity"][item["channel"]]
                        and item["client"] not in p["blocked"] and item["reserve"] <= p["budget"]):
                    rows = [[j, None]]
                    score = Campaign(p).score(rows)
                    x = dict(x, rows=rows, score=score,
                             status="BOUND_MET" if score == x["ceiling"] else "FEASIBLE")
                    nonempty += 1
                    break
        audit.audit(p, x)
        y = _propose(p, x, frontier.improve)
        assert y["score"] == oracle and review.proves(p, y)
        assert review.proves(p, x) == (x["score"] == oracle)
    assert nonempty > 500


def test_nonpositive_raw_calls_and_worker_assignment():
    p = dict(n=3, budget=1, capacity=[2, 2, 0],
             staff=[dict(region=0, skills=[0, 1], minutes=m) for m in (0, 29)],
             prior=[[0, 0], [1, 1], [2, None]], blocked=[2], penalties=[600, 200, 50],
             offers=[cases._entry(0, 0, 0, 0, -15, 1), cases._entry(1, 1, 0, 0, -40),
                     cases._entry(2, 1, 1, 0, 10**9), cases._entry(1, 0, 1, 0, -5)])
    x = _propose(p, _root(p, [0]*6), frontier.improve)
    assert x["score"] == -105 == audit.oracle(p)
    assert x["rows"] == [[0, 1], [1, 1]]
    assert review.proves(p, x)


def test_large_integers_and_zero_values():
    p = prior_cases.remote([(10**9, 10**9)]*8 + [(0, 0), (0, -10**9)], 10**11, cap=7)
    x = _propose(p, _root(p, [10**18]*4), frontier.improve)
    assert x["score"] == 7*10**9
    assert review.proves(p, x)


def test_packed_acceptance_is_exact_coordinatewise():
    caps = {0: 10**11, 1: 1, 3: 0, 4: 29}
    shift, masks, bias, flags = frontier._words(caps)
    keys = list(caps)
    for left in product(*[(0, v//2, v) for v in caps.values()]):
        for right in product(*[(0, v//2, v) for v in caps.values()]):
            expected = all(a+b <= caps[k] for k, a, b in zip(keys, left, right))
            total = sum((a+b) << shift[k] for k, a, b in zip(keys, left, right))
            assert (not ((total + bias) & flags)) == expected
            if expected:
                for key, a, b in zip(keys, left, right):
                    assert (total >> shift[key]) & masks[key] == a+b


def test_threshold_includes_one_dong_gain():
    p = prior_cases.remote([(1, 2), (1, 1)], 1, 2)
    x = dict(_root(p, [0]*4), score=1, rows=[[1, None]])
    audit.audit(p, x)
    y = _propose(p, x, frontier.improve)
    assert y["score"] == 2 and review.proves(p, y) and not review.proves(p, x)


@pytest.mark.parametrize("kind", ["regions", "quota", "odd", "client", "history", "all"])
def test_known_links_even_with_unhelpful_prices(kind):
    p = cases.linked(kind)
    expected = cases.linked_value(p)
    meter = Budget()
    x = _root(p, [0]*(4+len(p["staff"])))
    rows, score = frontier.improve(p, x, meter)
    assert score == expected
    y = dict(x, rows=rows, score=score)
    assert review.proves(p, y)
    if kind == "regions":
        assert meter.stats["components"] == 5
    if kind == "all":
        assert meter.stats["components"] == 1


def test_phone_counterexample_recovered_with_secondary_proof():
    p = cases.switch()
    original = deepcopy(p)
    logging = {}
    x, r = solver.run(p, stats=logging)
    old = portfolio.run(p, mode="guard", strict=True)
    plain = optimizer.solve(p)
    checked = review.verify(p, x, json.loads(json.dumps(r)), reference=plain, prior=old)
    assert x["score"] == 10_075_000
    assert x["score"] >= old[0]["score"] >= plain["score"]
    assert checked["upper"] == x["score"]
    assert x["proof"] == old[0]["proof"] and x["status"] == "FEASIBLE"
    assert x["rows"] == [[1, None], [600, None], [601, 0]]
    assert p == original


@pytest.mark.parametrize("k", [48, 64])
def test_compression_avoids_last_place_failures(k):
    p = prior_cases.last_place(k)
    x, evidence = solver.run(p)
    optimum = (k-1) * 3_400_000 - sum(range(k-1, 2*k-2)) + 3_290_000
    assert x["score"] == review.verify(p, x, evidence)["upper"] == optimum


def test_recovery_join_not_guessed_optimal():
    p = cases.proportional()
    stats = {}
    x, r = solver.run(p, stats=stats)
    assert stats["search"] == "states"
    assert stats["repair_counts"]["joins"] == 1
    assert x["score"] == 10_074_999 + (1 << 16) - 1
    assert review.verify(p, x, r)["basis"] == "optimal"


def test_sparse_thinning_and_honest_open_claim():
    p, known = cases.ragged(7401, 36)
    stats = {}
    x, r = solver.run(p, stats=stats)
    assert stats["repair_counts"]["thinned"] > 0
    assert r["plan"]["score"] <= x["score"] <= known <= review.verify(p, x, r)["upper"]
    assert r["summary"]["certificate"] == "open"
    assert stats["check"] == "states"
    assert x["status"] == "FEASIBLE"
    forged = deepcopy(r)
    forged["summary"].update(upper=x["score"], basis="optimal", certificate="separation")
    with pytest.raises(ValueError):
        review.verify(p, dict(x, strategy="components_dp_optimal"), forged)


def test_multidimensional_recovery_is_a_feasible_lower_bound():
    p = cases.mixed(7402)
    x = _root(p, [0]*(4+len(p["staff"])))
    meter = Budget()
    outcome = frontier.recover(p, x, meter)
    assert meter.stats["discarded"] > 0
    if outcome is not None:
        rows, score = outcome
        audit.audit(p, dict(x, rows=rows, score=score))


@pytest.mark.parametrize("field", ["seconds", "states", "links", "transitions", "actions"])
def test_reduction_limits_fail_closed(field):
    # Two identical calls can be disproved without reserving a single path.
    p = cases.switch() if field == "links" else prior_cases.phone()
    stats = {}
    x, r = solver.run(p, stats=stats, limits=Limits(**{field: 0}))
    assert x["score"] >= r["plan"]["score"]
    assert stats["search"] == ("clock" if field == "seconds" else field)
    review.verify(p, x, r)


@pytest.mark.parametrize("bad", [-1, True, .1])
def test_limit_schema(bad):
    with pytest.raises(ValueError):
        Limits(seconds=bad)
    with pytest.raises(ValueError):
        Budget(Limits(states=DEFAULT.states + 1))


def test_lying_search_does_not_replace_the_plan(monkeypatch):
    p = prior_cases.phone()
    monkeypatch.setattr(frontier, "improve", lambda *_: ([], 10**20))
    stats = {}
    x, r = solver.run(p, stats=stats)
    assert stats["search"] == "error" and x["score"] == r["plan"]["score"] == 40
    assert review.verify(p, x, r)["basis"] == "compared"


@pytest.mark.parametrize("failure", ["wrong_type", "throw", "v2"])
def test_immutable_even_on_failure(monkeypatch, failure):
    p = prior_cases.phone()
    snapshot = deepcopy(p)

    def corrupt(q, *_args, **_kwargs):
        q["capacity"][2] = False
        if failure == "throw":
            raise TimeoutError
        return None

    if failure == "v2":
        def bad(q, **_kwargs):
            q["capacity"][0] = 0
            raise RuntimeError
        monkeypatch.setattr(portfolio, "run", bad)
        with pytest.raises(RuntimeError):
            solver.run(p)
    else:
        monkeypatch.setattr(frontier, "improve", corrupt)
        x, r = solver.run(p)
        assert x["score"] == 40
        assert review.verify(p, x, r)["basis"] == "compared"
    assert p == snapshot and type(p["capacity"][2]) is int


def test_rejection_of_false_certificate_and_modified_price():
    p = cases.switch()
    x, r = solver.run(p)
    old = deepcopy(r["plan"])
    if old["score"] < x["score"]:
        forged = deepcopy(r)
        forged["summary"].update(winner="v2", upper=old["score"])
        with pytest.raises(ValueError):
            review.verify(p, dict(old, strategy="components_v2_optimal"), forged)
    r["summary"]["upper"] = False
    with pytest.raises(ValueError):
        review.verify(p, x, r)
    with pytest.raises(ValueError):
        review.verify(p, dict(x, score=x["score"]+1), r)


def test_deferred_verifier_keeps_feasible_improvement(monkeypatch):
    p = cases.switch()
    with monkeypatch.context() as tmp:
        def no_budget(*_):
            raise Interrupted("states")
        tmp.setattr(review, "proves", no_budget)
        x, r = solver.run(p)
    assert x["score"] == 10_075_000
    if r["plan"]["score"] < x["score"]:
        assert review.verify(p, x, r)["certificate"] == "open"


def test_strict_flag_and_external_reference():
    p = prior_cases.phone()
    with pytest.raises(ValueError):
        solver.run(p, strict=1)
    with pytest.raises(ValueError):
        solver.run(p, stats={"previous": 1})
    with pytest.raises(ValueError):
        solver.run(p, limits=object())
    x, r = solver.run(p)
    with pytest.raises(ValueError):
        review.verify(p, x, r, prior=({}, {}))
    with pytest.raises(ValueError):
        review.verify(p, x, r, reference=dict(r["plan"], strategy="fake"))
    assert solver.solve(p)["score"] == x["score"]


def test_independent_result_requires_typed_fields():
    p = prior_cases.remote([(1, 5)], 3)
    x, r = solver.run(p)
    y, e = portfolio.run(p, strict=True)
    assert review.verify(p, x, r, prior=(y, e))["v2_checked"]
    for fake in ([y, e], (dict(y, score=5.0), e), (dict(y, rows=[[False, None]]), e)):
        with pytest.raises(ValueError):
            review.verify(p, x, r, prior=fake)
