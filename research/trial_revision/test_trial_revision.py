"""Only development inputs and local ephemeral folders, no saved study writes."""

from copy import deepcopy
from itertools import product
import json
from math import ceil, sqrt
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from . import NOTICE
from . import __main__ as cli, drift, limits, records
from .correction import identity
from .records import HERE, load, parse
from quality.trial_review import panel
from retail_lab import engine


def read(name):
    return parse(load(HERE/name,2**21))


@pytest.mark.parametrize("name,code", [("golden",0),("forged",1)])
def test_real_stdio(name,code):
    launch=["-m","research.trial_revision"]
    if sys.flags.isolated:
        # Embedded CPython ignores the working directory and PYTHONPATH.
        launch=["-c","import os,runpy,sys;sys.path[:0]=[os.getcwd(),os.path.abspath('src')];"
                "runpy.run_module('research.trial_revision',run_name='__main__',alter_sys=True)"]
    p=subprocess.run([sys.executable,"-B","-X","utf8",*launch,"check"],
                     cwd=HERE.parents[1],input=(HERE/(name+".json")).read_bytes(),
                     capture_output=True,timeout=20)
    assert p.returncode==code and not p.stderr
    obj=json.loads(p.stdout)
    assert obj["disclaimer"]==NOTICE
    if code:
        assert "false OPTIMAL" in obj["error"]
    else:
        assert obj["shortfall_k"]==0 and obj["feasible"]==3163


@pytest.mark.parametrize("args",[
    ["check","--file=x","--file","x"],["check-run","--folder=x","--folder=y"],
    ["drift","--save","--save"],["report","--verify","--save"],
    ["report","--save","--file=x"],["check","--fi=x"],["drift"],
    ["report","--save"],["drift","--save"]])
def test_reject_syntax_or_overwrite(args,monkeypatch,capsys):
    def bad(*a,**kw):
        pytest.fail("did work before validation")
    for module,key in ((cli,"corrected"),(drift,"measure"),(cli,"load"),(cli,"run_folder")):
        monkeypatch.setattr(module,key,bad)
    assert cli.main(args)==1
    assert json.loads(capsys.readouterr().out)["verified"] is False


@pytest.mark.parametrize("s",[b"{",b"{}",b"\xff",b'{"x":1,"x":2}',b'{"v":NaN}',
                              b'{"v":1e999}',b" "*65537],
                         ids=["partial","empty","encoding","duplicate","nan","overflow","length"])
def test_malformed(s):
    with pytest.raises(ValueError):
        records.one(s)


@pytest.fixture
def folder():
    # Keep even temporary engine evidence under the revision directory.
    with TemporaryDirectory(dir=HERE) as parent:
        engine.execute("P12","small",5201,records.Path(parent),params={"replications":100})
        yield records.Path(parent)/"P12"


def alter(path,name,change):
    obj=parse(load(path/name))
    change(obj)
    engine.write(path/name,obj)


def rehash(path,name):
    def update(meta):
        h=engine.digest((path/(name+".json")).read_bytes())
        if name in records.ORDER:
            meta["decisions"][name]=h
        else:
            meta[name+"_hash"]=h
    alter(path,"run_manifest.json",update)
    (path/"integrity.sha256").write_text(engine.integrity(path),encoding="ascii")


@pytest.mark.parametrize("change",[
    lambda t:t.update(checks=[]),
    lambda t:t.update(error="unexpected"),
    lambda t:t.update(test_suite="passed pytest"),
    lambda t:t["checks"].reverse(),
    lambda t:t["checks"].__setitem__(1,t["checks"][0]),
    lambda t:t.pop("test_suite"),
    lambda t:t.update(passed=1),
])
def test_rehashed_check_report_rdl93(folder,change,capsys):
    alter(folder,"test_report.json",change)
    rehash(folder,"test_report")
    assert engine.audit_files(folder)["violations"]==0
    assert cli.main(["check-run","--folder",str(folder)])==1
    out=json.loads(capsys.readouterr().out)
    assert out["verified"] is False and "test_report" in out["error"]


def test_conflicting_manifest_rdl93(folder):
    alter(folder,"run_manifest.json",lambda t:t.update(error="failed"))
    rehash(folder,"test_report")
    with pytest.raises(ValueError,match="manifest error"):
        records.run_folder(folder)


def test_proof_rejects_damaged_grid_rdl93(monkeypatch):
    grid=limits.plan(5)["bands"]
    for bad in ((),grid[:-1],grid+grid[-1:],grid[:1]+grid[:1]+grid[2:],
                grid[:-1]+((6,grid[-1][1]),),((2,float("inf")),)+grid[1:]):
        monkeypatch.setattr(limits,"plan",lambda n:{"bands":bad})
        with pytest.raises(ValueError):
            limits.certificate(5)


def test_independent_cached_results_rdl93():
    for n in (1,4,12):
        p=limits.plan(n)
        p.clear()
        assert len(limits.certificate(n))==min(n,4)
        assert 0<drift.risk("edge",n,"bands")<1
        for bad in (float(n),True,np.int64(n),0,13):
            with pytest.raises(ValueError):
                drift.risk("edge",bad,"bands")
            with pytest.raises(ValueError):
                limits.plan(bad)
    for data in drift.knots(24):
        with pytest.raises(ValueError):
            data.setflags(write=True)


def test_registration_vs_actual_count_rdl93():
    traffic=[77,106,57]
    sizes=[80,180,100]
    for n in (0,19,81,241,260,True,80.,None):
        with pytest.raises(ValueError):
            drift.calendar(traffic,[n,180,100],"bands")
    for flow in (traffic[:-1],traffic+[57],[0,106,57],[6,106,57],[77.,106,57]):
        with pytest.raises(ValueError):
            drift.calendar(flow,sizes,"bands")
    for counts in (sizes[:-1],sizes+[100]):
        with pytest.raises(ValueError):
            drift.calendar(traffic,counts,"bands")
    events=drift.calendar(traffic,sizes,"bands")
    # An interim look at 20 pairs can bill 22 when 11 people arrive each day.
    assert events[0][0][1]==1 and events[0][0][4:7]==(2,22,30)
    assert [branch[-1][5] for branch in events]==sizes
    assert [b[-1][5] for b in drift.calendar(traffic,[20,240,20],"fixed")]==[20,240,20]


def test_real_folder_and_consistent_forgery(folder,capsys):
    args=["check-run","--folder",str(folder)]
    assert cli.main(args)==0
    report=json.loads(capsys.readouterr().out)
    assert report["verified"] and report["methods"]["solve"]["shortfall_k"]==0
    # Make the fake solver's values, simulation scores, delta, timing and hashes agree.
    fake=parse(load(folder/"baseline.json"))
    fake.update(status="OPTIMAL",bound=fake["objective"],gap=0.,expanded=615)
    engine.write(folder/"solve.json",fake)
    def forge(row):
        stats=row["methods"]
        stats["solve"]=dict(stats["baseline"],status="OPTIMAL",gap=0.,
                            bound=fake["objective"],runtime_s=stats["solve"]["runtime_s"])
        row.update(delta=0.,delta_pct=0. if stats["baseline"]["kpi"]>0 else None)
    alter(folder,"metrics.json",forge)
    rehash(folder,"metrics")
    rehash(folder,"solve")
    assert engine.audit_files(folder)["violations"]==0
    assert cli.main(args)==1
    assert "false OPTIMAL" in json.loads(capsys.readouterr().out)["error"]


@pytest.mark.parametrize("name",["roles","kpi","input","seed","missing","data","delta","coverage"])
def test_rehash_attacks(folder,name):
    if name=="roles":
        engine.write(folder/"interim.json",parse(load(folder/"baseline.json")))
        rehash(folder,"interim")
    elif name=="kpi":
        alter(folder,"metrics.json",lambda x:x["methods"]["baseline"].update(kpi=1.))
        rehash(folder,"metrics")
    elif name=="input":
        alter(folder,"input.json",lambda x:x.update(counts=[322,442,236]))
        rehash(folder,"input")
    elif name=="seed":
        alter(folder,"run_manifest.json",lambda x:x.update(seed=5202))
        rehash(folder,"metrics")
    elif name=="missing":
        (folder/"validator.json").unlink()
    elif name=="data":
        (folder/"input.json").write_text('{"counts":[],"counts":[]}',encoding="utf8")
    elif name=="delta":
        alter(folder,"metrics.json",lambda x:x.update(delta_pct=777.))
        rehash(folder,"metrics")
    elif name=="coverage":
        alter(folder,"run_manifest.json",lambda x:x["methods"].append("solve"))
        rehash(folder,"metrics")
    with pytest.raises(ValueError):
        records.run_folder(folder)


def test_corrected_cells_only_and_constant_witness():
    a=panel.read()
    b=read("corrected.json")
    fixed=b["payload"]
    assert identity(fixed)==b["sha256"]
    assert fixed["posthoc"] and fixed["statistics"]==1482
    assert fixed["source_sha256_lf"]==panel.digest(panel.ORIGIN/"development.json")
    changed={r["path"]:r for r in fixed["changed"]}
    assert len(changed)==len(fixed["changed"])==27
    for key,row in changed.items():
        sec,case,method,field=key.split(".")
        v=a[sec][case][method][field]
        assert field in ("trial_loss_k","during_k")
        assert 0<v["se"]==row["old_se"]<2e-15 and row["old_ci95"]==v["ci95"]
        assert v["ci95"][0]==v["ci95"][1]
        # No arm of either policy can stop early in any of these cells.
        # Hence intake and day are deterministic, independent of release.
        for trace in a["traces"]:
            assert all(max(trace["plans"][k]["looks"])==1 for k in method.split("-"))
        v.update(se=0.,ci95=None)
    for k in ("methods","differences"):
        assert a[k]==fixed[k]
    assert fixed["methods"]["delayed"]["fixed"]["trial_loss_k"]["sd_seed"]>0


@pytest.mark.parametrize("filename,kind",[("corrected.json","report"),("drift.json","drift")])
def test_forged_artifact_with_new_digest(filename,kind,monkeypatch,capsys):
    pristine=read(filename)
    x=deepcopy(pristine)
    if kind=="report":
        x["payload"]["methods"]["delayed"]["fixed"]["trial_loss_k"]["se"]=1e-15
        monkeypatch.setattr(cli,"corrected",lambda:pristine["payload"])
    else:
        x["payload"]["primary"]["mean"]=.001
        monkeypatch.setattr(drift,"measure",lambda:pristine["payload"])
    x["sha256"]=identity(x["payload"])
    monkeypatch.setattr(cli,"load",lambda *a:json.dumps(x).encode())
    assert cli.main([kind,"--verify"])==1
    assert json.loads(capsys.readouterr().out)["verified"] is False


@pytest.mark.parametrize("blocks",range(1,13))
def test_corners_and_all_binary_sd_sequences(blocks):
    proof=read("drift.json")["payload"]["designs"][str(blocks)]
    thresholds=limits.plan(blocks)
    records.compare(proof["arms"],thresholds,tol=1e-11)
    records.compare(proof["proof"],limits.certificate(blocks),tol=1e-12)
    assert sum(x["upper"] for x in proof["proof"])<1/60
    combos=np.array(list(product([.65,1.5],repeat=blocks)))
    ix=np.arange(blocks)
    for rho in (0.,.35):
        mat=rho**np.abs(ix[:,None]-ix)
        prev=0
        for k,_ in thresholds["bands"]:
            cur=combos[:,:k]
            var=((cur@mat[:k,:k])*cur).sum(axis=1)
            assert np.all(var<=limits.maximum(k)+1e-12)
            if prev:
                earlier=combos[:,:prev]
                va=((earlier@mat[:prev,:prev])*earlier).sum(axis=1)
                cov=((earlier@mat[:prev,:k])*cur).sum(axis=1)
                scale,low,corr=limits.boxes(prev,k)
                location=np.searchsorted(low**2*prev,va+1e-12,side="right")-1
                assert location.min()>=0
                assert np.all(np.sqrt(var/k)<=scale[location]+1e-11)
                assert np.all(np.sqrt(va/prev)>=low[location]-1e-11)
                assert np.all(cov/np.sqrt(va*var)>=corr[location]-1e-11)
            prev=k


def test_integral_single_and_two_stages():
    from scipy.integrate import quad
    from scipy.special import ndtr
    from math import pi,exp
    for n in (2,4,8,12):
        assert drift.risk("edge",n,"fixed")==pytest.approx(1/60,rel=0,abs=1e-12)
    for case in drift.CASES:
        grid=limits.plan(2)["bands"]
        m,c=drift.parameters(case,grid)
        scale=sqrt(c[0,0])
        beta=c[0,1]/c[0,0]
        sd=sqrt(c[1,1]-beta*c[0,1])
        def f(x):
            density=exp(-.5*((x-m[0])/scale)**2)/(sqrt(2*pi)*scale)
            return density*ndtr((m[1]+beta*(x-m[0])-grid[1][1])/sd)
        p=ndtr((m[0]-grid[0][1])/scale)+quad(f,-1.5,grid[0][1],epsabs=1e-13)[0]
        assert drift.risk(case,2,"bands")==pytest.approx(p,rel=0,abs=1e-11)


def test_scalar_day_ledger_and_first_crossing():
    # Independent scalar reconstruction. No prefix arrays, no schedule helper.
    data,_,prefix=panel.inputs(5201)
    sizes=panel.allocate(data)
    flow=data["traffic"]
    shocks=np.diff(prefix[:50],axis=-1)
    for case,(s,rho,bias) in drift.CASES.items():
        for name in limits.METHODS:
            ev=drift.calendar(flow,sizes,name)
            x=drift.paths_common(shocks,case)
            actual=drift.paths.replay(ev,flow,drift.paths.WORLDS["benefit"],x,948)
            for i,trial in enumerate(shocks):
                spent=pairs=0
                gross=0.
                for g,d in enumerate((.65,1.7,1.9)):
                    total=u=0.
                    schedule=dict(limits.plan(sizes[g]//20)[name])
                    for k,eps in enumerate(trial[g],1):
                        u=eps if k==1 else rho*u+sqrt(1-rho*rho)*eps
                        total+=s[k-1]*u+bias[k-1]+d*sqrt(10)/(4+3*g)
                        if k not in schedule:
                            continue
                        z=total/sqrt(k)
                        win=z>schedule[k]
                        if win or z< -1.5 or k*20==sizes[g]:
                            break
                    assert actual[f"release_{g}"][i]==win
                    day=ceil(k*20/(flow[g]//7))
                    n=min(day*(flow[g]//7),sizes[g])
                    pairs+=n
                    spent+=n*(g+1)+day*(4+2*g)
                    gross+=(n+win*(90-day)*flow[g])*d
                assert actual["pairs"][i]==pairs and actual["spent_k"][i]==spent
                assert abs(actual["profit_k"][i]-gross+spent)<1e-8


def test_primary_and_adverse_cases():
    j=read("drift.json")
    p=j["payload"]
    assert j["sha256"]==identity(p)
    assert p["protocol_sha256_lf"]==drift.PIN==panel.digest(HERE/"PROTOCOL.md")
    assert [r["seed"] for r in p["traces"]]==list(panel.SEEDS)
    assert p["primary"]==p["summary"]["edge.null"]["bands"]["fwer"]
    assert p["primary"]["mean"]==pytest.approx(12208/300000)
    for case in drift.CASES:
        v=p["summary"][case+".null"]
        assert (v["bands"]["fwer"]["integral"]<.05)==(case not in {"outside","bias"})
        if case=="edge":
            assert v["guard"]["fwer"]["integral"]>.15
        for effects in ("null","benefit"):
            rows=p["summary"][case+"."+effects]
            for k in drift.METHODS:
                for i,f in enumerate(p["fields"][effects]):
                    avg=sum(t["cells"][case][effects][k][i] for t in p["traces"])/30
                    assert abs(rows[k][f]["mean"]-avg)<1e-8
    assert p["summary"]["clean.benefit"]["bands"]["profit_k"]["mean"]<0
    assert p["summary"]["edge.benefit"]["bands-union"]["power"]["mean"]>0
    assert p["summary"]["edge.benefit"]["bands"]["power"]["mean"]<p["summary"]["edge.benefit"]["fixed"]["power"]["mean"]



def test_diagnosis_of_both_versions(monkeypatch,capsys):
    fixed=read("corrected.json")["payload"]
    monkeypatch.setattr(cli,"corrected",lambda:fixed)
    old=panel.ORIGIN/"development.json"
    orig_hash=panel.digest(old)
    assert cli.main(["diagnose","--file",str(old)])==1
    out=json.loads(capsys.readouterr().out)
    assert out["invalid_count"]==27
    assert set(out["invalid"])=={x["path"] for x in fixed["changed"]}
    assert panel.digest(old)==orig_hash
    assert cli.main(["diagnose","--file",str(HERE/"corrected.json")])==0
    assert json.loads(capsys.readouterr().out)["invalid"]==[]


def test_opposite_conditioning_at_all_variance_corners():
    # Integrate on the previous Z axis, rather than the current Z axis.
    from scipy.integrate import quad
    from scipy.special import ndtr
    from math import pi,exp
    all_proofs=read("drift.json")["payload"]["designs"]
    for n in range(1,13):
        a=0
        prev=None
        for (b,z),proof in zip(limits.plan(n)["bands"],all_proofs[str(n)]["proof"],strict=True):
            if a:
                cur,past,rhos=limits.boxes(a,b)
                estimates=[]
                for u,v,r in zip(z/cur,prev/past,rhos):
                    def integrand(y):
                        return exp(-.5*y*y)*ndtr((r*y-u)/sqrt(1-r*r))/sqrt(2*pi)
                    value,error=quad(integrand,-np.inf,v,epsabs=2e-14,epsrel=1e-12)
                    assert error<1e-11 and value<proof["alpha"]
                    estimates.append(value)
                assert max(estimates)==pytest.approx(proof["integral"],abs=1e-12,rel=0)
            a,prev=b,z

