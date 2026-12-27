"""Fault injection and proof checks on development-only synthetic records."""
import io
from contextlib import redirect_stdout
from fractions import Fraction
import gzip
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from research.stream_bound import trial
from research.stream_bound.integer import Block,prices,ticks,valid
from . import HERE,SCALE,stream
from . import check,journal,pipeline
from .journal import Journal,Meter,plan,digest,same,canonical,store
from .__main__ import main


@pytest.fixture()
def home():
    with TemporaryDirectory(dir=HERE) as tmp:
        yield Path(tmp)


def new(root,mode="run",anchor=None):
    p = plan(1000,250,17)
    return Journal(root,p,digest(p),mode,Meter(),anchor)


def test_all_recovery_points_and_no_overwrite(home):
    uninterrupted = new(home/"full")
    output = pipeline.advance(uninterrupted)
    root = home/"split"
    j = new(root)
    for _ in range(11):
        pipeline.advance(j,1)
        anchor = j.head
        old = j.path(len(j.heads)-1)
        raw = old.read_bytes()
        j = new(root,"resume",anchor)
        check.verify(j,partial=True)
        assert old.read_bytes()==raw
    assert j.complete and j.head==uninterrupted.head
    assert same(output,check.verify(new(root,"check")))
    assert same(pipeline.advance(j),output)
    with pytest.raises(FileExistsError):
        new(root)
    with pytest.raises(ValueError,match="head"):
        new(root,"check","0"*64)


def test_match_predecessor_and_no_solver_during_check(home,monkeypatch):
    r = trial.run(17,1000,250)
    j = new(home/"match")
    result = pipeline.advance(j)
    for k in ("schedules","prefix","final","bounds","v0_float_k"):
        assert same(r[k],result[k])
    for i,ref in enumerate(r["blocks"],1):
        assert j.get(i)["picks"]==ref["picks"]["v0"]
        assert j.get(i+j.count+1)["terms"]==ref["terms"]
        assert same(j.get(j.count+1)[i-1]["targets"],ref["targets"])
    def fail(*args,**kwargs):
        raise AssertionError("solver or score called during verification")
    for target,attr in ((pipeline,"solve"),(pipeline,"master"),(stream.model,"solve"),
                        (stream.model,"evaluate")):
        monkeypatch.setattr(target,attr,fail)
    assert same(check.verify(new(j.root,"check")),result)


def test_orphan_before_atomic_publish(home,monkeypatch):
    j = new(home/"work")
    pipeline.advance(j,2)
    previous = j.head
    with monkeypatch.context() as mp:
        def interrupt(*args):
            raise InterruptedError
        mp.setattr(journal.os,"link",interrupt)
        with pytest.raises(InterruptedError):
            pipeline.advance(j)
    assert not j.path(2).exists()
    (j.root/".pending-crashed").write_bytes(b"unfinished")
    j = new(j.root,"resume",previous)
    check.verify(j,True)
    pipeline.advance(j)
    assert new(j.root,"check").complete


def test_prefix_corruption_and_chain_guard(home):
    j = new(home/"bad")
    pipeline.advance(j,3)
    with pytest.raises(ValueError,match="incomplete"):
        new(j.root,"check")
    path = j.path(1)
    raw = path.read_bytes()
    path.unlink()
    with pytest.raises(ValueError,match="hole"):
        new(j.root,"resume")
    path.write_bytes(raw[:16])
    with pytest.raises((EOFError,OSError,ValueError)):
        new(j.root,"resume")
    obj = json.loads(gzip.decompress(raw))
    obj["data"]["edges"]+=1
    path.write_bytes(gzip.compress(canonical(obj)))
    with pytest.raises(ValueError,match="hash"):
        new(j.root,"resume")


@pytest.mark.parametrize("attack",["v0","nested","overflow","term","target","forged","winner","gap"])
def test_rehashed_but_invalid(home,attack):
    j = new(home/"base")
    pipeline.advance(j)
    forged = new(home/"fake")
    for i in range(len(j.heads)):
        data = j.get(i)
        if attack=="v0" and i==1:
            data["picks"][1] = data["picks"][0]
        if i==5:
            if attack=="nested":
                data[1]["prices"]["nested"][0] = data[0]["prices"]["nested"][0]+1
            elif attack=="overflow":
                data[0]["prices"]["shared"][3] = 2**90
            elif attack=="target":
                data[0]["targets"]["pooled"][3] = 0
        if i==6:
            if attack=="term":
                data["terms"]["v0"]-=1
            if attack=="forged":
                data["schedules"]["free"]["ticks"]+=1
        if i==10:
            if attack=="winner":
                data["prefix"]["winner"]="free"
            if attack=="gap":
                data["final"]["gap_vnd"]-=1
        forged.append(data)
    assert forged.head!=j.head
    with pytest.raises(ValueError):
        check.verify(new(forged.root,"check"))


def test_overflow_and_directed_rounding():
    d = dict(n=10000,id=np.arange(10000),channel=np.zeros(10000,dtype=int),
             eligible=np.ones(10000,dtype=bool),cost=np.full(10000,1000.),
             value=np.full(10000,10000.))
    b = Block.load(d)
    assert b.terms([10**15,0,0,10**10])==0
    term = b.terms([0]*4)
    assert type(term) is int and term==10**17 and sum([term]*100)>np.iinfo(np.int64).max
    with pytest.raises(ValueError):
        b.terms([0,0,0,10**12])
    for x in [.1,-.1,1e-19,-1e-19,math.nextafter(.1,1)]:
        lower,upper = ticks([x])
        v = Fraction(x)*1000*SCALE
        assert int(lower[0])==math.floor(v) and int(upper[0])==math.ceil(v)
    assert prices([.1,0,0,.1])==[100000001,0,0,100001]
    assert not valid([True,0,0,0])


def test_caps_pin_and_path(home):
    for args in [(50001,10000,42),(20000,20000,42),(20000,10000,True),(1000,250,17,181)]:
        with pytest.raises(ValueError):
            plan(*args)
    with pytest.raises(ValueError):
        journal.folder("../outside")
    p = plan(1000,250,17)
    with pytest.raises(ValueError):
        Journal(home/"y",p,"0"*64,"run",Meter())
    assert not (home/"y").exists()
    with pytest.raises(ValueError,match="memory"):
        Meter().guard(dict(p,memory_mib=1),0)
    with pytest.raises(ValueError,match="disk"):
        Meter().guard(p,17*2**20)
    timer = Meter()
    timer.start -= 181
    with pytest.raises(ValueError,match="time"):
        timer.guard(p,0)
    test = home/"safe"
    store(test,b"abc")
    with pytest.raises(FileExistsError):
        store(test,b"bad")
    assert test.read_bytes()==b"abc"


def test_cli_partial_and_resume(home,monkeypatch):
    from . import __main__ as cli
    monkeypatch.setattr(cli,"folder",lambda name: home/name)
    def run(args,status=0):
        monkeypatch.setattr(sys,"argv",["stream_scale",*args])
        with redirect_stdout(io.StringIO()) as buf:
            assert main()==status
        return json.loads(buf.getvalue())
    args = ["--n","1000","--block","250","--seed","17"]
    pin = run(["plan",*args])["plan_sha256"]
    name = ["--name","cli","--plan-sha256",pin]
    x = run(["run",*args,*name,"--max-new","3"])
    assert not x["complete"] and x["steps"]==3
    assert not run(["check",*name],1)["ok"]
    y = run(["resume",*name,"--head",x["head"]])
    assert run(["check",*name,"--head",y["head"]])["checked"]


@pytest.mark.parametrize("field",["consent","recent","days","value","risk","eligible"])
def test_second_pass_drift(home,monkeypatch,field):
    j = new(home/"drift")
    pipeline.advance(j,6)
    offer = j.get(1)["picks"][0]
    original = pipeline.observed
    def changed(*args):
        data = original(*args)
        i = int(data["id"][offer])
        assert i==61
        if field=="days":
            data["days"]=[]
        elif field in ("consent","recent","risk"):
            data[field][i] = {"consent":False,"recent":3,"risk":.5}[field]
        else:
            data[field][offer] = False if field=="eligible" else 2.
        return data
    monkeypatch.setattr(pipeline,"observed",changed)
    with pytest.raises(ValueError,match="observations differ"):
        pipeline.advance(j)
    assert len(j.heads)==6


def test_bad_status(home,monkeypatch):
    original = stream.model.solve
    monkeypatch.setattr(stream.model,"solve",lambda *a:dict(original(*a),status="INFEASIBLE"))
    j = new(home/"bad_status")
    with pytest.raises(ValueError,match="solver status"):
        pipeline.advance(j)
    assert len(j.heads)==1


def test_corrupt_float_summary(home):
    j = new(home/"alter")
    pipeline.advance(j,10)
    item = pipeline.finish(j)
    item["v0_float_k"]["objective"]+=9e-8
    j.append(item)
    with pytest.raises(ValueError,match="objective"):
        check.verify(j)


@pytest.mark.parametrize("flag",["--seed=59","--seed"])
def test_repeated_flags_rejected(monkeypatch,flag):
    argv = ["stream_scale","plan","--n","1000","--block","250","--seed","17",flag]
    monkeypatch.setattr(sys,"argv",argv+([] if "=" in flag else ["59"]))
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code==2


def test_committed_development_chains_and_projection():
    # Structural pass only. The separate measure --check command scans every offer.
    from .estimate import forecast,PIN
    from .measure import cases
    for case in cases(PIN):
        report = json.loads((HERE/(case["name"]+".json")).read_bytes())
        j = Journal(journal.folder(case["name"]),case["plan"],case["sha256"],"check",
                    Meter(),report["head"])
        assert j.complete and len(j.heads)==report["steps"]
        assert same(j.get(len(j.heads)-1),report["result"])
    assert same(forecast(),json.loads((HERE/"projection.json").read_bytes()))
