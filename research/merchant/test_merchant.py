"""Original tests for the registered study. Use development seeds or tiny examples only."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from itertools import combinations_with_replacement, product

import numpy as np
import pytest

from . import BUDGET, METHODS, N, SCENES
from . import allocator, audit, books, experiment, trial, world

C = (0, 1, 2, 3, 2, 4, 6)


def simple(q=.5):
    credit = np.zeros((1,90,2), dtype=int)
    credit[0,-2:,1] = 16*20+7  # each 1,000 thousand VND
    debit = credit.copy()
    debit[0,-1,1] = 0
    mask = np.ones((1,90), dtype=bool)
    mask[0,-1] = False
    return world.Panel(np.array([1]), np.array([0]), np.array([.5]), np.array([.25]),
                       np.array([True]), np.array([0]), np.ones((1,91), dtype=bool),
                       np.zeros((1,90), dtype=int), credit, debit, mask, np.asarray([q]))


@pytest.mark.parametrize("cap", (0, 1, 2, 3, 4, 6, 9, 11, 15, 18))
def test_exact_tiny(cap):
    rng = np.random.default_rng(4)
    for _ in range(5):
        v = rng.integers(-8, 12, (3, 7))
        v[:,0] = 0
        ok = rng.random(3) < .73
        plans = ((sum(v[i,a] for i,a in enumerate(choice)), choice)
                 for choice in product(range(7), repeat=3)
                 if all(a==0 or ok[i] for i,a in enumerate(choice))
                 and sum(C[a] for a in choice) <= cap)
        value, chosen = min(plans, key=lambda pair: (-pair[0], pair[1][::-1]))
        out, score = allocator.exact(v, ok, cap)
        assert score == value and out == chosen
        assert audit.optimality(v, ok, cap, out) == value


def test_greedy_trap_and_auditor():
    v = np.array([[0., 6., 10., -1., -1., -1., -1.]])
    feasible = np.ones(1, dtype=bool)
    assert allocator.greedy(v, feasible, 2) == (1,)
    assert allocator.exact(v, feasible, 2) == ((2,), 10.)
    with pytest.raises(ValueError):
        audit.optimality(v, feasible, 2, (1,))
    v[0,4] = 10
    with pytest.raises(ValueError, match="Tie"):
        audit.optimality(v, feasible, 2, (4,))


@pytest.mark.parametrize("row,allow,budget", [([0, 0], 1, 1), ([1, 0], True, 1),
                                                  ([0, np.nan], True, 1), ([0, 12], True, -1)])
def test_bad_problem(row, allow, budget):
    with pytest.raises(ValueError):
        allocator.exact([row], [allow], budget)


@pytest.mark.parametrize("a,ok,b", [(7,True,2), (True,True,2), (3,False,6), (6,True,5)])
def test_bad_decision(a,ok,b):
    with pytest.raises(ValueError):
        audit.feasible([a], [ok], b)


def test_matching_collision_and_duplicates():
    slots = tuple(combinations_with_replacement([0, 16, 17, 34, 64], 2))
    pairs = list(product(slots, repeat=2))
    plus, minus = np.array(pairs).transpose(1,0,2)[:, None]
    ground = np.array([sum((key//16)*50*v for key,v in (Counter(a) & Counter(b)).items())
                       for a,b in pairs])
    credits, matched = allocator.receipts(plus, minus)
    np.testing.assert_array_equal(matched[0], ground)
    np.testing.assert_array_equal(audit.match(plus, minus)[0], ground)
    assert (matched <= credits).all()


def test_inverse_observation_estimate_and_false_positive():
    x = simple()
    z = allocator.project(x)
    denominator = world.season(x.region, np.arange(-89,1)).sum()
    assert z["bank"][0][0] * denominator == pytest.approx(2000.)
    assert z["reference"][0][0] * denominator == pytest.approx(1000.)
    assert z["candidate"][0][0] == z["covered"][0][0] == 0.
    # If both are genuine and the match is accidental, both corrections are too severe.
    y = replace(x, coverage=np.ones(1), covered=np.ones_like(x.covered))
    zz = allocator.project(y)
    for a,b in zip(zz["candidate"], zz["reference"]):
        np.testing.assert_array_equal(a,b)
    # Exact expectation before truncation under independent observation.
    draws = [sum(a*b for a,b in zip((400., 500.), coin))/.5 for coin in product((0,1), repeat=2)]
    assert np.mean(draws) == 900 and np.mean(np.minimum(draws, 900.)) < 900
    with pytest.raises(ValueError):
        simple(q=0)
    with pytest.raises(ValueError):
        replace(x, covered=np.zeros_like(x.covered))
    blank = replace(x, on=np.zeros_like(x.on), credit=np.zeros_like(x.credit),
                    debit=np.zeros_like(x.debit))
    assert all(not np.any(a) for pair in allocator.project(blank).values() for a in pair)


def test_account_by_hand():
    sales = np.array([[40., 0.]])
    inside = np.array([[60., 0.]])
    circulating = np.array([[20., 0.]])
    rho = np.array([.75])
    b = books.daily_book(sales, inside, circulating, rho)
    assert b["credits"].tolist() == [[100., 20.]]
    assert b["debits"].tolist() == [[80., 0.]]
    assert b["released"].tolist() == [[0., 10.]]
    assert b["balance"].tolist() == [[20., 30.]]
    assert b["balance"].sum() == 40*1.75-20
    b = books.daily_book(0*sales, inside, 0*circulating, rho)
    assert not b["balance"].any()
    b = books.daily_book(0*sales, inside, circulating, rho)
    assert b["balance"].sum() == -20
    with pytest.raises(ValueError):
        books.daily_book(sales, inside, np.array([[1., 1.]]), rho)
    with pytest.raises(ValueError):
        books.daily_book(sales*np.nan, inside, circulating, rho)


def test_terminal_extension_and_post_support_counts():
    x = simple()
    a = np.zeros((1,90))
    sales = a.copy()
    sales[0,[-1,-2,-3]] = 100.
    # One fixed rank per day just above natural activation and below any supported arm.
    p0 = .07+.4*.25+.15*.5
    f = world.Tapes(sales,0*a,0*a, a+p0+.001, np.ones(1))
    values = books.counterfactuals(x, f, "stable")
    item, path = books.settle(x, f, values, [1], 1)
    assert item["natural"] == 0 and item["retained"] == item["active"] == item["newly_active"] == 1
    assert item["after_gain"] == pytest.approx(item["score"]+15)
    assert item["after_gain"] == pytest.approx(.45 + .04/365*100*(3+2*.66+.66**2))
    assert path["sale_days_post"].sum() == 3
    assert abs(item["score"]) > 10 and item["score"] < 0
    identical = replace(f, propensity=0*a)
    item, _ = books.settle(x, identical, books.counterfactuals(x,identical,"stable"), [1],1)
    assert item["score"] == -15 and item["active"] == item["newly_active"] == 0
    assert item["no_extra"] == item["natural"] == item["observed"] == 1


def test_planning_separation_and_counterfactual_pairing(monkeypatch):
    x, hidden = world.prepare(5802)
    first = allocator.plan(x)
    assert tuple(first) == METHODS
    digest = x.digest()
    second = world.reveal(x, hidden)
    stable = world.scene(second, "stable")
    cycling = world.scene(second, "cycling")
    reversal = world.scene(second, "switch")
    assert stable.propensity is cycling.propensity is reversal.propensity
    np.testing.assert_array_equal(stable.loop+stable.sales, reversal.sales)
    assert not reversal.loop.any()
    old = books.activation(x, stable, "stable")
    np.testing.assert_array_equal(old, books.activation(x, reversal, "switch"))
    assert not (books.activation(x, cycling, "cycling") & ~old).any()
    hidden.circulating[:] = True
    hidden.demand[:] = 0
    assert allocator.plan(x) == first and digest == x.digest()
    calls = []
    original = allocator.plan
    reveal = world.reveal

    def decide(inputs):
        assert not calls and type(inputs) is world.Panel and not hasattr(inputs,"rng")
        calls.append("plan")
        return original(inputs)

    def future(inputs, hidden):
        assert calls == ["plan"]
        calls.append("reveal")
        return reveal(inputs, hidden)

    monkeypatch.setattr(allocator, "plan", decide)
    monkeypatch.setattr(world, "reveal", future)
    assert trial.make_record(5802)["input_hash"] == digest
    assert calls == ["plan", "reveal"]


@pytest.fixture(scope="module")
def sample():
    return trial.run(5801)


def test_no_solver_in_review(monkeypatch,sample):
    def blocked(*a,**kw):
        raise AssertionError("Not an independent verification")

    for module, fn in ((trial, "make_record"), (trial,"run"), (books,"exact"),
                       (books, "counterfactuals"), (books,"daily_book"), (allocator,"plan"),
                       (allocator,"price"), (allocator,"exact"), (world,"scene")):
        monkeypatch.setattr(module, fn, blocked)
    assert trial.audit(sample) == []


@pytest.mark.parametrize("mode", ["tamper", "cash", "bound", "relabel", "score", "choice", "forged",
                                  "dropped", "phase", "tariff", "invalid", "nan", "bool", "extra"])
def test_tamper_record(sample,mode):
    r = deepcopy(sample)
    d = r["worlds"]["stable"]
    if mode == "tamper":
        r["input_hash"] = "x"
    elif mode == "cash":
        d["daily"]["candidate"]["balance"][89] += .01
    elif mode == "bound":
        d["perfect"] = [0]*N
    elif mode == "relabel":
        r["worlds"]["switch"], r["worlds"]["cycling"] = r["worlds"]["cycling"], r["worlds"]["switch"]
    elif mode == "score":
        d["methods"]["candidate"]["score"] += 1e-4
    elif mode in ("choice","forged"):
        r["choices"]["candidate"] = [0]*N
        if mode == "forged":
            r["actions_hash"] = sha256(trial.canonical(r["choices"])).hexdigest()
    elif mode == "dropped":
        del d["methods"]["reference"]
    elif mode == "phase":
        r["phase"] = "evaluation"
    elif mode == "tariff":
        r["tariff"][1]["cost_k"] = 0
    elif mode == "invalid":
        r["seed"] = -1
    elif mode == "nan":
        d["methods"]["uniform"]["score"] = float("nan")
    elif mode == "bool":
        d["daily"]["none"]["balance"][0] = False
    elif mode == "extra":
        r["future"] = True
    assert trial.audit(r)


def test_seed_integrity_and_aggregation():
    dv, ev = (set(trial.seeds(k)) for k in ("development","evaluation"))
    assert dv == set(range(5801,5813)) and len(ev) == 100
    assert set.isdisjoint(dv,ev) and min(ev) >= 2**39 and max(ev) < 2**40
    with pytest.raises(ValueError):
        trial.identify(1)
    p = experiment.paired([5801,5802,5803], [2.,-2.,0.])
    assert p["wins"] == p["ties"] == p["losses"] == 1 and p["p_two_sided"] == 1
    assert p["sd"] == 2 and p["ci95"][1] == pytest.approx(4.3026527297*2/np.sqrt(3))
    with pytest.raises(ValueError):
        experiment.paired([1,1],[2.,1.])
    base = dict(misdirected=1, selected=2, active=1, retained=0, spend=20, newly_active=0)
    pooled = experiment.average([base,dict(base, active=2,spend=10)])["pooled"]
    assert pooled["cost_per_active"] == 10 and pooled["cost_per_retained"] is None

