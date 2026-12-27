"""Independent tests with public development fixtures only."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import math

import pytest
from . import DEV,STAGES,S,HERE,NOTICE,cap,need
from .common import decision,registration,read,tag,encoded,same
from .ledger import verify,timeline
from .audit import calculate,files
from .profiles import rebuild
from .policy import Table
from .__main__ import main,parse
from .dev import build,COMMIT,REVIEWS
from .faults import challenge
from research.scale_trial import kernel,strict,stream,registration as reg
from quality.stream_bound_review.review import block_rows
from quality.stream_bound_review.oracle import exact
from research.stream_bound import tiny


@pytest.fixture(scope="module")
def example():
    with TemporaryDirectory(prefix="rdl-review-") as tmp:
        root=Path(tmp).resolve()
        args=build(root,STAGES[0])
        yield root,args


def test_five_and_recovery():
    result=challenge()
    assert len(result["cases"])==11 and result["verified"]
    assert result["cases"]["rollback"]["reason"]=="Rollback"


def test_independent(example):
    root,args=example
    def stop(*a,**kw):
        raise AssertionError("used author or solver")
    with patch.object(kernel,"verify",stop),patch.object(kernel,"replay",stop), \
         patch.object(stream,"build_block",stop),patch.object(stream.model,"solve",stop), \
         patch.object(stream.model,"evaluate",stop),patch.object(strict,"linprog",stop), \
         patch.object(reg,"decision",stop):
        out=verify(root,*args,dry=True)
    assert out["edges"]==52880 and out["primary"]==dict(hits=3,zero=0,inference=None,confirmed=False)
    same(out["cases"],json.loads((HERE/"development.json").read_bytes())["cases"][:3],"dry sample")


def test_wrong_inputs(example):
    root,args=example
    p,pin,head,commit,reviews,last=args
    for k,val in enumerate((dict(p,threads=2),tag("not this pin"),tag("different head"),
                            tag("another revision")[:40],[tag("not approved")],STAGES[1])):
        fake=list(args)
        fake[k]=val
        with pytest.raises(ValueError):
            verify(root,*fake,dry=True)
    with pytest.raises(ValueError):
        verify(root,*args,dry=False)
    with pytest.raises(ValueError):
        registration(dict(p,products=49),tag(dict(p,products=49)),True)


@pytest.fixture(scope="module")
def rows(example):
    root,(p,pin,head,commit,reviews,last)=example
    cases,_=timeline(root,p,pin,head,commit,reviews,last)
    stage,i,row,pauses=cases[0]
    folder=root/"100k_00"
    plan=read(folder/"000000.json.gz",True)["data"]
    get=files(folder,plan,row,pauses)
    return [get(j) for j in range(row["steps"])]


@pytest.mark.parametrize("fault",[
    "fingerprint","objective","omit","unsorted","boolean","two_same","terms","overrun","score",
    "offers","shift","total","free","winner","wrong_P","wrong_F","dual","raw","variables","stopped",
    "price","missing_column","bad_column","lp_code","lp_count","lp_price","lp_mix","lp_price_order",
    "lp_shape","lp_digest","response","iterations","upper","altered_gap","float_tick","status"])
def test_content_after_chain_read(rows,fault):
    r=deepcopy(rows)
    a,b,final=r[1],r[6],r[-1]
    x=r[5]["settings"][0]
    P,F=r[5]["proof"]["P"],r[5]["proof"]["F"]
    if fault=="fingerprint": a["fingerprint"]=tag("fake")
    if fault=="objective": a["objective_k"]+=9e-8
    if fault=="omit": b["picks"]["pooled"].pop()
    if fault=="unsorted": a["picks"].reverse()
    if fault=="boolean": a["picks"][0]=False
    if fault=="two_same": b["picks"]["free"][1]=b["picks"]["free"][0]
    if fault=="terms": b["terms"]["shared"]-=1
    if fault=="overrun": x["targets"]["pooled"][-1]=625050
    if fault=="score": b["schedules"]["free"]["ticks"]+=1
    if fault=="offers": b["edges"]-=1
    if fault=="shift": a["start"]=1
    if fault=="total": b["total_ticks"]["v0"]+=1
    if fault=="free": final["schedules"]["free"]["prefix_ok"]=True
    if fault=="winner": final["prefix"]["winner"]="v0"
    if fault=="wrong_P": final["prefix"]=final["final"]
    if fault=="wrong_F": final["final"]["upper_vnd"]=final["bounds"]["nested"]
    if fault=="dual": x["prices"]["nested"][0]=-1
    if fault=="raw": b["solver"]["free"]["raw_prices"][0]=1.0
    if fault=="variables": a["solver"]["variables"]=-1
    if fault=="stopped": b["solver"]["free"]["search_code"]=3
    if fault=="price": a["raw"]=[]
    if fault=="missing_column": a["columns"]=a["columns"][:1]
    if fault=="bad_column": a["columns"][2][1]+=1
    if fault=="lp_code": P["code"]=False
    if fault=="lp_count": F["variables"]+=1
    if fault=="lp_price": F["prices"][0][0]=True
    if fault=="lp_mix": P["mix"][0][0]+=1
    if fault=="lp_price_order": P["prices"][1][0]=P["prices"][0][0]+1
    if fault=="lp_shape": F["mix"].pop()
    if fault=="lp_digest": P["response_sha256"]="!"*64
    if fault=="response": b["solver"]["pooled"]["response_sha256"]=tag("other response")
    if fault=="iterations": a["solver"]["iterations"]+=1
    if fault=="upper": final["bounds"]["shared"]+=1
    if fault=="altered_gap": final["prefix"]["gap_vnd"]-=1
    if fault=="float_tick": b["terms"]["v0"]=float(b["terms"]["v0"])
    if fault=="status": final["status"]="OPTIMAL"
    assert encoded(rows)!=encoded(r)
    with pytest.raises(ValueError):
        calculate(r.__getitem__,r[0],True)


def test_anchors_and_order(example):
    root,(p,pin,head,commit,reviews,last)=example
    cases,_=timeline(root,p,pin,head,commit,reviews,last)
    stage,i,row,pauses=cases[0]
    f=root/"100k_00"
    plan=read(f/"000000.json.gz",True)["data"]
    with pytest.raises(ValueError):
        files(f,plan,row,pauses+[tag("wrong")])
    with pytest.raises(ValueError):
        files(f,plan,row,pauses+[read(f/"000000.anchor")["head"]])
    for name in ("000001.anchor","000004.json.gz"):
        path=f/name
        saved=path.read_bytes()
        try:
            path.write_bytes(saved[:-5])
            with pytest.raises((ValueError,EOFError,OSError)):
                files(f,plan,row,pauses)
        finally:
            path.write_bytes(saved)


@pytest.mark.parametrize("fault",["spent","peak","timing","primary","receipt","g0","gate","clock","failed","seed"])
def test_resealed_event(example,fault):
    root,(p,pin,_,commit,reviews,last)=example
    saved={path:path.read_bytes() for path in sorted(root.glob("*.event"))}
    try:
        prev="0"*64
        for path,blob in saved.items():
            obj=json.loads(blob)
            del obj["sha256"]
            data=obj["data"]
            if obj["kind"]=="DONE" and obj["index"]==0:
                if fault=="spent": data["elapsed_s"]=0.
                if fault=="peak": data["peak_mib"]=-1.
                if fault=="g0": data["metrics"]["g0"]+=1
                if fault=="receipt": data["attempts"]=1
                if fault=="seed": data["plan"]=tag("other")
                if fault=="failed": obj["kind"]="FAIL"
            if obj["kind"]=="CHECKED":
                if fault=="timing": data["timing"][0]["recheck_s"]=-1.
                if fault=="clock": obj["time_ns"]=1
                if fault=="primary": data["primary"]["confirmed"]=True
            if obj["kind"]=="GATE" and fault=="gate":
                data["commit"]=tag("other commit")[:40]
            obj["prev"]=prev
            prev=tag(obj)
            path.write_bytes(encoded(dict(**obj,sha256=prev)))
        with pytest.raises(ValueError):
            verify(root,p,pin,prev,commit,reviews,last,dry=True)
    finally:
        for path,blob in saved.items():
            path.write_bytes(blob)


def test_statistic_all_counts():
    # Tests operate on artificial score tuples only, with no seeds.
    win=dict(hit=True,g0=5,g1=4,lower=dict(v0=10,pooled=10),upper=dict(v0=15,nested=14))
    fail=dict(hit=False,g0=0,g1=0,lower=dict(v0=10,pooled=10),upper=dict(v0=10,nested=10))
    for h in range(31):
        rows=[win]*h+[fail]*(30-h)
        x=decision(rows,False)
        same(x,reg.decision(rows,False),"exact mass counts")
        assert x["confirmed"]==(h>=20) and x["zero"]==30-h
    for bad in ([win]*29,[win]*31,[dict(win,hit=1)]*30,[dict(win,g0=0)]*30,
                [dict(win,hit=False)]*30,[dict(win,g1=5,upper=dict(v0=15,nested=15))]*30):
        with pytest.raises(ValueError):
            decision(bad,False)


@pytest.mark.parametrize("seed",DEV)
def test_tiny(seed):
    chunks=[rebuild(t,12,seed) for t in (0,12)]
    groups=[block_rows(d)[0] for d in chunks]
    ref=tiny.experiment(seed)
    for prefix,k in ((True,"prefix"),(False,"final")):
        optimum=exact(groups,[cap(12),cap(24)],prefix)
        assert optimum==Fraction(ref[k+"_ratio"])
        assert ref["lower_vnd"]<=optimum<=min(ref["v0"],ref["shared"])
        if prefix:
            assert optimum<=ref["nested"]
        elif seed==59:
            assert optimum>ref["nested"]


def test_ticks_and_empty():
    d=rebuild(0,250,17)
    table=Table(d)
    for j,v in enumerate(d["value"]):
        u=Fraction(float(v))*10**9
        assert table.lo[j]==math.floor(u) and table.hi[j]==math.ceil(u)
    _,_,_,diag=strict.solve(d,strict.Block.load(d),[0]*4)
    assert not table.response([0]*4,diag)


def test_duplicate_cli_flags(capsys):
    for opt in ("export","registration","head","commit","reviews","stage"):
        for dup in (["--"+opt,"abc"],["--"+opt+"=abc"]):
            with pytest.raises(SystemExit) as exc:
                parse(["published","--"+opt+"=abc",*dup])
            assert exc.value.code==2 and "repeated option" in capsys.readouterr().err
