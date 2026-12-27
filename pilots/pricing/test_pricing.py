"""Direct checks, counterexamples and tampering tests on the development cohort only."""

from __future__ import annotations

import copy
import json

import lab  # sets one thread before importing NumPy
import numpy as np
import pytest

from projects.P02 import model as original
from projects.P02.market import Market, catalog
from . import api, policy
from .audit import Ledger
from .design import FIXED, METHODS, N, NOMINAL, PLAN, SHOCKS, digest, population
from .score import score


@pytest.fixture(scope="module")
def base():
    return api.run(4601,"base")


def tiny():
    return dict(id=np.array([0,1,2]), income=np.array([5200.,15000.,65000.]),
                balance=np.array([15000.,45000.,120000.]), segment=np.arange(3),
                activity=np.array([.1,.45,.9]), digital=np.array([0.,.45,.95]),
                spend=np.array([1100.,4500.,28000.]))


def test_reference_and_fixed_are_exactly_p02(base):
    x, _ = population(4601)
    for name, algorithm in [("baseline",original.baseline),("reference",original.solve)]:
        expected = algorithm(x,{})
        assert base["decisions"][name] == expected["rows"]
        assert base["methods"][name]["forecast"] == pytest.approx(expected["objective"],abs=1e-7)
    assert base["certificate"]["indices"]["baseline"] == FIXED
    assert base["certificate"]["guarded_count"] == 4*4*13


def test_tiny_grid_against_uncached_exhaustion():
    x = tiny()
    menus, proof = policy.plan(x)
    original_grid = list(original.assortments({}))
    assert len(original_grid) == 1872
    assert all(policy.rows(i)==r for i,r in enumerate(original_grid))
    # No use of the production score grid or verifier when constructing this oracle.
    sheet = []
    for state in PLAN:
        n = len(x["id"])
        mass = np.take(state.mass,x["segment"])
        mass *= n/mass.sum()
        m = Market(dict(x, balance=x["balance"]*state.balance), {"usage":state.usage},
                   demand=state.demand, sensitivity=np.take(state.beta,x["segment"]))
        sheet.append([float(mass @ m.individual([m.offer(r) for r in menu])[0])
                      for menu in original_grid])
    y = np.array(sheet)
    floors = y.min(axis=0)
    regrets = (y.max(axis=1)[:,None]-y).max(axis=0)
    assert np.allclose(y.max(axis=1), proof["ceilings"], rtol=0,atol=1e-7)
    guard = np.array([policy.accessible(i) for i in range(1872)])
    for name, goal in [("worst",floors),("reference",y[0]),("candidate",-regrets),
                       ("guard", np.where(guard,-regrets,-np.inf))]:
        assert menus[name] == original_grid[int(np.argmax(np.round(goal,6)))]


def test_single_profile_outside_and_waiver():
    x = {k:v[:1] for k,v in tiny().items()}
    m, mass = policy.market(x,NOMINAL)
    row = catalog({})[0][4]
    offer = m.offer(row)
    assert offer.waived.tolist() == [True]
    assert offer.fee.tolist() == [0.]
    assert mass.tolist() == [1.]
    d = dict(x,balance=x["balance"]-.01)
    assert Market(d,{}).offer(row).fee[0] == 300
    assert m.forecast([]) == pytest.approx(0, abs=1e-10)
    # Two packages compete for the same probability mass and incur two fixed costs.
    rows = policy.rows(FIXED)
    shared = m.forecast(rows)
    separate = sum(m.forecast([r]) for r in rows)
    # Compute cannibalization directly by the difference of reciprocal denominators.
    a, b = [m.offer(r) for r in rows]
    z = m.z0 + a.weight + b.weight
    cross = -a.weight*b.weight/z * ((a.profit-m.old)/(m.z0+a.weight)
                                    +(b.profit-m.old)/(m.z0+b.weight))
    assert shared - separate == pytest.approx(float(cross[0]), abs=1e-10)
    assert shared < separate
    assert Ledger(x,NOMINAL).detail(FIXED)["score"] == pytest.approx(m.forecast(rows))


def test_fee_can_destroy_profit():
    x = {k:v[:1] for k,v in tiny().items()}
    m = Market(dict(x,balance=np.zeros(1)),{"elasticity":3.})
    low, high = (dict(catalog({})[0][0],fee=f) for f in (15.,39.))
    assert m.offer(high).profit[0] > m.offer(low).profit[0]  # conditional on buying
    assert m.forecast([high]) < m.forecast([low])  # lower take-up


def test_no_future_or_group_input(base, monkeypatch):
    x, future = population(4601)
    unknown = dict(x, hidden=future, watch=np.ones(N), outcome=np.arange(N), scenario="shift")
    assert policy.plan(unknown) == (base["decisions"],base["certificate"])
    assert digest(x) == digest(unknown) == base["input_hash"]
    order = np.arange(N)[::-1]
    assert policy.plan({k:v[order] for k,v in x.items()}) == policy.plan(x)
    x2 = dict(x, balance=x["balance"]+.01)
    assert digest(x2) != digest(x)
    for tag in ("shift","reversal"):
        other = api.run(4601,tag)
        for field in ("input_hash","decisions","certificate"):
            assert base[field] == other[field]
        assert other["methods"] != base["methods"]
    def new_market(seed):
        known, hidden = population(seed)
        hidden["demand"] = np.full(N,.25)
        hidden["sensitivity"] = np.full(N,2.)
        return known,hidden
    monkeypatch.setattr(api,"population",new_market)
    perturbed = api.run(4601,"base")
    assert perturbed["decisions"] == base["decisions"]
    assert perturbed["methods"] != base["methods"]


def test_independence_and_bad_reports(base,monkeypatch):
    def blocked(*args,**kwargs):
        raise AssertionError("auditor called a pricing engine")
    for module, key in ((api,"run"),(api,"score"),(api,"plan"),(policy,"grid"),
                        (Market,"offer"),(Market,"individual")):
        monkeypatch.setattr(module,key,blocked)
    assert api.audit(json.loads(json.dumps(base,allow_nan=False))) == []
    for path,bad in [
        (("decisions","candidate",0,"waiver"),1234.),
        (("decisions","candidate",0,"benefit"),True),
        (("decisions","guard",0,"tier"),1.0),
        (("methods","candidate","score"),float("nan")),
        (("methods","candidate","violations"),False),
        (("methods","guard","watch_high_fee_pct"),-1.),
        (("methods","reference","watch_mass"),float("inf")),
        (("methods","reference","legacy"),-1.),
        (("methods","worst","forecast"),-500000.),
        (("certificate","grid_size"),1000),
        (("certificate","indices","reference"),-1),
        (("certificate","ceilings",1),0.),
        (("input_hash",),"0"*64), (("scenario",),"reversal"), (("n",),True),
    ]:
        copy_ = copy.deepcopy(base)
        obj = copy_
        for item in path[:-1]:
            obj = obj[item]
        obj[path[-1]] = bad
        assert api.audit(copy_), path
    for broken in [None,True,0,[],{},{"seed":0,"scenario":None},dict(base, secret=0)]:
        assert api.audit(broken)


def test_feasible_but_dominated_forgery(base):
    forged = copy.deepcopy(base)
    for field in ("decisions","methods"):
        forged[field]["candidate"] = copy.deepcopy(base[field]["reference"])
    for field in ("indices","values"):
        forged["certificate"][field]["candidate"] = base["certificate"][field]["reference"]
    assert "dominated" in api.audit(forged)[0]


@pytest.mark.parametrize("tag",tuple(SHOCKS))
def test_replay_conservation_and_bounds(tag):
    report = api.run(4602,tag)
    assert api.audit(json.loads(json.dumps(report,allow_nan=False))) == []
    assert report == api.run(4602,tag)
    vals = report["methods"]
    for name in METHODS:
        r = vals[name]
        assert r["violations"] == 0
        assert r["new_customers"] + r["legacy"]+r["unbundled"]+r["inactive"] == pytest.approx(N)
        assert r["tier1"]+r["tier2"]+r["tier3"] == pytest.approx(r["new_customers"])
        assert r["watch_mass"]+r["other_mass"] == pytest.approx(N)
        assert r["lost_waiver"]+r["waived"] <= r["new_customers"]+1e-8
        assert r["watch_high_fee_pct"] <= r["watch_uptake_pct"] <= 100
        assert r["plan_regret"] >= vals["candidate"]["plan_regret"]-1e-6
        assert r["forecast"] <= vals["reference"]["forecast"]+1e-6
        assert r["plan_floor"] <= vals["worst"]["plan_floor"]+1e-6
        assert r["watch_lost_waiver"]+r["other_lost_waiver"] == pytest.approx(r["lost_waiver"])
        assert sum(r[z+"_mass"]*r[z+"_fees_per_profile_k"] for z in ("watch","other")) == pytest.approx(r["fees_k"])


def test_missing_group_report_is_null():
    x = tiny()
    x["income"][:] = 50000.
    menus, certificate = policy.plan(x)
    result = score(x,NOMINAL,None,menus,certificate)
    assert result["candidate"]["watch_mass"] == 0
    assert result["candidate"]["watch_high_fee_pct"] is None


@pytest.mark.parametrize(("seed","tag"),[(True,"base"),(1.0,"base"),(-1,"shift"),
                                           (2**64,"shift"),(4601,None),(4601,"other")])
def test_domain(seed,tag):
    with pytest.raises(ValueError):
        api.run(seed,tag)

