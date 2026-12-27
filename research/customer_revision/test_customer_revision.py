from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from statistics import fmean

import numpy as np
import pytest

from . import NOTICE, journey, merchant
from . import experiment as exp
from .__main__ import main
from .verify import certificate, COST
from research.merchant import allocator, audit, trial, world


def test_empty_reservations_real_contact_and_tamper():
    old = journey.old.run(6101,"base",n=9,caps=(0,3))
    data = journey.run(6101,"base",n=9,caps=(0,3))
    assert old["decisions"]==data["decisions"]
    assert old["methods"]["candidate"]["reallocated"]==0
    assert data["methods"]["candidate"]["reallocated"]==1
    assert data["decisions"]["candidate"]["reserved"]==[]
    assert data["decisions"]["candidate"]["later"]==[[6,0,"chat"]]
    for k,v in (("reallocated",0),("reallocated",True),("score",99)):
        wrong = deepcopy(data)
        wrong["methods"]["candidate"][k]=v
        assert journey.audit(wrong)


@pytest.mark.parametrize("sc",("base","fast","null","late_harm"))
def test_regular_journey(sc):
    old = journey.old.run(6101,sc)
    data = journey.run(6101,sc)
    assert data["methods"]==old["methods"] and data["decisions"]==old["decisions"]
    assert journey.audit(json.loads(json.dumps(data)))==[]


def test_origin_only_day_and_duplicate_amounts():
    x,_ = world.prepare(5801)
    on,covered = np.zeros_like(x.on),np.ones_like(x.covered)
    on[:,1]=True
    credit = np.full_like(x.credit,1607)
    debit = credit.copy()
    debit[0,1,0]=0
    view = replace(x,on=on,covered=covered,credit=credit,debit=debit)
    filtered = merchant.planning_view(view)
    assert filtered.digest()!=view.digest()
    assert view.debit[0,0,0]==1607
    assert np.array_equal(filtered.credit,view.credit)
    assert np.array_equal(filtered.covered,view.covered)
    values,matched = allocator.receipts(filtered.credit,filtered.debit)
    assert values[0,0]==10000
    assert matched[0,:3].tolist()==[0,5000,0]
    assert matched[1,:3].tolist()==[0,10000,0]
    assert np.array_equal(matched,audit.match(filtered.credit,filtered.debit))
    prices = allocator.price(filtered)
    independent = audit.valuations(filtered)
    for k in prices:
        assert np.allclose(prices[k],independent[k],rtol=0,atol=1e-9)


def test_irregular_projection_and_strict_decision_threshold():
    x = np.array([[0.,5e-7,0.,0.,0.,0.,0.]])
    ok = np.ones(1,dtype=bool)
    assert audit.optimality(x,ok,1,[0])==5e-7
    with pytest.raises(ValueError,match="package"):
        certificate(x,ok,1,[0])
    assert certificate(x,ok,1,[1])==5e-7
    x[0,1]=1e-9
    assert certificate(x,ok,1,[0])==0
    with pytest.raises(ValueError):
        certificate(x,ok,1,[1])


def test_oracle_whole_tiny_menu():
    values = np.array([[0,2,5,6,5,-1,16],[0,-2,5,7,6,10,1],[0,3,4,6,6,10,12]],dtype=float)
    for allowed in (np.array([True]*3),np.array([False,True,True])):
        for budget in range(12):
            eligible = []
            for q in product(range(7),repeat=3):
                if any(a and not ok for a,ok in zip(q,allowed)) or sum(COST[a] for a in q)>budget:
                    continue
                eligible.append((-sum(values[i,a] for i,a in enumerate(q)),q[::-1]))
            best,rev = min(eligible)
            assert certificate(values,allowed,budget,rev[::-1])==-best
            assert allocator.exact(values,allowed,budget)==(rev[::-1],-best)


@pytest.fixture(scope="module")
def paired():
    return merchant.compare(5801)


def test_same_information_and_revised_ledger(paired):
    old,new,stats = paired
    assert stats["filtered_cells"]>0
    assert not trial.audit(old)
    assert not merchant.audit(json.loads(json.dumps(new)))
    assert old["input_hash"]==new["input_hash"]
    for name in ("gross","bank","uniform","none"):
        assert old["choices"][name]==new["choices"][name]
    for name in ("candidate","reference"):
        assert old["choices"][name]!=new["choices"][name]
    for s in old["worlds"]:
        assert old["worlds"][s]["perfect"]==new["worlds"][s]["perfect"]
    # The original validator tolerates a fractional day. The new one must reject it.
    raw = deepcopy(old)
    raw["worlds"]["stable"]["daily"]["none"]["sale_days"][0]=5e-7
    assert trial.audit(raw)==[]
    for key in ("sale_days","sale_days_post","returns"):
        wrong = deepcopy(new)
        wrong["worlds"]["stable"]["daily"]["none"][key][0]=5e-7
        assert merchant.audit(wrong)


def test_repriced_arm_and_lag_attacks(paired):
    _,new,_ = paired
    bad = deepcopy(new)
    bad["choices"]["candidate"] = bad["choices"]["reference"]
    bad["actions_hash"] = sha256(trial.canonical(bad["choices"])).hexdigest()
    for w in bad["worlds"].values():
        for key in ("daily","methods"):
            w[key]["candidate"]=deepcopy(w[key]["reference"])
    assert merchant.audit(bad)
    moved = deepcopy(new)
    ledger = moved["worlds"]["stable"]["daily"]["reference"]
    for k in ("returns","credits"):
        ledger[k]=ledger[k][-1:]+ledger[k][:-1]
    assert sum(ledger["returns"])==sum(ledger["withdrawals"])>0
    assert merchant.audit(moved)


def test_plans_fixed_before_revealing_future(paired,monkeypatch):
    reveal = world.reveal
    plan = allocator.plan
    events = []
    def call(x):
        events.append("plan")
        return plan(x)
    def change(x,h):
        events.append("reveal")
        tape = reveal(x,h)
        return replace(tape,propensity=np.zeros_like(tape.propensity))
    monkeypatch.setattr(world,"reveal",change)
    monkeypatch.setattr(allocator,"plan",call)
    a,b,_=merchant.compare(5801)
    assert events==["plan","plan","reveal"]
    assert a["choices"]==paired[0]["choices"] and b["choices"]==paired[1]["choices"]
    assert b["worlds"]["stable"]["methods"]["candidate"]["score"]<0


def test_cli_demo(capsys):
    assert main(["example"])==0
    out=json.loads(capsys.readouterr().out)
    assert out["disclaimer"]==NOTICE and out["journey"]["outside"]==[0,1]
    assert out["merchant"]["filtered_cells"]>0


def test_saved_panels_and_provenance():
    seal = exp.verify_lock()
    for phase,amount in (("development",12),("reused",100)):
        report = exp.read(exp.HERE/(phase+".json"))
        assert report["status"]==exp.LABEL and report["lock_sha256_lf"]==seal
        assert report["disclaimer"]==NOTICE and report["phase"]==phase
        j,m = report["journey"],report["merchant"]
        assert len(j["rows"])==len(m["rows"])==amount
        assert [int(r["seed"]) for r in j["rows"]]==list(exp.DEV if amount==12 else exp.confirmation())
        assert [r["seed"] for r in m["rows"]]==list(trial.seeds("development" if amount==12 else "evaluation"))
        assert j["before"]==j["after"]
        for row in j["rows"]:
            for branch in row["branches"].values():
                assert branch["outside"][0]==branch["outside"][1]
        base,updated = [],[]
        for row in m["rows"]:
            for v,target in enumerate((base,updated)):
                target.append(fmean(scene["candidate"]["score"][v]-scene["reference"]["score"][v]
                                    for scene in row["branches"].values()))
        equal = m["summary"]["equal"]
        assert equal["old_gap"]["mean"]==pytest.approx(fmean(base))
        assert equal["new_gap"]["mean"]==pytest.approx(fmean(updated))
        assert equal["change_in_gap"]["mean"]==pytest.approx(fmean(updated)-fmean(base))
        if amount==100:
            assert equal["old_gap"]["mean"]==pytest.approx(-281.85055494432027)
            assert m["filtered_cells"]==18162 and m["filtered_k"]==40837750
            assert j["after"]["mean"]==pytest.approx(.09)

