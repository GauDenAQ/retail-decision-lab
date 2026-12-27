"""RDL-86. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import lab
import pytest

from research.trial_revision import demo, drift, limits, records
from retail_lab import engine
from .commands import HERE, TARGET, invoke
from .oracle import corrections, designs, drift_panel, near, payload
from .p12_oracle import exhaustive, score, verify_forecast


def test_independent_cash_and_1482_cells():
    assert corrections()==(1482,27)


def test_all_variance_corners():
    assert designs(payload("drift.json"))==(42,1920)


def test_all_drift_prices_and_integrals():
    count,error=drift_panel()
    assert count==294 and error<1e-10


def test_real_demo_scoped_here(monkeypatch,capsys):
    monkeypatch.setattr(demo,"HERE",HERE)
    assert demo.demo()==0
    out=json.loads(capsys.readouterr().out)
    assert out["verified"] and out["methods"]["solve"]["feasible"]==3163


def test_cli_files_and_bad_flags():
    good=TARGET/"golden.json"
    bad=TARGET/"forged.json"
    for origin,expected in ((good,0),(bad,1)):
        code,out=invoke("check",raw=origin.read_bytes())
        assert code==expected and out["verified"]==(expected==0)
    for args in (["check","--file="+str(bad),"--file",good],
                 ["check","--file",bad,"--file="+str(good)],
                 ["check","--fi",good],["drift","--verify","--verify"],
                 ["report","--save","--verify"]):
        code,out=invoke(*args)
        assert code==1 and not out["verified"]


@pytest.mark.parametrize("field,x",[("n",999),("profile","smoke"),("effect_scale",True),
                                     ("alpha",0),("alpha",.200001),("uncertainty",-.1),
                                     ("max_days",27.5),("replications",40001),("budget_k",-1),
                                     ("extra",0)])
def test_malformed_settings(field,x):
    golden=json.loads((TARGET/"golden.json").read_bytes())
    golden["cfg"][field]=x
    with pytest.raises(ValueError):
        records.one(json.dumps(golden).encode())


def test_saved_forecast_and_all_draws():
    for seed in range(5201,5231):
        with TemporaryDirectory(dir=HERE) as work:
            folder=Path(work)/"P12"
            engine.execute("P12","small",seed,Path(work))
            out=records.run_folder(folder)
            d=engine.read(folder/"input.json")
            cfg=engine.read(folder/"config.json")
            stats=engine.read(folder/"metrics.json")["methods"]
            values=exhaustive(d,cfg)
            for k,v in out["methods"].items():
                decision=engine.read(folder/(k+".json"))
                verify_forecast(d,cfg,decision,v,values)
                p,f=score(d,cfg,decision,seed)
                near(out["score_k"][k],p,k,1e-8)
                near(stats[k]["null_fwer"],f,k)


@pytest.mark.parametrize("params",[dict(budget_k=0),dict(max_days=0),dict(effect_scale=-1),
                                   dict(budget_k=5000,alpha=.001,max_days=60),
                                   dict(budget_k=120,alpha=.2,max_days=3,uncertainty=.6)])
def test_boundary_folders(params):
    with TemporaryDirectory(dir=HERE) as work:
        folder=Path(work)/"P12"
        engine.execute("P12","small",5201,Path(work),params=dict(params,replications=100))
        code,out=invoke("check-run","--folder",folder)
        assert code==0,out
        d=engine.read(folder/"input.json")
        cfg=engine.read(folder/"config.json")
        values=exhaustive(d,cfg)
        for k,v in out["methods"].items():
            verify_forecast(d,cfg,engine.read(folder/(k+".json")),v,values)


@pytest.fixture
def folder():
    with TemporaryDirectory(dir=HERE) as work:
        engine.execute("P12","small",5201,Path(work),params={"replications":100})
        yield Path(work)/"P12"


def update(folder,filename,change):
    file=folder/(filename+".json")
    contents=engine.read(file)
    change(contents)
    engine.write(file,contents)
    manifest=folder/"run_manifest.json"
    meta=engine.read(manifest)
    if filename in records.ORDER:
        meta["decisions"][filename]=engine.digest(file.read_bytes())
    else:
        meta[filename+"_hash"]=engine.digest(file.read_bytes())
    engine.write(manifest,meta)
    (folder/"integrity.sha256").write_text(engine.integrity(folder),"ascii")


@pytest.mark.parametrize("field",["alpha","seed","delta","profit","forged"])
def test_reject_inconsistent_folder(folder,field):
    if field in ("alpha","seed"):
        meta=engine.read(folder/"run_manifest.json")
        if field=="alpha":
            meta["command"].extend(["--set","alpha=0.1"])
        else:
            meta["seed"]=5202
            meta["command"][7]="5202"
        engine.write(folder/"run_manifest.json",meta)
        (folder/"command.log").write_text(" ".join(meta["command"])+"\nexit=0",encoding="utf8")
        (folder/"integrity.sha256").write_text(engine.integrity(folder),"ascii")
    if field=="profit":
        update(folder,"metrics",lambda m:m["methods"]["solve"].update(kpi=0.))
    if field=="delta":
        update(folder,"metrics",lambda m:m.update(delta=-123.))
    if field=="forged":
        fake=engine.read(folder/"baseline.json")
        fake.update(bound=fake["objective"],status="OPTIMAL",gap=0.,expanded=615)
        update(folder,"solve",lambda d:d.update(fake))
        def replace(m):
            v=m["methods"]
            v["solve"]=dict(v["baseline"],runtime_s=v["solve"]["runtime_s"],gap=0.,
                            status="OPTIMAL",bound=fake["objective"])
            m.update(delta=0.,delta_pct=0. if v["baseline"]["kpi"]>0 else None)
        update(folder,"metrics",replace)
        assert engine.audit_files(folder)["violations"]==0
    code,out=invoke("check-run","--folder",folder)
    assert code==1 and not out["verified"]


@pytest.mark.parametrize("field,value",[("checks",[]),("error","failed all tests")])
def test_conflicting_check_evidence(folder,field,value):
    update(folder,"test_report",lambda d:d.update({field:value}))
    assert engine.audit_files(folder)["violations"]==0
    code,out=invoke("check-run","--folder",folder)
    assert (code,out["verified"])==(1,False), "invalid evidence accepted: "+field


def test_cached_plan_cannot_destroy_certificate():
    plan=limits.plan(4)
    initial={k:tuple(tuple(row) for row in v) for k,v in plan.items()}
    try:
        try:
            plan["bands"]=()
        except TypeError:
            pass
        assert len(limits.certificate(4))==4
        assert limits.plan(4)==initial
    finally:
        if plan!=initial:
            plan.update(initial)


@pytest.mark.parametrize("sizes",[(81,180,100),(80,180)])
def test_calendar_requires_exact_block_sizes_and_strata(sizes):
    with pytest.raises((ValueError,TypeError)):
        drift.calendar([77,106,57],sizes,"bands")


def test_warm_risk_must_reject_non_integer():
    assert 0<drift.risk("edge",4,"bands")<1
    with pytest.raises((ValueError,TypeError)):
        drift.risk("edge",4.,"bands")
