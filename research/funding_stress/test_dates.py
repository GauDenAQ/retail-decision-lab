"""Cases with synthetic dates and checks on a single approved development cohort."""
from dataclasses import replace
from itertools import product
import inspect

import numpy as np
import pytest

from . import dates, objective, search, oracle, settle, ledger_review, examples, study


@pytest.fixture(scope="module")
def data():
    ids,q,due,truth=dates.prepare(4501)
    obj=objective.build(q,due)
    count,top=search.solve(obj)
    plans=search.plans(obj,top)
    future=dates.p.future(truth,ids,q)
    return q,due,obj,count,top,plans,future


def test_protocol_scope():
    for x in (4500,4531,True,-1,4501.0):
        with pytest.raises(ValueError):
            dates.prepare(x)
    assert tuple(inspect.signature(study.decide).parameters)==("q","due")
    assert len(study.source())==64


def test_date_boundaries_and_conservation():
    m = np.array([[10.,20.],[9.,8.]])
    s = dates.levels(m,[1,4],[4,6])
    assert np.array_equal(s[:,:7],[[0,10,10,10,20,20,0],[0,9,9,9,8,8,0]])
    assert np.allclose(s.sum(axis=1),m @ np.array([3,2]))
    assert np.array_equal(dates.levels(m,[3,5],[4,6])[:,:7],
                          [[0,0,0,10,0,20,0],[0,0,0,9,0,8,0]])


@pytest.mark.parametrize("start,end",[(2,2),(2,1),(0,4),(1,398),(1.,2.),(-1,2)])
def test_invalid_interval(start,end):
    with pytest.raises(ValueError):
        dates.levels([[1.]],[start],[end])


def test_later_funds_cannot_cover_the_past():
    values=examples.inversion()
    assert values["ready"][0] < values["late"][0]
    assert values["ready"][1] > values["late"][1]
    assert examples.intraday()==[[-100,0],[100,0]]


def test_same_day_pool_and_cost_match_are_distinct():
    committed = np.array([[10.,0.],[0.,10.]])
    demand = committed[::-1]
    # Interchangeable money, yet neither tagged tenor provides a matched day.
    assert sum(objective.match(m,d)[1] for m,d in zip(committed,demand))==0
    assert np.array_equal(committed.sum(axis=0),demand.sum(axis=0))


def test_tail_includes_fraction_of_atom():
    values=np.zeros(256)
    values[:25]=20
    values[25:120]=10
    assert settle.tail90(values)==pytest.approx((500+6)/25.6)
    assert settle.tail90([9.])==9
    assert settle.tail90([0,0,0,0])==0


def test_expiry_does_not_imply_uncovered_need():
    supply=np.array([[0.,10.,0.,0.]])
    assert settle.bridge(supply,np.array([0.,10.,0.,0.]),0.)["breach_rate"]==0
    assert settle.bridge(supply,np.array([0.,10.,5.,0.]),5.)["breach_rate"]==0
    gap=settle.bridge(supply,np.array([0.,10.,5.,0.]),2.)
    assert gap["gap_k"]==3 and gap["days_short"]==1
    with pytest.raises(ValueError,match="Open maturity"):
        settle.bridge(supply,np.array([0.,10.,5.,1.]),2.)


def test_late_has_unavoidable_last_day_need():
    request = dates.target(1000,(31,31,31)).sum(axis=0)
    assert request[395]==22 and request[396]==0
    # Even if all funds exist up to day 394, no original scrip lasts through day 395.
    funding = request.copy()
    funding[395]=0
    assert settle.bridge(funding[None,:],request,20)["gap_k"]==2



def tiny():
    amounts=np.array([10000,20000,30000,40000])*100
    return dates.p.Known(np.array([0,1,4,5]),amounts,amounts//10,
                         np.array([.05,.1,.5,.9]),np.array([.01,.02,.03,.02]),
                         np.tile([92,182,365],(4,1)))


def test_exhaustive_tiny_scores_and_limits():
    q = tiny()
    due=np.array([1,17,2,24])
    obj=objective.build(q,due)
    count,top=search.solve(obj)
    best={k:-np.inf for k in top}
    seen=0
    for actions in product(range(4),repeat=4):
        total=0
        caps=[0,0,0]
        masks=[0,0,0]
        for i,j in enumerate(actions):
            if j:
                total+=int(q.cents[i])*20*int(q.days[i,j-1])+40*3650000
                caps[j-1]+=int(q.cents[i])
                masks[j-1]+=1<<int(q.group[i])
        if total>10000000*5*365 or any(v>s*100000 for v,s in zip(caps,[42,60,40])):
            continue
        seen+=1
        direct=oracle.direct(q,due,masks)
        for k,v in obj.values(masks).items():
            assert v==pytest.approx(direct[k],abs=1e-7)
            best[k]=max(best[k],direct[k])
    assert count==seen
    assert seen>10
    for k,proof in top.items():
        assert proof.objective==pytest.approx(best[k],abs=1e-7)
    oracle.certify(q,obj,count,top)


def test_cap_and_group_errors():
    L=dates.Limits.create(tiny())
    for masks in ((True,0,0), (1,1,0), (2**14,0,0), (1<<2,0,0), (0,0,1<<5),
                  ((1<<5)+(1<<4),0,0), (0,0,0,0)):
        with pytest.raises(ValueError):
            L.audit(masks)


def test_unseen_labels_do_not_enter_planning(data):
    q,due,obj,count,top,plans,f=data
    # Recompile forecasts with a different realization in memory.
    changed=replace(f,slope=np.zeros_like(f.slope))
    after=objective.build(q,due)
    other_count,other=search.solve(after)
    assert count==other_count and top==other
    keep,offers=settle.draws(changed,.08)
    assert all(np.array_equal(keep,y) for y in offers)
    row,reset=settle.ledger(q,due,plans["dated"],obj.limits,(keep,offers),"base")
    assert row["product_k"]==row["internal_k"]==row["net_bank_k"]==0.
    assert row["bonus_k"]==pytest.approx(row["organic_in_bonus_k"])
    assert row["score_k"]==pytest.approx(-row["contact_k"]-row["bonus_k"])
    assert reset["gap_k"]>=0


def test_forged_certificate_despite_a_feasible_choice(data):
    q,due,obj,count,top,plans,_=data
    bad=top.copy()
    bad["dated"]=search.Certificate((0,0,0),0.)
    assert obj.limits.audit(bad["dated"].masks)==0
    with pytest.raises(ValueError,match="bound differs"):
        oracle.certify(q,obj,count,bad)
    forged=dict(plans,dated=(0,0,0))
    with pytest.raises(ValueError,match="Wrong selected"):
        oracle.inspect(q,due,obj,forged,top)


def test_ledger_rejects_corruption(data):
    q,due,obj,_,_,plans,f=data
    case,alt=settle.ledger(q,due,plans["dated"],obj.limits,settle.draws(f,.08),"base")
    ledger_review.verify_one(q,due,f,plans["dated"],"base",case,alt)
    for key in ("score_k","tail90_k","bonus_k","reserved_k","internal_k","organic_in_bonus_k"):
        with pytest.raises(ValueError,match="ledger differs"):
            ledger_review.verify_one(q,due,f,plans["dated"],"base",
                                     dict(case,**{key:case[key]+.001}),alt)


def test_activation_delay_and_timing_domination(data):
    q,due,obj,_,_,plans,f=data
    pair=settle.draws(f,.08)
    for masks in plans.values():
        base,_=settle.ledger(q,due,masks,obj.limits,pair,"base")
        delayed,_=settle.ledger(q,due,masks,obj.limits,pair,"lag")
        late,_=settle.ledger(q,due,masks,obj.limits,pair,"late")
        for row in (base,delayed,late):
            assert row["bucket_score_k"]==pytest.approx(base["bucket_score_k"])
            assert row["timing_k"]>=-1e-7
            assert row["product_k"]-row["internal_k"]==pytest.approx(row["net_bank_k"])
            assert row["bonus_k"]+row["contact_k"]<=row["reserved_k"]+1e-6
        assert base["score_k"]>=delayed["score_k"]-1e-6
        assert delayed["gap_k"]>=base["gap_k"]-1e-6
        assert late["breach_rate"]==1

