"""Version-specific controls. Passing tests reproduce known faults, not approval."""
from copy import deepcopy
from fractions import Fraction
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pytest
from . import HERE,D,S,cap
from .records import encoded,read,same,chain
from .offers import rebuild
from .probe import probes,make,KEY
from .review import review,criterion
from .replay import replay
from .protocol import tail,trial
from quality.stream_bound_review.oracle import exact,brute
from quality.stream_bound_review.review import block_rows,quota_value,surplus
from research.stream_scale import check,pipeline,journal,guard
from research.stream_bound import master,tiny


def test_all_archived_streams():
    result=review()
    same(result,read((HERE/"results.json").read_bytes()),"review output")
    assert [result[k] for k in ("edges","blocks","files","bytes")]==[3736860,21,60,343461]
    assert sum(bool(x["free_violations"]) for x in result["cases"])==4
    assert sum(len(x["free_violations"]) for x in result["cases"])==7
    for case in result["cases"]:
        assert case["criterion"]["meets"]
        for mode in ("prefix","final"):
            row=case[mode]
            assert row["cash"]["fits_channels"] and row["cash"]["ceil_vnd"]<row["upper_vnd"]


def test_original_and_extended_runs():
    result=replay()
    same(result,read((HERE/"trace.json").read_bytes()),"replay snapshot")
    assert result["totals"]==dict(calls=234,reads=156,lp=30)
    assert [sum(len(r["abnormal"]) for r in rows) for rows in
            (result["cases"][:9],result["cases"][9:])]==[33,3]


def test_fault_evidence_not_approval():
    result=probes()
    same(result,read((HERE/"findings.json").read_bytes()),"probe snapshot")
    assert result["old"]["duplicate_options"]==88
    tests=result["tests"]
    assert not result["pass_gate"] and tests["infeasible"]["blocked"] and tests["lp_stopped"]["blocked"]
    assert tests["clean"]["meets"]
    for k in ("pooled_empty","lost_columns"):
        assert tests[k]["check_passed"] and not tests[k]["meets"]
    assert tests["no_prices"]["g0"]>300*tests["clean"]["g0"]


@pytest.fixture(scope="module")
def original():
    with TemporaryDirectory(dir=HERE) as tmp:
        j=make(Path(tmp)/"control")
        pipeline.advance(j)
        return chain(j.root,KEY,j.head)[0]


@pytest.mark.parametrize("fault",[
    "raw","missing","price","monotone","change","target","schedule","offer","omit","terms","winner",
    "free","nested","version","count","ties","reuse","reverse","total","local_price","first_objective",
    "negative","overflow","early_cash","fingerprint","oversize","bad_channel","unknown","partial"])
def test_rehashed_chain(original,fault):
    docs=deepcopy(original)
    a,plan,b,r=docs[1],docs[5],docs[6],docs[-1]
    x,y=plan[:2]
    if fault=="raw": r["v0_float_k"]["objective"]+=9e-8
    if fault=="missing": docs.pop(3)
    if fault=="price": x["prices"]["nested"][1]=True
    if fault=="monotone": y["prices"]["nested"][3]=x["prices"]["nested"][3]+1
    if fault=="change": x["prices"]["shared"][0]+=1
    if fault=="target": x["targets"]["pooled"][3]-=1
    if fault=="schedule": r["schedules"]["free"]["prefix_ok"]=True
    if fault=="offer": b["picks"]["free"][0]=False
    if fault=="omit": b["picks"]["free"].pop()
    if fault=="terms": b["terms"]["shared"]+=1
    if fault=="winner": r["prefix"]=deepcopy(r["final"])
    if fault=="free": r["prefix"]["winner"]="free"
    if fault=="nested": r["final"]["upper_vnd"]=r["bounds"]["nested"]
    if fault=="version": docs[0]["p01"]="0"*64
    if fault=="count": a["edges"]-=1
    if fault=="ties": r["schedules"]["v0"]["ticks"]=r["schedules"]["free"]["ticks"]
    if fault=="reuse": a["picks"].insert(1,a["picks"][0])
    if fault=="reverse": b["picks"]["pooled"].reverse()
    if fault=="total": b["total_ticks"]["nested"]-=1
    if fault=="local_price": a["raw"][0]=False
    if fault=="first_objective": a["objective_k"]+=9e-8
    if fault=="negative": x["prices"]["nested"][0]=-1
    if fault=="overflow": x["prices"]["nested"][3]=10**10+1
    if fault=="early_cash": x["targets"]["pooled"][3]=625050
    if fault=="fingerprint": a["fingerprint"]="0"*64
    if fault=="oversize": a["columns"]*=43
    if fault=="bad_channel": a["used"][0]+=1
    if fault=="unknown": b["picks"]["unexpected"]=[]
    if fault=="partial": docs.pop()
    assert encoded(docs)!=encoded(original)
    with TemporaryDirectory(dir=HERE) as tmp:
        j=make(Path(tmp)/"new")
        for doc in docs:
            j.append(doc)
        with pytest.raises(ValueError):
            check.verify(make(j.root,"check",j.head))


def test_each_checkpoint_and_trusted_head(original):
    with TemporaryDirectory(dir=HERE) as tmp:
        j=make(Path(tmp)/"a")
        for step,row in enumerate(original):
            prev=j.head
            pipeline.advance(j,1)
            same(j.get(step),row,"resume output")
            with pytest.raises(ValueError,match="head"):
                make(j.root,"resume",prev)
            j=make(j.root,"resume",j.head)
            check.verify(j,partial=True)
        assert j.complete
        with pytest.raises(FileExistsError):
            make(j.root)
        saved=j.head
        j.path(len(j.heads)-1).unlink()
        with pytest.raises(ValueError,match="head"):
            make(j.root,"resume",saved)
        # This valid prefix can be resumed with no external head, hence make --head mandatory.
        assert not make(j.root,"resume").complete


@pytest.mark.parametrize("seed",[17,42,59])
def test_tiny_oracle(seed):
    data=[rebuild(t,12,seed) for t in (0,12)]
    groups=[block_rows(d)[0] for d in data]
    limits=[cap(12),cap(24)]
    ref=tiny.experiment(seed)
    exact_p,exact_f=[exact(groups,limits,p) for p in (True,False)]
    assert exact_p==Fraction(ref["prefix_ratio"])<=exact_f==Fraction(ref["final_ratio"])
    assert ref["lower_vnd"]<=exact_p<=ref["nested"]
    assert exact_f<=min(ref["shared"],ref["v0"])
    if seed==59:
        assert exact_p<ref["nested"]<exact_f


def test_channel_price_strictly_positive():
    # Real LP with a single binding call quota, units of 1000 VND for the restricted LP.
    groups=[[([i,0,0,50*i],float(i)) for i in range(3)],
            [([i,0,0,50*i],i*.2) for i in range(3)]]
    g=[[[ (0,50,v*D) ] for _ in range(2)] for v in (1000,200)]
    limits=[cap(17),cap(34)]
    p,f,count=brute(g,limits)
    assert (p,f,count)==(1200,2000,16)
    for prefix,opt in ((True,p),(False,f)):
        q,_=master.master(groups,[17,34],prefix)
        assert q[0][0]>0 and q[0][3]==0
        if prefix:
            assert q[0][0]>q[1][0]
        else:
            assert q[0]==q[1]
        total=quota_value(q,limits)+sum(surplus(opts,point) for opts,point in zip(g,q))
        assert 0<=total-opt*S<=2
        if prefix:
            assert total<f*S


def test_valid_empty_and_late_drift():
    d=rebuild(0,250,17)
    from research.stream_bound.integer import Block
    block=Block.load(d)
    assert guard.solve(d,block,[0]*4)==([],[0.]*4,0.)
    with TemporaryDirectory(dir=HERE) as tmp:
        j=make(Path(tmp)/"z")
        pipeline.advance(j,6)
        raw=pipeline.solve
        def change(*args):
            result=raw(*args)
            args[0]["risk"][0]+=1e-5
            return result
        with patch.object(pipeline,"solve",change),pytest.raises(ValueError,match="changed offers"):
            pipeline.advance(j,1)
        assert len(j.heads)==6


def test_sampling_rule_exact():
    assert tail(20)==Fraction(53009102,2**30)
    for n in (2**63,2**63-3,2**63-1000):
        assert tail(19,n)>Fraction(1,20)>=tail(20,n)
        assert not trial(19,30,True,n)
        assert trial(20,30,True,n)
        assert not trial(20,30,False,n)
        assert not trial(29,29,True,n)
    # Small, artificial finite populations; no draw or seed material.
    for n in (35,41,42):
        for t in (19,20):
            independent=sum(comb(n//2,removed)*comb(n-n//2,n-30-removed)
                            for removed in range(n-29) if n//2-removed>=t)
            assert tail(t,n)==Fraction(independent,comb(n,n-30))


def test_metric_uses_raw_methods():
    def score(g0,g1,gain):
        r=dict(bounds=dict(v0=100+g0,nested=100+gain+g1),
               schedules=dict(v0=dict(lower_vnd=100),pooled=dict(lower_vnd=100+gain)),
               prefix=dict(gap_vnd=0))
        return criterion(r)["meets"]
    assert score(5,4,0) and not score(5,5,0) and not score(0,0,0) and not score(5,1,-1)
