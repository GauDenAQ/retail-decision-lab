"""Adversarial checks for P01-bound-v1."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
import math

import numpy as np
import pytest

from . import KEYS, HERE, SCALE, UNIT, config
from . import trial, audit, tiny, integer, master, packing, ablation
from .__main__ import check_files


@pytest.fixture(scope="module")
def first():
    with (HERE/"development.jsonl").open(encoding="utf8") as f:
        return audit.read(next(f))


def table(ids,channels,cash,value):
    return dict(n=max(ids,default=0)+1,id=np.array(ids,dtype=int),channel=np.array(channels,dtype=int),
                cost=np.asarray(cash,dtype=float)/1000,value=np.asarray(value,dtype=float),
                eligible=np.ones(len(ids),dtype=bool))


def test_all_archives_and_posthoc():
    check_files()
    cases = list(audit.verify(HERE/"development.jsonl"))
    assert len(cases)==len(KEYS)==9
    assert sum(not x["schedules"]["free"]["prefix_ok"] for x in cases)==7
    assert sum(x["bounds"]["shared"]>x["bounds"]["v0"] for x in cases)==1
    extra = audit.read((HERE/"ablation.json").read_text(encoding="utf8"))
    assert extra["rows"]==[ablation.ablate(x) for x in cases]


def test_two_pass_no_latents_no_score(monkeypatch,first):
    stream = trial.stream
    build = stream.build_block
    calls = []
    class OnlyObserved:
        def __init__(self,d):
            self.d = d
        def __getitem__(self,pos):
            assert pos==0
            return self.d
    def watch(start,size,seed,products):
        calls.append((start,size))
        return OnlyObserved(build(start,size,seed,products)[0])
    def reject(*args):
        raise AssertionError("forbidden scorer")
    monkeypatch.setattr(stream,"build_block",watch)
    monkeypatch.setattr(stream.model,"evaluate",reject)
    assert audit.same(trial.run(*KEYS[0]),first)
    assert calls==[(0,250),(250,250),(500,250),(750,250)]*2


@pytest.mark.parametrize("key",[(True,1000,250),(17,10001,1000),(17,5000,5000),(42.,1000,250)])
def test_deny_other_sizes_or_seeds(key):
    with pytest.raises(ValueError):
        config(*key)


def test_rounding_matches_exact_binary_and_not_decimal_repr():
    # 0.1 is just above one tenth in binary64. Ordinary multiplication hides the excess.
    assert math.ceil(.1*UNIT)==100000000
    assert integer.ceiling(.1,UNIT)==100000001
    v = np.array([0.,.1,-.1,.3,1e-16,-1e-16,math.nextafter(.125,0),math.nextafter(.125,1.)])
    lower,upper = integer.ticks(v)
    for a,b,x in zip(lower,upper,v):
        target = Fraction(float(x))*UNIT
        assert int(a)==math.floor(target) and int(b)==math.ceil(target)
    assert integer.prices([0.,.1,0.,.1])==[0,100000001,0,100001]


def test_no_edges_and_bad_cost():
    b = integer.Block.load(table([],[],[],[]))
    assert b.terms([1]*4)==0 and b.use([])==[0]*4
    with pytest.raises(ValueError):
        integer.Block.load(table([0],[0],[100.1],[1]))
    with pytest.raises(ValueError):
        integer.Block.load(table([0],[0],[0],[math.nan]))
    for point in ([0]*3,[-1,0,0,0],[True,0,0,0],[0,0,0,10**20]):
        with pytest.raises(ValueError):
            b.terms(point)


def test_exhaustive_multiple_choice_vs_exact_dp_and_all_bounds():
    # Shared ids are local to each block. Enumerate silence and competing rows for every customer.
    x = table([0,0,1],[0,1,2],[100,50,50],[.1,.092,.135])
    y = table([0,1,1],[2,1,0],[100,50,0],[.15,.081,.07])
    chunks = [x,y]
    caps = [[0,1,1,100],[1,1,1,200]]
    final = caps[-1]
    outcomes = []
    for a,b,c,d in product([-1,0,1],[-1,2],[-1,0],[-1,1,2]):
        score = Fraction(0)
        used = [0]*4
        prefix = True
        for data,ix,cap in zip(chunks,[(a,b),(c,d)],caps):
            for j in ix:
                if j!=-1:
                    used[data["channel"][j]]+=1
                    used[-1]+=round(data["cost"][j]*1000)
                    score+=Fraction(float(data["value"][j]))*1000
            prefix &= all(u<=v for u,v in zip(used,cap))
        if all(u<=v for u,v in zip(used,final)):
            outcomes.append((prefix,score))
    for restricted in (False,True):
        opt = max(v for ok,v in outcomes if ok or not restricted)
        assert tiny.optimum(chunks,caps if restricted else [final,final])==opt
        for p in ([0]*4,[10,11,12,3],[50000000,10000000,30000000,800000]):
            q = [v//2 for v in p] if restricted else p
            total = sum(integer.Block.load(t).terms(u) for t,u in zip(chunks,[p,q]))
            total += trial.dot(p,caps[0])+trial.dot(q,trial.minus(final,caps[0]))
            assert Fraction(total,SCALE)>=opt


def test_wrong_monotonicity_invalidates_bound_even_under_prefix():
    # The second block can spend both releases. Charging only its own new slot is invalid.
    first = integer.Block.load(table([],[],[],[]))
    second = integer.Block.load(table([0,1],[0,0],[0,0],[1.,1.]))
    a,b = [0]*4,[UNIT,0,0,0]
    false_upper = first.terms(a)+second.terms(b)+a[0]+b[0]
    assert false_upper==UNIT<second.score([0,1])==2*UNIT


def test_restricted_master_cannot_certify_missing_column():
    # Both LPs see only a zero column and obtain zero value. Pricing must scan the real data.
    p,_ = master.master([[([0,0,0,0],0.)]],[100],False)
    b = integer.Block.load(table([0],[0],[50],[1.]))
    assert b.terms(p[0])==UNIT


def test_scarce_channel_flow_vs_final_only():
    # First two offers share a scarce call channel. Each release adds one call.
    groups = [[([0]*4,0.),([2,0,0,0],2*v)] for v in (100.,10.)]
    nested,release = master.master(groups,[17,34],True)
    shared,unrestricted = master.master(groups,[17,34],False)
    assert [t[0] for t in release]==[1,2] and [t[0] for t in unrestricted]==[2,2]
    assert nested[0][0]==100*UNIT and nested[1][0]==10*UNIT
    assert shared[0]==shared[1] and 10*UNIT<=shared[0][0]<=100*UNIT
    for prices,expected in ((nested,110),(shared,200)):
        upper = 0
        for v,point in zip((100.,10.),prices):
            b = integer.Block.load(table([0,1],[0,0],[0,0],[v,v]))
            upper += point[0]+b.terms(point)
        assert upper==expected*UNIT


def test_polish_finds_better_pair_or_falls_back():
    b = integer.Block.load(table([0,1,2],[0,1,1],[100,50,50],[10.,6.,6.]))
    assert packing.polish(b,[0],[0]*4,[1,2,0,100])==[1,2]
    assert packing.polish(b,[0],[0]*4,[1,1,0,100])==[0]


def test_tiny_original_data_against_exact():
    for seed in (17,42,59):
        rec = tiny.experiment(seed)
        assert Fraction(rec["prefix_ratio"])<=Fraction(rec["final_ratio"])<=rec["shared"]
    assert Fraction(rec["prefix_ratio"])<rec["nested"]<Fraction(rec["final_ratio"])


def test_prefix_is_not_final(first):
    assert not first["schedules"]["free"]["prefix_ok"]
    assert first["final"]["lower_vnd"]>first["prefix"]["upper_vnd"]
    rec = deepcopy(first)
    rec["final"]["upper_vnd"] = first["prefix"]["upper_vnd"]
    assert audit.audit(rec)


@pytest.mark.parametrize("attack",["offer","alias","bad_cash","understate","skip","swap",
                                   "common","rising","negative","resource","false","summary"])
def test_detect_corruption(first,attack):
    r = deepcopy(first)
    block = r["blocks"][0]
    if attack=="offer":
        block["picks"]["v0"].append(block["picks"]["v0"][0])
    elif attack=="alias":
        block["picks"]["free"][0] = True
    elif attack=="bad_cash":
        block["targets"]["pooled"][-1] = 0
    elif attack=="understate":
        block["terms"]["shared"] -= 1
    elif attack=="skip":
        r["blocks"].pop()
    elif attack=="swap":
        r["blocks"].reverse()
    elif attack=="common":
        r["blocks"][1]["prices"]["shared"][2]+=1
    elif attack=="rising":
        r["blocks"][1]["prices"]["nested"][0] = block["prices"]["nested"][0]+1
    elif attack=="negative":
        block["prices"]["shared"][1] = -1
    elif attack=="resource":
        r["schedules"]["pooled"]["used"][-1] -= 50
    elif attack=="false":
        r["schedules"]["free"]["prefix_ok"] = True
    else:
        r["final"]["gap_vnd"] -= 1
    assert audit.audit(r)


def test_reject_bad_documents():
    with pytest.raises(ValueError):
        audit.read('{"seed":42,"seed":42}')
    with pytest.raises(ValueError):
        audit.read('{"score":NaN}')
    for obj in (None,[],{},json.loads('{"seed":true}')):
        assert audit.audit(obj)
