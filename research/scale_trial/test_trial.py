"""Development-only fault injection. No production seed file is created or opened."""
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import sys

import pytest

from research.stream_scale.journal import MAX_RECORD
from . import HERE,ROOT,NOTICE,ZERO,digest,canonical,same,stream
from . import registration as reg, runner, strict, kernel, __main__ as cli


@pytest.fixture
def home():
    with TemporaryDirectory(dir=HERE) as tmp:
        yield Path(tmp)


def session(home):
    p = reg.build(digest(reg.DEV),True)
    b = runner.Batch(home,p,digest(p))
    b.approve("100k",digest("dry")[:40],digest("review"))
    return b


def test_tail_by_exhaustive_draws_and_threshold():
    for h in range(5):
        a,b = reg.tail(10,5,4,h)
        groups = list(combinations(range(10),4))
        assert b==len(groups) and a==sum(sum(i<5 for i in group)>=h for group in groups)
    for h in [19,20,30]:
        rows = [dict(hit=i<h,g0=10) for i in range(30)]
        assert reg.decision(rows,False)["confirmed"]==(h>=20)
        with pytest.raises(ValueError):
            reg.decision(rows[:-1],False)
    with pytest.raises(ValueError):
        reg.decision([dict(hit=True,g0=0)]*30,False)


def test_preflight_requires_all_r139_rejections():
    report = cli.challenge()
    assert len(report)==5 and all(v["blocked"] and v["mode"]=="FAILED" for v in report.values())


def test_freeze_and_bad_schema_development_only(home):
    f = home/"dry.json"
    pin = reg.freeze(f,digest(reg.DEV),True)
    reg.verify(reg.read(f),pin)
    with pytest.raises(FileExistsError):
        reg.freeze(f,digest(reg.DEV),True)
    with pytest.raises(ValueError):
        reg.seeds(reg.read(f),f)
    # All malformed cases below consist solely of public development numbers.
    for body in [b"[17,42,59]\n",b"[17, 42]\r\n",canonical([17]*30),b"[true]"]:
        g = home/"malformed"
        g.write_bytes(body)
        with pytest.raises(ValueError):
            reg.seeds(dict(dry=False,seeds_sha256=reg.raw_hash(body)),g)


def test_drift_and_no_ungated_read(home,monkeypatch):
    p = reg.build(digest(reg.DEV),True)
    b = runner.Batch(home,p,digest(p))
    monkeypatch.setattr(reg,"seeds",lambda *a:pytest.fail("opened before approval"))
    with pytest.raises(ValueError):
        b.batch()
    with pytest.raises(ValueError):
        b.approve("1m",digest("a")[:40],digest("b"))
    monkeypatch.setattr(reg,"machine",lambda:dict(fake=True))
    with pytest.raises(ValueError):
        b.approve("100k",digest("a")[:40],digest("b"))


def test_partition_cache_and_synthetic_shape_budget(home):
    b = session(home)
    b.batch(steps=6)
    j = kernel.Partition(b.case(0),b.p,"100k",0,17,kernel.Budget())
    assert j.get(5) is j.get(5)
    alloc = j.get(5)
    # Dimension check only, no additional offers or solver calls.
    synthetic = dict(settings=[alloc["settings"][0]]*1000,
                     proof={k:dict(code=0,prices=[[0.,0.,0.,.48]]*1000,
                                   mix=[[.25]*4+[0.]*38]*1000) for k in ("P","F")})
    assert len(canonical(synthetic))+1024<MAX_RECORD
    assert len(gzip.compress(canonical(synthetic)))<MAX_RECORD
    assert reg.layout(False)["10m"]["seconds"]==7200


def test_order_resume_seal_and_stale_anchor(home):
    b = session(home)
    b.batch(steps=3)
    assert b.state.mode=="PAUSED" and b.state.spent>0
    with pytest.raises(ValueError):
        runner.Batch(home,b.p,b.pin,ZERO)
    c = runner.Batch(home,b.p,b.pin,b.head)
    c.batch(limit=1)
    rec = c.state.runs["100k"][0]
    assert rec["attempts"]==2 and rec["elapsed_s"]>b.state.spent
    assert rec["metrics"]["g0"]==4050 and rec["metrics"]["g1"]==346
    with pytest.raises(ValueError):
        c.certify()
    c.batch()
    assert c.state.primary is None
    with pytest.raises(ValueError):
        c.batch()
    c.certify()
    assert c.state.primary["inference"] is None
    with pytest.raises(ValueError):
        c.approve("1m",digest("switched")[:40],digest("review"))
    c.approve("1m",c.state.git,digest("review"))
    assert c.status()["completed"]=={"100k":3,"1m":0,"10m":0}


def test_loss_of_process_recovery_and_overspend(home,monkeypatch):
    b = session(home)
    b.append("OPEN",dict(attempt=1,checkpoint=ZERO))
    with pytest.raises(ValueError):
        b.recover("not-a-head")
    b.recover(ZERO)
    b.batch(limit=1)
    assert b.state.runs["100k"][0]["attempts"]==2
    b.append("OPEN",dict(attempt=1,checkpoint=ZERO))
    now = b.history[-1]["time_ns"]
    monkeypatch.setattr(runner.time,"time_ns",lambda:now+181*10**9)
    b.recover(ZERO)
    assert b.state.mode=="FAILED"


@pytest.mark.parametrize("fault",["infeasible","no_prices","negative_count","pooled_empty",
                                  "lp_conflict","lp_stopped","lost_columns","changed_data"])
def test_r139_stops_and_keeps_error(home,monkeypatch,fault):
    b = session(home)
    solve,lp,columns,observed = stream.model.solve,strict.linprog,strict.columns,strict.observed
    calls = []
    def answer(*a):
        raw = solve(*a)
        calls.append(1)
        if fault=="infeasible":
            raw["status"]="INFEASIBLE"
        if fault=="no_prices":
            del raw["prices"]
        if fault=="negative_count":
            raw["variables"]=-1
        if fault=="pooled_empty" and len(calls)==5:
            raw.update(status="OPTIMAL",method="empty",rows=[],objective=0.,variables=0,
                       eligible_positive=0,bound=0.,gap=0.)
        return raw
    def program(*a,**kw):
        sol = lp(*a,**kw)
        if fault.startswith("lp_"):
            sol.success = fault=="lp_conflict"
            sol.status = 1
        return sol
    def inputs(*args):
        d = observed(*args)
        if fault=="changed_data" and len(calls)==4:
            d["consent"][61]=False
        return d
    monkeypatch.setattr(stream.model,"solve",answer)
    monkeypatch.setattr(strict,"linprog",program)
    monkeypatch.setattr(strict,"observed",inputs)
    if fault=="lost_columns":
        monkeypatch.setattr(strict,"columns",lambda *a:[([0]*4,0.)] if len(calls)==2 else columns(*a))
    why = {"lost_columns":"lost incumbent column","lp_conflict":"LP status conflict",
           "no_prices":"missing or invalid price","negative_count":"false status or variable count",
           "pooled_empty":"false status or variable count"}
    with pytest.raises(ValueError,match=why.get(fault)):
        b.batch(limit=1)
    expected = {"lost_columns":2,"lp_conflict":5,"no_prices":1,"negative_count":1,"pooled_empty":6}
    if fault in expected:
        assert len(list(b.case(0).glob("*.json.gz")))==expected[fault]
    c = runner.Batch(home,b.p,b.pin,b.head)
    assert c.state.mode=="FAILED" and c.state.failed and not c.state.runs["100k"]
    with pytest.raises(ValueError):
        c.batch()
    with pytest.raises(ValueError):
        c.approve("1m",digest("dry")[:40],digest("review"))


def test_lp_mix_fault(home):
    b = session(home)
    b.batch(steps=6)
    j = kernel.Partition(b.case(0),b.p,"100k",0,17,kernel.Budget())
    j.get(5)["proof"]["P"]["mix"][0][0]+=1
    with pytest.raises(ValueError,match="LP mix"):
        kernel.verify(j,partial=True)


def test_verify_no_solver_and_corrupt_chain(home,monkeypatch):
    b = session(home)
    b.batch(limit=1)
    j = kernel.Partition(b.case(0),b.p,"100k",0,17,kernel.Budget())
    def fail(*a,**kw):
        pytest.fail("no solver or latent score permitted")
    monkeypatch.setattr(stream.model,"solve",fail)
    monkeypatch.setattr(strict,"linprog",fail)
    monkeypatch.setattr(stream.model,"evaluate",fail)
    assert same(kernel.verify(j),b.state.runs["100k"][0]["metrics"])
    j.path(2).write_bytes(b"damaged")
    with pytest.raises((ValueError,OSError)):
        b.receipts()


def test_repeated_cli_flag_before_access(monkeypatch):
    monkeypatch.setattr(cli,"command",lambda *a:pytest.fail("called with duplicate flag"))
    monkeypatch.setattr(sys,"argv",["trial","batch","--count=1","--count","2"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code==2


def test_event_tampering_and_dead_session(home):
    b = session(home)
    b.batch(steps=2)
    path = b.path(1)
    raw = json.loads(path.read_bytes())
    raw["index"]=1
    path.write_bytes(canonical(raw))
    with pytest.raises(ValueError):
        runner.Batch(home,b.p,b.pin)


def test_publication_before_receipt_and_rollback(home):
    b = session(home)
    b.append("OPEN",dict(attempt=1,checkpoint=ZERO))
    j = kernel.Partition(b.case(0),b.p,"100k",0,17,kernel.Budget(),create=True)
    kernel.execute(j,limit=3)
    last = j.root/"000002.anchor"
    last.unlink()
    b = runner.Batch(home,b.p,b.pin,b.head)
    b.recover(j.head)
    b.batch(limit=1)
    assert last.read_bytes()==j.marker(2) and b.state.runs["100k"][0]["attempts"]==2
    b.batch(steps=2)
    b.append("OPEN",dict(attempt=2,checkpoint=b.state.anchor))
    (b.case(1)/"000001.json.gz").unlink()
    (b.case(1)/"000001.anchor").unlink()
    from research.stream_scale.journal import load
    b.recover(load(b.case(1)/"000000.json.gz")["sha256"])
    assert b.state.mode=="FAILED" and b.state.failed["error"]=="Rollback"


def test_empty_and_consistent_local_diagnostics(monkeypatch):
    d = stream.build_block(0,250,17,50)[0]
    b = strict.Block.load(d)
    picks,raw,v,diag = strict.solve(d,b,[0]*4)
    assert not picks and raw==[0.]*4 and not v and diag["search_code"] is None
    assert diag["variables"]==diag["eligible_positive"]==0
    orig = strict.traced
    def alter(local):
        ans,trace = orig(local)
        trace[0].status=3
        trace[0].success=False
        return ans,trace
    monkeypatch.setattr(strict,"traced",alter)
    with pytest.raises(ValueError,match="local price search"):
        strict.solve(d,b,strict.limits(250))


def test_full_column_set_and_input_drift_before_publish(home,monkeypatch):
    b = session(home)
    j = kernel.Partition(b.case(0),b.p,"100k",0,17,kernel.Budget(),create=True)
    kernel.execute(j,limit=6)
    a = j.get(1)
    assert a["picks"][0]==786
    orig = strict.observed
    d = orig(0,250,17)
    table = strict.Block.load(d)
    strict.incumbent(a["columns"][:-1],table,a["picks"],a["objective_k"])
    with pytest.raises(ValueError,match="column lattice"):
        strict.check_columns(d,table,a["raw"],a["raw"],a["picks"],a["columns"][:-1])
    for field in ("consent","recent","risk","eligible","day","days","value","product"):
        def drift(*args):
            d = orig(*args)
            if field in ("consent","recent","risk"):
                d[field][61]={"consent":False,"recent":3,"risk":.5}[field]
            elif field=="eligible":
                d[field][786]=False
            elif field=="value":
                d[field][786]+=1
            elif field=="days":
                d[field]=[]
            elif field=="day":
                d[field]=d[field][:,None]
            else:
                d[field]=d[field].astype("int32")
            return d
        monkeypatch.setattr(strict,"observed",drift)
        with pytest.raises(ValueError,match="inputs changed"):
            kernel.execute(j,limit=1)
        assert len(j.heads)==6


def test_all_duplicate_arguments(monkeypatch,capsys):
    monkeypatch.setattr(cli,"command",lambda *a:pytest.fail("access before validation"))
    common = "registration-sha256 expect-head "
    commands = {"batch":common+"seeds count max-new","check":common+"seeds",
                "recover":common+"case-head","gate":common+"stage git-commit review-sha256",
                "freeze":"seeds-sha256","status":"registration-sha256"}
    for command,flags in commands.items():
        for name in flags.split():
            for option in ([f"--{name}=1"],[f"--{name}","1"]):
                for other in ([f"--{name}=2"],[f"--{name}","2"]):
                    monkeypatch.setattr(sys,"argv",["trial",command,*option,*other])
                    with pytest.raises(SystemExit) as exc:
                        cli.main()
                    assert exc.value.code==2 and "duplicate option" in capsys.readouterr().err


def test_exact_ticks_at_binary64_boundaries():
    import numpy as np
    from .scan import rounded
    from research.stream_bound.integer import ticks
    v = np.array([-9999.,-.125,-1e-9,0.,1e-9,.1,.125,1.,9999.])
    a = np.r_[v,np.nextafter(v,-np.inf),np.nextafter(v,np.inf)]
    for fast,ref in zip(rounded(a),ticks(a),strict=True):
        assert np.array_equal(fast,ref)
    with pytest.raises(ValueError):
        rounded(np.array([np.inf]))


@pytest.mark.parametrize("seed",reg.DEV)
def test_scan_equal_to_scalar_over_every_large_development_block(seed):
    from research.stream_bound.audit import inspect_edges as original
    from .scan import inspect_edges
    from research.stream_bound import SCHEDULES
    for i in range(5):
        d = stream.build_block(10000*i,10000,seed,50)[0]
        points = dict(v0=[0,0,0,0],nested=[13,47,123456,470011],
                      shared=[10**15,10**15,10**15,10**10])
        old = [0.,0.,0.,.45]
        picks = {k:list(range(n,len(d["id"]),97)) for n,k in enumerate(SCHEDULES)}
        assert inspect_edges(d,points,old,picks)==original(d,points,old,picks)
