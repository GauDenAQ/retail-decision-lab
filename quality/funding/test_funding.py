"""Regression tests on development seeds only. No confirmation inputs."""
from copy import deepcopy
import json

import lab
import numpy as np
import pytest

from pilots.deposits import api as dep
from pilots.deposits.population import digest as dep_digest
from pilots.reserves import api as res
from pilots.reserves.contract import stamp
from retail_lab.world import make_world
from .deposits import DepositCheck
from .reserves import ReserveCheck

CASES = ("base","shift","reversal")


def json_record(x):
    return json.loads(json.dumps(x,allow_nan=False))


def fresh_hash(record):
    if record["n"]==3000:
        record["checksum"] = stamp({k:v for k,v in record.items() if k!="checksum"})
    else:
        record["decisions_hash"] = dep_digest(record["decisions"])
    return record


@pytest.fixture(scope="module")
def decisions():
    return {kind:{s:json_record(module.run(seed,s)) for s in CASES}
            for kind,module,seed in (("P03",dep,4501),("P04",res,4201))}


@pytest.mark.parametrize("scene",CASES)
def test_reconstruct_p03(decisions,scene):
    r = decisions["P03"][scene]
    assert dep.audit(r)==[]
    check = DepositCheck(4501)
    check.verify(r)
    for method in ("reference","candidate"):
        check.check_price_bound(r["decisions"][method]["certificate"],method=="candidate")


@pytest.mark.parametrize("scene",CASES)
def test_reconstruct_p04(decisions,scene):
    r = decisions["P04"][scene]
    assert res.audit(r)==[]
    assert ReserveCheck(4201).verify(r)>=-1e-7


@pytest.mark.parametrize(("kind","module","seed"),[("P03",dep,4501),("P04",res,4201)])
def test_decide_before_future(decisions,kind,module,seed,monkeypatch):
    original = decisions[kind]["base"]
    for r in decisions[kind].values():
        assert r["input_hash"] == original["input_hash"]
        assert r["decisions"] == original["decisions"]
        if kind=="P04":
            assert r["certificate"]==original["certificate"]

    def regenerated(n,s):
        assert s==seed
        world,future = make_world(n,s)
        future["demand"][:] = .37
        future["sensitivity"][:] = 1.89
        future["default"][:] = 1.45
        future["u"][:] = .92
        return world,future

    monkeypatch.setattr(dep if kind=="P03" else res.old,"make_world",regenerated)
    changed = json_record(module.run(seed,"base"))
    assert changed["input_hash"]==original["input_hash"]
    assert changed["decisions"]==original["decisions"]
    assert changed["methods"]["candidate"]["score"]!=original["methods"]["candidate"]["score"]


@pytest.mark.parametrize(("kind","module"),[("P03",dep),("P04",res)])
def test_bad_cash_or_scenario(decisions,kind,module):
    for key in ("score","violations","interest_k" if kind=="P03" else "fee_k"):
        report = deepcopy(decisions[kind]["base"])
        report["methods"]["candidate"][key] += 1
        assert module.audit(fresh_hash(report)), key
    r = deepcopy(decisions[kind]["shift"])
    r["scenario"] = "reversal"
    assert module.audit(fresh_hash(r))
    r = deepcopy(decisions[kind]["base"])
    r["methods"]["candidate"]["violations"] = False
    assert module.audit(fresh_hash(r))
    r = deepcopy(decisions[kind]["base"])
    if kind=="P04":
        r["certificate"]["upper_k"] += 100
    else:
        r["decisions"]["candidate"]["certificate"]["upper"] += 100
    assert module.audit(fresh_hash(r))



@pytest.mark.parametrize("target",["candidate","reference"])
def test_p03_reject_feasible_relabel_with_consistent_cash(decisions,target):
    r = deepcopy(decisions["P03"]["base"])
    source = "reference" if target=="candidate" else "candidate"
    book = DepositCheck(r["seed"])
    bad = r["decisions"][target]
    bad["rows"] = deepcopy(r["decisions"][source]["rows"])
    keys = [(row["group"],row["months"],row["bp"]) for row in bad["rows"]]
    amount = book.objective(keys,target=="candidate")
    assert bad["objective"]-amount>4000
    bad["objective"] = amount
    r["methods"][target] = json_record(book.settle(keys,"base",target=="candidate"))
    assert dep.audit(fresh_hash(r)), "Lower objective passed as a solved deposit model"


@pytest.mark.parametrize("action",["swap","copy","same_as_candidate","timeout","empty"])
def test_p04_reject_altered_policy_with_consistent_cash(decisions,action):
    r = deepcopy(decisions["P04"]["base"])
    if action=="timeout":
        r["methods"]["candidate"]["status"] = "TIME_LIMIT_FEASIBLE"
        r["certificate"] = dict(prices=None,upper_k=None)
    elif action=="empty":
        r["decisions"]["candidate"] = []
        kpis = ReserveCheck(4201).details([],"candidate","base")
        r["methods"]["candidate"] = json_record(dict(kpis,status="FEASIBLE"))
    else:
        for key in ("methods","decisions"):
            x = r[key]
            if action=="swap":
                x["scenario_v2"],x["baseline"] = x["baseline"],x["scenario_v2"]
            if action=="copy":
                x["baseline"] = deepcopy(x["fixed_10"])
            if action=="same_as_candidate":
                x["reference"] = deepcopy(x["candidate"])
    assert res.audit(fresh_hash(r)), action


def test_conservation_edge_cases():
    d = DepositCheck(4501)
    zero = d.settle([],"shift",False)
    assert zero["score"] == zero["contact_k"] == zero["reserved_k"] == 0
    with pytest.raises(AssertionError):
        d.settle([(1,3,10),(1,12,20)],"base",False)
    with pytest.raises(AssertionError):
        d.settle([(g,12,30) for g in np.unique(d.g).tolist()],"base",False)
    r = ReserveCheck(4201)
    assert r.details([],"candidate","base")["score"] == -.02*r.C
    with pytest.raises(AssertionError):
        r.details([1,1],"candidate","base")
    with pytest.raises(AssertionError):
        r.details(np.flatnonzero(r.review)[:61].tolist(),"candidate","base")
    actual = np.array([r.R+800,40000,40000,33550])
    assert actual.sum()-r.C == 500
    assert r.shortage(actual)==800



def test_p04_exact_replay_catches_a_close_but_distinct_feasible_decision(decisions):
    # This policy produces a feasible integer incumbent with an LP upper bound.
    # Feasibility plus an upper bound alone cannot establish provenance.
    record = deepcopy(decisions["P04"]["base"])
    book = ReserveCheck(4201)
    indices = record["decisions"]["candidate"]
    used = set(book.ids[indices])
    outgoing = min((j for j in indices if book.review[j]),key=book.gain.__getitem__)
    incoming = max((j for j in np.flatnonzero(book.review).tolist()
                    if book.ids[j] not in used and 0 < book.gain[j] < book.gain[outgoing]),
                   key=book.gain.__getitem__)
    replacement = sorted((set(indices)-{outgoing})|{incoming})
    record["decisions"]["candidate"] = replacement
    values = book.details(replacement,"candidate","base")
    record["methods"]["candidate"] = json_record(dict(values,status="FEASIBLE"))
    fresh_hash(record)
    # After consistent repricing, all arithmetic can still check out.
    book.verify(record)
    # The independent repeat here is in addition to, and separate from, audit().
    fresh = json_record(res.run(4201,"base"))
    assert fresh == decisions["P04"]["base"]
    assert 0 < fresh["methods"]["candidate"]["plan_value_k"]-values["plan_value_k"] < 1.
    assert fresh["input_hash"]==record["input_hash"]
    assert fresh["decisions"]!=record["decisions"]
    print("P04",outgoing,incoming,"audit issues",res.audit(record))

