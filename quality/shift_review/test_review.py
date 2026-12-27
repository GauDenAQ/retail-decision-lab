"""Independent small controls. No full development run in the default suite."""
from copy import deepcopy
from fractions import Fraction
import csv
from io import StringIO

import pytest

from . import DEV, METHODS, NOTICE, bound, digest, source
from .audit import audit, check
from .ledger import Shift
from .oracle import Oracle, tiny

from research.shift_assignment import api, market


@pytest.mark.parametrize(("name","n","opt","expected","shared"), [
    ("deadline",5,135000,129000,129000),
    ("locked",2,38000,32400,32400),
    ("spill",5,150000,137600,140000),
    ("tiny",63,168006,Fraction(8237247,50),Fraction(1638649,10)),
])
def test_exhaust_all_schedules_and_all_weighted_outcomes(name,n,opt,expected,shared):
    p = tiny() if name=="tiny" else source.hand(name)[0]
    board, oracle = Shift(p), Oracle(p)
    plans = list(oracle.schedules())
    assert len(plans)==n
    assert max(oracle.nominal(r) for r in plans)==opt
    for r in plans:
        assert board.nominal(r)==oracle.nominal(r)
        for group in (False, True):
            assert board.expected(r,group)==oracle.expected(r,group)
    assert max(board.expected(r) for r in plans)==expected
    assert max(board.expected(r,True) for r in plans)==shared
    d,proof,notes = api.decide(p)
    upper, edges = bound.verify(board,proof)
    assert edges==notes["nominal"]["edges"]
    assert upper>=opt>=d["reference"]["nominal"]
    for plan in [*d.values(),notes["screen"]]:
        assert board.decision(plan,upper)==oracle.expected(plan["routes"])
    for prices in (proof["prices"], [0]*len(board.jobs), [1234567]*len(board.jobs),
                   [89999950]*len(board.jobs)):
        individual = oracle.staff_price(prices)
        assert [bound.charge(board,j,prices) for j in board.people]==individual
        assert board.empty+(sum(individual)+sum(prices))//1000 >= opt


def test_nominal_ceiling_is_not_an_expected_ceiling():
    p,_ = source.hand("deadline")
    p.update(horizon=25,jobs=p["jobs"][:1],prior=[[0]])
    d,proof,_ = api.decide(p)
    assert bound.verify(Shift(p), proof)==(60000,1)
    assert max(Oracle(p).nominal(r) for r in Oracle(p).schedules()) == 60000
    assert d["candidate"]["expected"] == 68000
    assert d["candidate"]["status"] == "BOUND_MET"


def test_shared_noise_reverses_the_ranking_despite_identical_marginals():
    # A two-job stress example with both common and independent shocks on the same inputs.
    p,_ = source.hand("spill")
    p["jobs"][0]["due"] = 25
    p["jobs"][1].update(due=50,value=105000)
    oracle = Oracle(p)
    d,_,_ = api.decide(p)
    a,b = (d[k]["routes"] for k in ("candidate","reference"))
    assert (a,b)==([[0,1]],[[1,0]])
    assert oracle.expected(a)-oracle.expected(b)==1160
    assert oracle.expected(a,True)-oracle.expected(b,True)==-2200


def test_ledger_cancellation_vs_reassignment_and_guard():
    r = api.example("locked")
    assert api.audit(r)==[]
    k = check(r)
    a = k["actual"]["candidate"]
    assert a["score"]==118000 and k["independent"]["candidate"]==32400
    assert (a["gross"],a["owner_fee"],a["change_fee"],a["queue_fee"])==(150000,18000,6000,8000)
    assert (a["moves"],a["retained"],a["guarded"],a["queued"])==(1,1,0,1)
    p,_ = source.hand("spill")
    p.update(change_fee=6000,queue_fee=8000)
    b = Shift(p)
    c = b.settle([[0,1]],[30,25])
    assert c["score"]==86000
    assert c["items"][1]["reason"]=="guard"
    assert (c["cancelled"],c["guarded"],c["queued"],c["switches"])==(1,1,1,0)
    assert c==b.settle([[0,1]],[30,35])
    assert c==api.score(p,[30,35],dict(a=dict(routes=[[0,1]])))["a"]


def test_skip_one_then_accept_next_and_never_read_guarded_time():
    p,_ = source.hand("spill")
    # Three long services before the two remaining jobs consume 15 extra minutes.
    p.update(horizon=75,prior=[[0,1,2,3,4]])
    p["jobs"] = [dict(p["jobs"][0],minutes=m,id=i,due=75)
                 for i,m in enumerate((10,10,10,30,10))]
    class Observed:
        def __len__(self):
            return 5
        def __getitem__(self,i):
            assert i != 3
            return [15,15,15,None,15][i]
    plan = dict(routes=p["prior"])
    r = api.score(p,Observed(),{"trial":plan})["trial"]
    assert Shift(p).settle(plan["routes"],Observed())==r
    assert r["guarded"]==1 and r["items"][4]["start"]==45
    assert r["items"][3]["end"] is None and r["items"][4]["end"]==60


def test_cut_exact_and_conditional_active():
    p = tiny()
    # The same observed censored interval admits two end times but not minute 20.
    ledger = Shift(p)
    assert ledger.distribution[0]==[(25,3),(30,1)]
    assert ledger.room==[35,45]
    for end in (25,30):
        assert ledger.settle([[2],[1]],[end,20,15,25,10,15])["items"][2]["start"]==end
    assert source.freeze([{"minutes":25}]*6,[list(range(6))],[0]*6)[-1]==[4,0,100,125]
    assert source.freeze([{"minutes":25}]*6,[list(range(6))],[0]*4+[5,5])[-1]==[4,0,100,None]
    # Alternate pending durations and an alternate admissible end for the active job.
    assert source.freeze(p["jobs"],p["prior"],[5]*6,20)==p["locked"]
    assert source.freeze(p["jobs"],p["prior"],[0,-5,-5,5,5,5],20)==p["locked"]


def test_same_input_across_noise_laws_and_no_scoring_in_decide(monkeypatch):
    p,one = source.create(DEV[0],"slowdown","smoke")
    q,two = source.create(DEV[0],"cluster","smoke")
    assert p==q and one!=two
    assert market.prepare(DEV[0],"slowdown","smoke")== (p,one)
    assert market.prepare(DEV[0],"cluster","smoke")== (q,two)
    base,zero = source.create(DEV[0],"base","smoke")
    away,alt = source.create(DEV[0],"absence","smoke")
    assert zero==alt and dict(away,absent=[])==base
    assert dict(p,extra=0)==base
    pending = set(Shift(p).pending)
    assert all(one[i]-zero[i] == 5*(i in pending) for i in range(len(one)))
    assert all(one[i]==two[i] for i in range(len(one)) if i not in pending)
    for area in range(4):
        assert len({two[i]-p["jobs"][i]["minutes"]-5 for i in pending
                    if p["jobs"][i]["region"]==area})<=1
    def hidden(*args,**kwargs):
        raise AssertionError("hidden duration or scenario requested")
    for name in ("prepare","draw","golden","make_world"):
        monkeypatch.setattr(market, name, hidden)
    for name in ("score","simulate","assemble"):
        monkeypatch.setattr(api, name, hidden)
    saved = deepcopy(p)
    assert api.decide(p,seconds=0)==api.decide(q,seconds=0)
    assert p==q==saved


@pytest.mark.parametrize("key", ["seed","scenario","durations","truth"])
def test_injection_of_hidden_signal_rejected(key):
    p,_ = source.hand("locked")
    with pytest.raises(ValueError):
        api.decide(dict(p,**{key:True}),seconds=0)
    p["jobs"][1][key] = 1
    with pytest.raises(ValueError):
        api.decide(p,seconds=0)



@pytest.mark.parametrize(("path","replace"), [
    (("unit",), "nghìn đồng"),
    (("seed",), 0),
    (("n",), 3.0),
    (("problem","locked",0,3),20),
    (("problem","absent"),[]),
    (("problem","change_fee"),0),
    (("decisions","candidate","routes"),[[1],[]]),
    (("decisions","candidate","routes"),[[],[1,1]]),
    (("decisions","candidate","routes"),[[],[2]]),
    (("decisions","candidate","routes"),[[],[0]]),
    (("decisions","candidate","routes"),[[],[True]]),
    (("decisions","candidate","queue"),[]),
    (("decisions","candidate","expected"),32401),
    (("decisions","candidate","gap"),1),
    (("decisions","candidate","status"),"OPTIMAL"),
    (("methods","candidate","guarded"),1),
    (("methods","candidate","items",0,"worker"),1),
    (("methods","candidate","items",1,"owner_fee"),0),
    (("methods","candidate","items",2,"queue_fee"),0),
    (("methods","candidate","wait_p95"),1.0),
    (("methods","candidate","loads",0),0),
    (("proof","prices",0),1),
    (("proof","prices",1),-1),
    (("proof","prices",2),False),
    (("proof","staff",1),0),
    (("proof","independent",),0),
    (("proof","scale",),1),
    (("proof","empty",),0),
    (("proof","ceiling",),42000),
    (("diagnostics","nominal","lp"),"empty"),
    (("diagnostics","nominal","edges"),0),
    (("diagnostics","search","accepted"),1),
    (("diagnostics","search","checked"),0),
    (("diagnostics","search","rounds",0,"move"),[[1,[]]]),
    (("diagnostics","search","rounds",0,"examined"),2000),
])
def test_reject_even_resealed_record(path,replace):
    r = api.example("locked")
    target = r
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = replace
    r.update(input_hash=digest(r["problem"]),decisions_hash=digest(r["decisions"]))
    assert audit(r)
    assert api.audit(r)


@pytest.mark.parametrize("claim",["mip","p07"])
def test_unearned_credit_for_mip_or_legacy(claim):
    r = api.example("locked")
    assert r["diagnostics"]["nominal"]["region_sources"] == ["baseline"]
    r["diagnostics"]["nominal"]["region_sources"][0]=claim
    assert "provenance" in audit(r)[0]
    assert api.audit(r)


@pytest.mark.parametrize("times", [[16,20,40],[20,16,40],[20.0,20,40],[15,20,40]])
def test_bad_duration_rejected_at_service(times):
    p,_ = source.hand("locked")
    routes = [[],[1]]
    with pytest.raises(ValueError):
        api.score(p,times,{"testing":{"routes":routes}})
    with pytest.raises(ValueError):
        Shift(p).settle(routes,times)


def test_no_solver_required_in_replay(monkeypatch):
    rows = [api.example(n) for n in source.HAND]
    def stop(*a,**kw):
        raise AssertionError("replaying with author code")
    for module,names in ((market,("prepare","draw","golden","make_world","announce")),
                         (api,("decide","audit","score","assemble","simulate","Board")),
                         (api.nominal,("solve","certificate","linprog","milp")),
                         (api.search,("choose",))):
        for name in names:
            monkeypatch.setattr(module,name,stop)
    for obj in rows:
        assert audit(obj)==[]


def test_csv_covers_each_field_and_worker():
    r = api.example("locked")
    a = check(r)
    table = api.export_csv(r)
    assert "\r" not in table
    reader = csv.DictReader(StringIO(table))
    rows = list(reader)
    assert len(rows)==len(METHODS)*r["n"]
    for method in METHODS:
        records = [row for row in rows if row["method"]==method]
        for row,item in zip(records,a["actual"][method]["items"],strict=True):
            expected = dict(seed="", scenario="locked", profile="gold", method=method,
                            **{k:"" if v is None else str(v) for k,v in item.items()})
            assert row==expected
    assert r["notice"]==NOTICE


def test_disabled_solver_obeys_fallback_and_pass_count():
    p,t = source.create(DEV[0],"base","smoke")
    result = api.decide(p,seconds=0,passes=0)
    r = api.assemble(DEV[0],"base","smoke",p,t,result)
    assert audit(r)==[] and api.audit(r)==[]
    assert r["diagnostics"]["search"]["rounds"]==[]
    assert r["diagnostics"]["screen"]==r["decisions"]["candidate"]
    assert r["diagnostics"]["nominal"]["mip"]=="limit"



def test_paired_regional_risk_uses_shared_latents_for_both_schedules():
    from .oracle import paired_cluster
    p = tiny()
    # Move the second employee and two of the pending jobs to a different region.
    p["staff"][1]["region"] = 1
    p["prior"] = [[0,2],[1,3]]
    for i in (1,3):
        p["jobs"][i]["region"] = 1
    o, b = Oracle(p), Shift(p)
    a, c = [[2,4],[1,3]], [[4,2],[3,1]]
    outcome = paired_cluster(b,a,c)
    changes = [(o.suffix(a,t,x)-o.suffix(c,t,x),w) for t,x,w in o.endpoints(a,True)]
    den = sum(w for _,w in changes)
    assert outcome["loss"] == Fraction(sum(w for d,w in changes if d<0),den)
    assert outcome["tie"] == Fraction(sum(w for d,w in changes if d==0),den)
    assert outcome["downside"] == Fraction(sum(max(-d,0)*w for d,w in changes),den)
    assert outcome["minimum"]==min(d for d,w in changes)
    assert outcome["maximum"]==max(d for d,w in changes)
    assert paired_cluster(b,a,a)["tie"] == 1



def test_stopping_when_an_improvement_exists_is_visible_to_reviewer():
    from . import local
    p,_ = source.hand("deadline")
    board = Shift(p)
    start = [[0,1]]
    report = {"rounds":[dict(region=0,examined=4,move=[])],"accepted":0,"checked":4,"truncated":0}
    with pytest.raises(ValueError,match="best move"):
        local.replay(board,start,start,report,1)
    report["rounds"][0]["move"] = [[0,[1,0]]]
    report["accepted"] = 1
    local.replay(board,start,[[1,0]],report,1)


def test_archive_pinned_and_time_accounting():
    from .check import LOCK
    from .panel import load, measurements, record
    data,key = load()
    assert key==LOCK and measurements(data["timings.csv"])["reused"]==32
    with pytest.raises(ValueError):
        measurements(data["timings.csv"].replace(b"smoke,19701,base,0,",b"smoke,19701,base,1,",1))
    with pytest.raises(ValueError):
        record(b'{"a":0,"a":0}\n')


def test_paired_statistics_reject_silently_dropped_ties_or_relabelled_scenario():
    from .panel import compare, contrast, match
    with pytest.raises(ValueError):
        contrast([0]*29)
    d = contrast([1]*10+[-1]*10+[0]*10)
    assert d["wins"]==d["losses"]==d["ties"]==10
    with pytest.raises(ValueError):
        compare(dict(d,mean=0.000001),d)
    r = api.example("locked")
    other = dict(r,scenario="cluster",decisions_hash="f"*64)
    with pytest.raises(ValueError, match="non-anticipation"):
        match(r,r,other)


def test_delayed_metric_excludes_exact_30_and_keeps_cancelled():
    from .posthoc import appointments
    p = dict(prior=[[0,1,2,3]],locked=[[0,0,0,20]],jobs=[dict(minutes=20)]*4)
    items = [dict(id=i,worker=worker,start=start) for i,worker,start in
             ((0,0,0),(1,0,50),(2,1,71),(3,None,None))]
    delivered = {k:dict(items=items,wait_p95=360.0) for k in METHODS}
    cohort = appointments(dict(seed=DEV[0],problem=p),delivered)["candidate"]
    assert cohort["failed"]=={2,3} and cohort["late"]=={2}
    assert cohort["row"]["fraction_later_or_cancelled"]==Fraction(2,3)
    assert cohort["row"]["same_staff"]==cohort["row"]["moved"]==cohort["row"]["cancelled"]==1


@pytest.mark.parametrize(("seed","scene","delta"),[(19727,"absence",-71727),(19721,"cluster",-48420)])
def test_crosscheck_the_largest_losses_without_solver(seed,scene,delta):
    from .check import case
    result = case(seed,scene)
    assert result["realized"] == delta == sum(row["delta"] for row in result["net_changes"])
    assert result["independent_mean"]>0
    if scene=="cluster":
        assert result["conditional"]["mean"] == -25734.76
        assert result["conditional"]["loss"] > .77
    else:
        assert [m["id"] for m in result["net_changes"]]==[26]

