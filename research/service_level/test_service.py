"""Pre-lock tests use development periods and small enumerations only."""

from copy import deepcopy
from itertools import product
import json
from math import comb
from pathlib import Path

import numpy as np
import pytest

from pilots.refill import api as old_api, engine, policy, spec
from projects.P13 import model
from studies.inventory import policy as previous

from . import ADAPTIVE, METHODS, NOTICE
from . import analysis, api, bound, planner, review, scoring

EXAMPLE = 2286987179293


def tiny():
    paths = np.array([[[0,1,1],[2,1,0],[0,0,2]],
                      [[2,0,1],[0,2,0],[1,0,1]]],dtype=np.int64)
    data = model.from_forecast([[1,1,1],[1,1,1]],[1,2],[2,2],3,
                               terminal=[1,2],trip_cost=3,penalty=12)
    return data,paths


def one(data,i,draws,orders,price,reset=False):
    total = 0
    for demand in draws:
        stock = data["initial"][i]
        for d,q in zip(demand,orders):
            if q:
                total += data["trip_cost"]
                stock = q if reset else max(stock,q)
            total += max(0,d-stock)*price
            stock = max(0,stock-d)
            total += stock*data["holding"]
        total += data["penalty"]*max(0,data["terminal"][i]-stock)
    return total


@pytest.mark.parametrize("price",[12,30,72])
def test_all_27_local_choices_and_global_menu(price):
    data,paths = tiny()
    menu,optimistic = planner.propose(data,paths,price)
    actual = planner.reprice(data,paths,menu,price)
    for i in range(2):
        for visits in range(4):
            options = [one(data,i,paths[i],order,price,reset=True)
                       for order in product(range(3),repeat=3) if sum(v>0 for v in order)==visits]
            assert min(options)==optimistic[i,visits]
            assert one(data,i,paths[i],menu[i,visits],price,reset=True)==min(options)
            assert one(data,i,paths[i],menu[i,visits],price)==actual[i,visits]>=min(options)
    old = [dict(id=0,day=1,target=1),dict(id=1,day=2,target=2)]
    original = model._book(data,old)
    options = [np.vstack((menu[i],original[i])) for i in range(2)]
    for limit in (2,3,4,5,6):
        rows,cost,prior = planner.choose(dict(data,visits=limit),paths,old,price)
        feasible = [sum(one(data,i,paths[i],pair[i],price) for i in range(2))
                    for pair in product(*options) if np.count_nonzero(pair)<=limit]
        assert cost==min(feasible)<=prior
        assert prior==sum(one(data,i,paths[i],original[i],price) for i in range(2))
        assert len(rows)<=limit
    if price==12:
        prior_menu,prior_cost = previous.menus(data,paths)
        np.testing.assert_array_equal(menu,prior_menu)
        np.testing.assert_array_equal(optimistic,prior_cost)
        np.testing.assert_array_equal(actual,previous.reprice(data,paths,prior_menu))


@pytest.mark.parametrize("cap",range(7))
def test_volume_bound_against_all_729_schedules(cap):
    data,paths=tiny()
    for i in range(3):
        d = paths[:,i,:]
        starting,limits = data["initial"],data["capacities"]
        values = []
        for flat in product(range(3),repeat=6):
            if sum(v>0 for v in flat)>cap:
                continue
            units = 0
            for j,stock in enumerate(starting):
                for t in range(3):
                    stock = max(stock,flat[3*j+t])
                    used = min(stock,d[j,t])
                    units += used
                    stock -= used
            values.append(units)
        assert max(values)==d.sum()-bound.minimum_lost(starting,limits,d,cap)
        assert max(values)==review.capacity_upper(starting,limits,d,cap)


def test_terminal_price_does_not_rise_with_service_price():
    data = model.from_forecast([[0]],[0],[3],1,terminal=[3])
    paths = np.array([[[0]]])
    empty = np.zeros((1,1,1),dtype=int)
    for weight in (12,30,72):
        assert planner.reprice(data,paths,empty,weight)[0,0]==36
        assert planner.intervals(data,paths,weight)[0][-1,0]==36
    # One order that costs 25 and leaves three bundles, versus an unmet final target.
    data = model.from_forecast([[0]],[0],[3],1,terminal=[3])
    demand = np.array([[0]])
    no,_ = scoring.score(data,"reference",[],demand,"x")
    yes,_ = scoring.score(data,"reference",[[0,0,3]],demand,"x")
    assert no["operating_k"]==0<yes["operating_k"]==28
    assert no["full_k"]==36>yes["full_k"]==28
    assert no["fill_rate"] is None and no["met"] and no["worst_decile"] is None


def test_network_average_can_hide_a_failing_machine():
    # Construct two machines and a 98% fleet.
    data = model.from_forecast([[98],[2]],[98,0],[98,2],1)
    out,local = scoring.score(data,"reference",[],np.array([[98],[2]]),"x")
    assert out["met"] and out["gap_bundles"]==0 and out["low_and_met"]
    assert out["fill_rate"]==.98 and out["below90"]==1 and out["worst_machine"]==0.
    assert local["short_days_mask"]==[0,1]
    masked = scoring.score(data,"simple",[],np.array([[98],[3]]),"y")[0]
    assert masked["gap_bundles"]==1 and masked["miss_pp"]==pytest.approx(98/101)
    assert masked["revision_k"]==300 and masked["operating_k"]==336



def test_unchanged_legacy_methods():
    dev = api.run(EXAMPLE,"shift")
    old = old_api.run(EXAMPLE,"shift")
    assert dev["input_hash"]==old["input_hash"]
    for m in ("baseline","reference","simple","candidate","state"):
        assert dev["decisions"][m]==old["decisions"][m]
        assert all(dev["methods"][m][key]==value for key,value in old["methods"][m].items())
        for mark,stamp in zip(dev["updates"][m],old["updates"][m]):
            assert all(mark[k]==v for k,v in stamp.items())


@pytest.fixture(scope="module")
def sample():
    data = api.paired(EXAMPLE)
    return json.loads(json.dumps(data,allow_nan=False))


def test_before_reversal_and_late_future(sample):
    low,pivot = sample["shift"],sample["reversal"]
    for m in METHODS:
        assert low["updates"][m][:3]==pivot["updates"][m][:3]
    data,rng = spec.public(EXAMPLE)
    forecast,initial,_ = api.commit(data)
    path = engine.future(data,rng,40)
    path[:,10:] = 9999
    for m in ("premium","reserve","simple"):
        rows,marks = api.follow(data,forecast,initial["reference"],m,path)
        assert rows==low["decisions"][m]
        assert marks==low["updates"][m]


def test_counterfactual_hidden_quantity_and_owned_arrays(monkeypatch):
    data,rng = spec.public(EXAMPLE)
    forecast,initial,_ = api.commit(data)
    left = np.full((180,14),100,dtype=np.int64)
    right = left*5
    observed = []
    old = planner.revise

    def inspected(data,forecast,key,t,window,budget,pending):
        for field in (window.available,window.served):
            assert field.flags.owndata and not np.shares_memory(field,left)
            assert not np.shares_memory(field,right)
            assert np.all(field<=39)
        observed.append(t)
        return old(data,forecast,key,t,window,budget,pending)

    monkeypatch.setattr(planner,"revise",inspected)
    for m in ("simple","premium","reserve","candidate"):
        a = api.follow(data,forecast,initial["reference"],m,left)
        b = api.follow(data,forecast,initial["reference"],m,right)
        assert a==b
        assert scoring.score(data,m,a[0],left,"x")[0]["shortage_bundles"] < (
            scoring.score(data,m,b[0],right,"x")[0]["shortage_bundles"])
    assert observed==[4,7,10]*8
    zero = np.zeros((2,3),dtype=int)
    assert policy.estimate(np.ones_like(zero),policy.Window(zero,zero),censored=True)==1.
    assert policy.estimate(np.ones_like(zero),policy.Window(zero,zero),censored=False)==.2
    with pytest.raises(ValueError):
        planner.revise(data,forecast,"premium",4,policy.Window(zero,zero),604,[])


def test_no_calls_into_scheduler_from_audit(sample,monkeypatch):
    def fail(*args,**kwargs):
        raise AssertionError("Not independent")
    for module,fn in ((api,"run"),(api,"follow"),(policy,"estimate"),(planner,"choose"),
                      (planner,"revise"),(model,"_allocate"),(engine,"future"),(scoring,"score"),
                      (bound,"minimum_lost"),(api,"_build"),(model,"baseline")):
        monkeypatch.setattr(module,fn,fail)
    assert api.audit(sample["base"])==[]


@pytest.mark.parametrize("mode",["seed","future","field","switch","tamper","quota","reprice","buffer",
                                  "bound","price","ordinal","proposal","threshold","label","day","window"])
def test_audit_rejects_changes(sample,mode):
    x=deepcopy(sample["reversal"])
    update = x["updates"]["premium"][1]
    if mode=="seed":
        x["seed"] = True
    elif mode=="future":
        x["unmet"]=0
    elif mode=="field":
        x["methods"]["simple"]["operating_k"] -= 1
    elif mode=="switch":
        x["scenario"]="shift"
    elif mode=="tamper":
        x["decisions"]["reference"][0][2] = 41
    elif mode=="quota":
        update["remaining"]+=1
    elif mode=="reprice":
        update["pricing"]["projected_sum_k"]-=1
    elif mode=="buffer":
        x["updates"]["simple"][1]["proposal"][-1][2]=1
    elif mode=="bound":
        x["bounds"]["min_lost_free"]+=1
    elif mode=="price":
        update["pricing"]["price"]=12
    elif mode=="ordinal":
        x["machine"]["reference"]["short_days_mask"][3] ^= 8
    elif mode=="proposal":
        update["proposal"].append(update["proposal"][-1])
    elif mode=="threshold":
        x["methods"]["candidate"]["met"]=1
    elif mode=="label":
        for table in ("methods","updates","machine","decisions"):
            v = x[table]
            v["shield"],v["reserve"] = v["reserve"],v["shield"]
    elif mode=="day":
        update["day"] = 7
    elif mode=="window":
        update["observed"] = x["updates"]["premium"][2]["observed"]
    assert api.audit(x)


def test_registration_and_fixed_cohort():
    dv,ev = map(api.seeds,("development","evaluation"))
    old = json.loads((api.ROOT.parents[1]/"adaptive/pilot-plan.json").read_text(encoding="utf-8"))["refill"]
    assert len(old)==100 and len(dv)==32 and len(ev)==150
    assert len(set((*dv,*ev,*old)))==282 and EXAMPLE in dv
    with pytest.raises(ValueError):
        api.group(old[0])
    with pytest.raises(ValueError):
        api.seeds("none")
    with pytest.raises(ValueError):
        analysis.select({"shift":{m:[{"seed":1}] for m in ("premium","shield","reserve")}})


def test_binomial_coverage_and_equalities():
    def mass(k):
        return sum(comb(150,i)*9**(150-i) for i in range(k+1))/10**150
    k = analysis.tolerance_index(150)
    assert k==4
    assert mass(k)<=.05/27<mass(k+1)
    assert analysis.lower(146,150)>=.90>analysis.lower(145,150)
    assert analysis.tolerance_index(32)==-1
    assert analysis.rate({"demand_bundles":0,"served_bundles":0})==1
    assert analysis.rate({"demand_bundles":100,"served_bundles":98})*100==98


def test_threshold_and_fees_tiny():
    d = {k:dict(threshold_fraction=f"{p}/100",acceptance=p>=98,means=dict(operating_k=c))
         for k,p,c in (("premium",98,500),("reference",99,800),("candidate",96,460),
                       ("baseline",95,600),("simple",96,460))}
    order = analysis.frontier(d)
    assert [q["method"] for q in order]==["simple","premium","reference"]
    assert [q["through"] for q in order]==[.96,.98,.99]
    assert analysis.fee_sensitivity(d)["tie_per_revision_k"]==200
    d["reference"]["acceptance"]=False
    assert analysis.fee_sensitivity(d)["tie_per_revision_k"] is None

