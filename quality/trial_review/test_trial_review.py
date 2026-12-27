"""Cross-tests for nominal P12 optimality and sequential RDL-57."""

from copy import deepcopy
from dataclasses import replace
from itertools import product
import json
from math import fsum, sqrt

import lab  # noqa: F401
import numpy as np
import pytest

from projects.P12 import audit as v1_audit, model
from research.sequential import checks as original_checks, design as published
from . import p12, panel, paths

EQUAL = dict(rows=[dict(segment=g,pairs=120,days=d,looks=1) for g,d in enumerate([11,8,15])],
             committed=932,objective=8363.81099810575,status="FEASIBLE",bound=None,gap=None,expanded=0)
GOLD = dict(rows=[dict(segment=g,pairs=n,days=d,looks=1)
                  for g,(n,d) in enumerate([(80,8),(240,16),(60,8)])],
            committed=932,objective=10798.918680351078,status="OPTIMAL",
            bound=10798.918680351078,gap=0.,expanded=615)


@pytest.fixture
def data():
    return p12.expected_data([321,443,236])


def test_golden_and_forgery(data,monkeypatch):
    fake = dict(EQUAL,status="OPTIMAL",gap=0.,bound=EQUAL["objective"])
    assert v1_audit.check(data,fake,{})==[]  # reproduce the frozen defect
    def forbidden(*a,**kw):
        pytest.fail("original code called by certificate")
    for source,funcs in [(model,("solve","generate","baseline","candidates","simulate","evaluate")),
                         (v1_audit,("check","plan_value"))]:
        for name in funcs:
            monkeypatch.setattr(source,name,forbidden)
    assert p12.check(data,EQUAL,{})==[]
    assert p12.check(data,GOLD,{"profile":"small","n":1000})==[]
    result = p12.inspect(data,EQUAL,{})
    assert result["feasible"] == 3163
    assert result["witness"] == GOLD["rows"]
    assert result["witness_cost_k"] == EQUAL["committed"]
    assert result["shortfall_k"] == pytest.approx(2435.107682245329,abs=1e-8,rel=0)
    for x in (0,615):
        assert "false OPTIMAL" in p12.check(data,dict(fake,expanded=x),{})[0]
    assert p12.check(data,dict(fake,bound=GOLD["bound"]),{})


@pytest.mark.parametrize("field,value", [
    ("objective",0),("objective",float("nan")),("bound",float("inf")),("bound",True),
    ("gap",-1e-9),("gap",False),("gap",None),("committed",932.),("expanded",-1),
    ("expanded",True),("other",0),("status","FEASIBLE"),("status","APPROX"),
    ("rows",[]),("rows",None)])
def test_invalid_metadata(data,field,value):
    assert p12.check(data,{**GOLD,field:value},{})


@pytest.mark.parametrize("field,value",[
    ("pairs",81),("pairs",80.),("pairs",260),("days",9),
    ("looks",True),("looks",2),("segment",False),("agent",0)])
def test_invalid_schedule(data,field,value):
    r=deepcopy(GOLD)
    r["rows"][0][field]=value
    assert p12.check(data,r,{})


@pytest.mark.parametrize("cfg",[
    {"alpha":0},{"alpha":True},{"alpha":.01},{"effect_scale":-1},{"replications":100.1},
    {"max_days":15},{"budget_k":931},{"profile":"standard"},{"n":999},{"extra":1},None])
def test_configuration(data,cfg):
    assert p12.check(data,GOLD,cfg)


def test_malformed_and_tolerance(data):
    for bad in (None,{},[],dict(GOLD,rows=GOLD["rows"][::-1]),dict(EQUAL,gap=0)):
        assert p12.check(data,bad,{})
    for key in data:
        broken=deepcopy(data)
        broken[key][0]+=10
        assert p12.check(broken,GOLD,{"n":1000})
        del broken[key]
        assert p12.check(broken,GOLD,{})
    fake=GOLD["objective"]+1e-6
    assert p12.check(data,dict(GOLD,objective=fake,bound=fake),{})
    assert p12.check(data,dict(EQUAL,status="OPTIMAL",gap=0,bound=EQUAL["objective"]),{})
    # The current V1 result schema allows omitting its diagnostic counter.
    assert not p12.check(data,{k:v for k,v in GOLD.items() if k!="expanded"},{})


def test_nondefault_and_small_cases():
    # Golden V1 outputs are inputs to the independent checker, never regenerated inside it.
    groups=([0,0,0],[0,1,2],[321,443,236],[980,20,0])
    settings=[{},{"budget_k":0},{"budget_k":27},{"budget_k":28},{"max_days":0},
              {"max_days":1},{"max_days":60,"budget_k":5000,"alpha":.001},
              {"effect_scale":0},{"effect_scale":-1},{"alpha":.2,"effect_scale":2},
              {"effect_scale":.5,"budget_k":600,"max_days":14}]
    for counts,cfg in product(groups,settings):
        d=p12.expected_data(list(counts),cfg.get("effect_scale",1.))
        for fn in (model.baseline,model.interim,model.neyman,model.solve):
            r=json.loads(json.dumps(fn(d,cfg),allow_nan=False))
            assert p12.check(d,r,cfg)==[],(counts,cfg,fn.__name__,r)
            if fn==model.solve and (not sum(counts) or cfg.get("effect_scale",1)<=0):
                assert r["objective"]==0 and r["committed"]==0


def test_every_v1_plan_and_original_labels():
    total=0
    for seed in panel.SEEDS:
        data,_,_=panel.inputs(seed)
        old=model.generate(panel.make_world(1000,seed)[0],{})
        assert old==data
        for fn in (model.baseline,model.interim,model.neyman,model.solve):
            r=fn(old,{})
            cert=p12.inspect(data,r,{})
            if fn==model.solve:
                assert cert["shortfall_k"]<1e-7
                assert cert["witness"]==r["rows"]
                total+=cert["feasible"]
            elif cert["shortfall_k"]>1e-7:
                fake=dict(r,status="OPTIMAL",gap=0,bound=r["objective"])
                assert p12.check(data,fake,{})
    assert total==92334


@pytest.mark.parametrize("blocks",range(1,13))
def test_boundaries_against_actual_source(blocks):
    grid,bonf,z=published.thresholds(blocks)
    oracle=paths.boundaries(blocks)
    assert tuple(a[0] for a in oracle)==grid
    np.testing.assert_allclose([a[1] for a in oracle],z,rtol=0,atol=1e-12)
    np.testing.assert_allclose([a[2] for a in oracle],bonf,rtol=0,atol=1e-12)
    assert fsum(a[4] for a in oracle)<=1/60
    assert all(0<p<=a for _,_,_,a,p in oracle)


def test_two_look_lower_bound_and_v1_formula():
    z=-float(paths.ndtri(1/60))
    lower=1/60+(1/2-1/60)*paths.tail(sqrt(2)*z)
    assert 1-(1-lower)**3>.051
    s=((0,1,-1.5,z),(0,2,-1.5,z))
    for order in (32,48):
        assert sum(w for w,_ in paths.probabilities(s,0.,1.,order))>lower
    a=1/120
    u=-float(paths.ndtri(a))
    outcomes=paths.probabilities(((0,2,-u,u),(2,4,-u,u)),0.,1.)
    assert sum(w for w,_ in outcomes)==pytest.approx(a+(1-2*a)*a,abs=1e-13,rel=0)


def test_stricter_boundary_can_be_safe_but_not_registered(data):
    plan=published.plans(data)["adjacent"]
    a=plan.arms[0]
    changed=replace(a,upper=tuple(6. for _ in a.looks))
    other=replace(plan,arms=(changed,*plan.arms[1:]))
    assert original_checks.check_plan(data,"adjacent",other)==plan.committed
    assert tuple(x[1] for x in paths.boundaries(a.pairs//20))!=changed.upper


def test_calendar_stop_and_delay():
    rec=panel.read()["traces"][0]
    d,_,prefix=panel.inputs(5201)
    plan=rec["plans"]["adjacent"]
    ev=[paths.stages("adjacent",g,plan,f,7) for g,f in enumerate(d["traffic"])]
    assert ev[2][0][4:7]==(12,96,384)
    first=paths.replay(ev,d["traffic"],paths.WORLDS["delayed"],prefix[:1],948)
    assert first["profit_k"][0]==-804.4
    # Every group wins at its first look. Changing later outcomes cannot change any ledger.
    x=np.full((1,3,13),90.)
    x[:,:,0]=0
    before=paths.replay(ev,d["traffic"],paths.WORLDS["delayed"],x,948)
    for g,v in enumerate(ev):
        x[:,g,v[0][1]+1:]=-900.
    after=paths.replay(ev,d["traffic"],paths.WORLDS["delayed"],x,948)
    assert before==after
    with pytest.raises(ValueError,match="budget"):
        paths.replay(ev,d["traffic"],paths.WORLDS["delayed"],x,1)


@pytest.mark.parametrize("fault",["source","traffic","variance","price","looks","profit","noise"])
def test_tamper_in_memory(fault,monkeypatch):
    if fault=="source":
        old=panel.digest
        monkeypatch.setattr(panel,"digest",lambda p:"x" if p.name=="development.json" else old(p))
        with pytest.raises(ValueError,match="changed"):
            panel.read()
        return
    s=panel.read()
    r=s["traces"][0]
    if fault=="traffic":
        r["traffic"][0]+=1
    if fault=="variance":
        r["plans"]["adjacent"]["variance"]+=.01
    if fault=="price":
        r["plans"]["adjacent"]["committed_k"]-=1
    if fault=="looks":
        r["plans"]["v1_opt"]["looks"][0]=2
    if fault=="profit":
        r["trials"]["null"]["fixed"][panel.FIELDS.index("profit_k")]+=1
    if fault=="noise":
        r["noise_hash"]="x"
    with pytest.raises(ValueError):
        panel.verify(s)


def test_full_panel_and_rounding(monkeypatch):
    # The review must not consult the study implementation.
    from research.sequential import experiment, trial
    def fail(*a,**kw):
        pytest.fail("non-independent replay")
    for module,fields in [(model,("generate","simulate","solve","baseline")),
                          (experiment,("study","plans","observed","settle","draws")),
                          (published,("plans","allocate","thresholds")),
                          (trial,("execute","advance","settle")),
                          (original_checks,("integrate_arm","expectation","check_plan"))]:
        for field in fields:
            monkeypatch.setattr(module,field,fail)
    report=panel.verify()
    assert report["feasible"]==92334 and report["crossings"]==42
    assert report["trials"]==13500000 and report["statistics"]==1482
    assert report["integrals"]==1314 and report["max_integral_error"]<1e-8
    assert report["fwer"]["null"]["adjacent"]==pytest.approx(14293/300000)
    assert report["fwer"]["volatile"]["adjacent"]>.27
    for mode in ("benefit","mixed","delayed"):
        assert report["losses"][mode]==dict(observed_losses=30,integrated_losses=30)
    assert len(report["roundoff"])==27 and report["max_spurious_se"]<2e-15
    assert all(s.endswith(("trial_loss_k","during_k")) for s in report["roundoff"])
    assert set(report["outside_95"])=={"differences.volatile.adjacent-bonf."+f for f in ("fwer","wrong")}



def test_p12_stdin_json_and_exit(data,monkeypatch,capsys):
    from io import BytesIO
    import sys
    from types import SimpleNamespace
    from . import __main__ as cli

    def send(raw,args,exit_code):
        monkeypatch.setattr(sys,"stdin",SimpleNamespace(buffer=BytesIO(raw)))
        monkeypatch.setattr(sys,"argv",["review",*args])
        assert cli.main()==exit_code
        captured=capsys.readouterr()
        response=json.loads(captured.err if exit_code else captured.out)
        assert response["disclaimer"]==p12.NOTICE
        return response

    def wire(r):
        return json.dumps(dict(data=data,decision=r,cfg={})).encode()

    assert send(wire(GOLD),["--p12"],0)["feasible"]==3163
    assert send(wire(EQUAL),["--p12"],0)["shortfall_k"]>2400
    false=wire(dict(EQUAL,status="OPTIMAL",bound=EQUAL["objective"],gap=0.))
    assert "false OPTIMAL" in send(false,["--p12"],1)["error"]
    send(wire(GOLD),["--p12","--p12"],1)
    for item in (b"[]",b"\xff",b'{"data":{},"data":{}}',b"{",b"x"*65537):
        assert "error" in send(item,["--p12"],1)


def test_aggregate_corruption_caught_without_file_digest():
    key=("methods","null","fixed")
    rows={key:{"fwer":[(.5,.25,None)]*30}}
    s=.5/sqrt(300000)
    cell=dict(mean=.5,se=s,sd_seed=0.,lo_seed=.5,hi_seed=.5,ci95=[.5-1.96*s,.5+1.96*s])
    table={"methods":{"null":{"fixed":{"fwer":cell}}}}
    assert panel.verify_summary(rows,table)["statistics"]==1
    for field in ("mean","se","ci95"):
        altered=deepcopy(table)
        altered["methods"]["null"]["fixed"]["fwer"][field]=0.
        with pytest.raises(ValueError):
            panel.verify_summary(rows,altered)
    # 3307.8 is the constant path value in 5201. The panel mean 3363.22
    # is not itself a valid path value on the 1/60 grid.
    assert panel.moment(np.full(panel.R,3307.8))==(3307.8,0.)
    with pytest.raises(ValueError,match="units"):
        panel.moment(np.full(panel.R,3363.22))

