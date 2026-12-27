"""Independent numerical oracles and negative tests for the reviewed archive."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import math
import pytest

from . import AUTHOR, HERE, S, D, cap, ceil_div
from .cash import cash_lp
from .oracle import exact, brute
from .review import (CASES, BOOKS, PRICES, block_rows, observed, quota_value, read,
                     report, scaled, surplus, verify_case)
from .probe import probes


def test_full_independent_scan():
    result=report()
    assert result==read((HERE/"results.json").read_bytes())
    cases=result["cases"]
    assert sum(bool(row["free_prefix_fail_at"]) for row in cases)==7
    assert [c["loss"] for c in cases if c["n"]==10000]==[[2845,3580],[0,226],[0,275]]
    assert sum(c["shared_reduction"]<0 for c in cases)==1
    assert all(c["gain_pooled"]>0 and c["gain_free"]>0 for c in cases)
    records=[c[k] for c in cases for k in ("prefix","final")]
    assert all(r["cash_lp"]["fits_channels"] for r in records)
    assert sum(r["cash_lp"]["ceil_vnd"]<r["upper_vnd"] for r in records)==16
    assert max(r["upper_vnd"]-r["cash_lp"]["ceil_vnd"] for r in records)==207


def test_faults_reproduced_for_pinned_version():
    # Reproduce findings, NOT a clearance gate. The gate itself must return 1 on this version.
    result=probes()
    assert result==read((HERE/"findings.json").read_bytes())
    assert not result["pass_gate"]


@pytest.mark.parametrize("seed",[17,42,59])
def test_meet_in_middle(seed):
    from research.stream_bound import tiny
    groups=[block_rows(observed(b,12,seed))[0] for b in (0,12)]
    witness=tiny.experiment(seed)
    values=[]
    for prefix,name in ((True,"prefix"),(False,"final")):
        opt=exact(groups,[cap(12),cap(24)],prefix)
        lp,_=cash_lp(groups,[cap(12),cap(24)],prefix)
        assert Fraction(witness[name+"_ratio"])==opt<=lp
        assert witness["lower_vnd"]<=opt<=min(witness[k] for k in PRICES if prefix or k!="nested")
        values.append(opt)
    if seed==59:
        assert values[0]<witness["nested"]<values[1]


def test_hand_enumeration_fractional_and_prices():
    # 27 deterministic cases, six people in three blocks. Each may take one of two rows or skip.
    for a,b,c in product(range(3), repeat=3):
        groups=[]
        for t in range(3):
            groups.append([[(t,50,(2+a+i)*D),(b,100,(1+c+2*t-i)*D)] for i in (0,1)])
        caps=[(1,1,1,50),(2,1,1,150),(2,2,2,200)]
        p,f,total=brute(groups,caps)
        assert total==729
        for prefix,opt in ((False,f),(True,p)):
            assert opt==exact(groups,caps,prefix)
            lp,_=cash_lp(groups,caps,prefix)
            assert lp>=opt
            q=[[(3-i if prefix else 2)*k for k in [a*S,b*S,c*S,10000]] for i in range(3)]
            upper=sum(surplus(g,price) for g,price in zip(groups,q))+quota_value(q,caps)
            assert upper>=opt*S


def test_switching_a_bound_or_allowing_price_rise_is_unsound():
    # Budget increments 100, 100. Scarce first block versus scarce second block.
    caps=[(2,0,0,100),(2,0,0,200)]
    g=[[(0,100,130*D)],[(0,100,130*D)]]
    p,f,_=brute([g,[]],caps)
    assert (p,f)==(130,260)
    q=[[0,0,0,1300000],[0]*4]
    false=quota_value(q,caps)+surplus(g,q[0])
    assert p*S==false<f*S
    p,f,_=brute([[],g],caps)
    assert p==f==260
    assert quota_value(q[::-1],caps)+surplus(g,q[0])<p*S


def test_channel_can_break_cash_solution_and_polish_can_miss_gain():
    from research.stream_bound import integer, packing
    import numpy as np
    # Two people both prefer channel 0. One has a good substitute.
    g=[[(0,50,10*D),(1,50,9*D)],[(0,50,8*D)]]
    lim=[1,1,0,100]
    assert brute([g],[lim])[:2]==(17,17)
    cash,info=cash_lp([g],[lim],True)
    assert cash==18 and not info["fits_channels"]
    d=dict(n=2,id=np.array([0,0,1]),channel=np.array([0,1,0]),eligible=np.array([True]*3),
           value=np.array([.010,.009,.008]),cost=np.array([.050]*3))
    block=integer.Block.load(d)
    assert packing.polish(block,[0],[0]*4,lim)==[0]
    assert block.score([1,2])>block.score([0])
    assert block.use([1,2])==lim


def test_float_rounding_and_sums_above_int64():
    for value in [.1,-.1,math.nextafter(.25,1.),math.nextafter(.25,0.),-7.21]:
        exact_value=Fraction(value)*10**9
        x=scaled(value)
        assert x*S//D==math.floor(exact_value)
        assert surplus([[(0,50,x)]],[0]*4)==max(0,math.ceil(exact_value))
    # Pure arithmetic on two amounts, no generation of a larger population.
    price=[10**15]*3+[10**10]
    assert quota_value([price,price],[(1,1,1,2500),(5000,5000,5000,10000)])>2**63
    assert ceil_div(2*S+1,S)==3


@pytest.mark.parametrize("attack",["raw","missing","price","monotone","change","target","schedule",
                                  "offer","omit","terms","winner","free","nested","version","count","ties"])
def test_mutations(attack):
    rec=read((AUTHOR/"development.jsonl").read_bytes().splitlines()[0])
    x,y=rec["blocks"][:2]
    if attack=="raw":
        rec["v0_float_k"]["objective"]+=9e-8
    elif attack=="missing":
        rec["blocks"].pop()
    elif attack=="price":
        x["prices"]["nested"][1]=True
    elif attack=="monotone":
        y["prices"]["nested"][3]=x["prices"]["nested"][3]+1
    elif attack=="change":
        x["prices"]["shared"][0]+=1
    elif attack=="target":
        x["targets"]["pooled"][3]-=1
    elif attack=="schedule":
        rec["schedules"]["free"]["prefix_ok"]=True
    elif attack=="offer":
        x["picks"]["free"][0]=False
    elif attack=="omit":
        x["picks"]["free"].pop()
    elif attack=="terms":
        x["terms"]["shared"]+=1
    elif attack=="winner":
        rec["prefix"]=deepcopy(rec["final"])
    elif attack=="free":
        rec["prefix"]["winner"]="free"
    elif attack=="nested":
        rec["final"]["upper_vnd"]=rec["bounds"]["nested"]
    elif attack=="version":
        rec["source_sha256"]="0"*64
    elif attack=="count":
        x["edges"]-=1
    elif attack=="ties":
        rec["schedules"]["v0"]["ticks"]=rec["schedules"]["free"]["ticks"]
    with pytest.raises(ValueError):
        verify_case(rec,CASES[0],replay=False,relax=False)


@pytest.mark.parametrize("data",['{"seed":17,"seed":59}','{"score":NaN}','{"score":1e999}'])
def test_hostile_json(data):
    with pytest.raises(ValueError):
        read(data)


def test_tie_selection_and_invalid_free():
    from research.stream_bound.trial import select
    books={k:dict(ticks=100,lower_vnd=0,prefix_ok=True) for k in BOOKS}
    prices=dict(v0=2,shared=3,nested=1)
    assert select(books,prices,True)["winner"]=="v0"
    books["free"].update(prefix_ok=False,ticks=101)
    assert select(books,prices,True)["winner"]=="v0"
    assert select(books,prices,False)==dict(winner="free",lower_vnd=0,upper_vnd=2,gap_vnd=2)
