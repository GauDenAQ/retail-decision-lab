"""RDL-91 · Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from dataclasses import replace
from itertools import permutations,product
import json

import pytest

from .oracle import CASES,DESIGN,FEES,NOTICE,batch,knapsack,np,predictions
from .review import HERE,version
from .versions import evidence
from .coupling import covariance
from research.uplift import allocate,api,learn,off_policy,schema,simulate


def brute(uid,scores,budget):
    # Enumerate complete portfolios; tie order by action at largest ID first.
    options=[]
    descending=np.argsort(uid)[::-1]
    for choices in product(range(3),repeat=len(uid)):
        if sum(int(FEES[a]) for a in choices)>budget:
            continue
        value=sum(round(1000*float(scores[i,a-1])) for i,a in enumerate(choices) if a)
        options.append((-value,tuple(choices[i] for i in descending),choices))
    objective,_,actions=min(options)
    return list(actions),-objective


@pytest.mark.parametrize("b",[0,3,4,7,8,11,12,13,15,16,20,24,36,61])
def test_full_portfolio_ties_and_unused_quota(b):
    uid=np.array([18,1,9,7,11])
    scores=np.array([[0.,-.75],[1.,3.],[.0025,5.],[1.,3.],[1.,3.]])
    expect=brute(uid,scores,b)
    a,total=allocate.optimize(uid,scores,b)
    assert (a.tolist(),total)==expect
    order=np.argsort(uid)
    chosen,opt=knapsack(np.rint(scores[order]*1000).astype(np.int64),b)
    assert (chosen[np.argsort(order)].tolist(),opt)==expect
    a2,opt2=allocate.optimize(uid[::-1],scores[::-1],b)
    assert np.array_equal(a2[::-1],a) and opt2==opt


def test_tie_does_not_imply_minimum_spend():
    x=np.array([[0.,3.],[3.,-1.]])
    actions,opt=allocate.optimize(np.array([1,2]),x,12)
    assert opt==3000 and actions.tolist()==[2,0]
    assert brute(np.array([1,2]),x,4)==([0,1],3000)


@pytest.mark.parametrize("dtype",[np.int16,np.float16])
def test_narrow_scores_must_not_silently_change_optimum(dtype):
    try:
        a,opt=allocate.optimize(np.array([1]),np.array([[40,50]],dtype=dtype),12)
    except (ValueError,TypeError):
        return  # Explicit rejection of an unsupported type is also safe.
    assert (a.tolist(),opt)==([2],50000)


def small(arms):
    n=len(arms)
    x=schema.Eligible(0,np.arange(40960,40960+n),np.ones(n,bool),np.full(n,.3),np.full(n,.2),
                      np.zeros(n,int),np.zeros(n,int),
                      np.array([.1]*3+[.9]*3+[np.nan]*3+[.9]*(n-9)),np.full(n,10000.))
    return schema.Trial(x,np.full(n,93),np.array(arms),x.propensity,(np.array(arms)==1).astype(int))


def test_ratio_narrow_scores_do_not_erase_contacts():
    x=small([0,1,2]*3).x
    try:
        a=allocate.ratio(x,np.tile(np.array([40,50],np.int16),(x.count,1)))
    except (ValueError,TypeError):
        return
    assert a.tolist()==[1]*9


def test_unconditional_identity_and_selection_caveat():
    values=[]
    for a in range(3):
        log=small([0,1,2]*3+[a])
        action=np.array([0]*9+[1])
        value=off_policy.evaluate(log,action,np.zeros((10,3)))
        values.append(value["aipw_k"])
        assert value["aipw_k"]==value["ipw_k"]
    assert np.dot(DESIGN[1],values)==pytest.approx(156.)
    # With exactly 3 in each stratum and requiring empirical support, all six
    # permutations are equally probable conditional on a usable log.
    given_pass=[]
    for order in permutations(range(3)):
        log=small([0,1,2]+list(order)+[0,1,2])
        action=np.zeros(9,int)
        action[3]=1
        given_pass.append(off_policy.evaluate(log,action,np.zeros((9,3)))["aipw_k"])
    assert np.mean(given_pass)==pytest.approx(160/.5/3-4)
    assert np.mean(given_pass)!=pytest.approx(156.)


def test_trial_reject_missing_cutoff():
    with pytest.raises((TypeError,ValueError)):
        small([0,1,2]*3).check(0,float("nan"))


def test_late_label_and_false_propensity():
    log=small([0,1,2]*3)
    with pytest.raises(ValueError):
        log.check(0,92)
    changed=log.probability.copy()
    changed[[0,4]]=changed[[4,0]]
    with pytest.raises(ValueError):
        replace(log,probability=changed).check(0,95)


@pytest.mark.parametrize("seed",[8801,8811,8822,8832])
def test_observed_only_and_independent_reconstruction(seed):
    for day in (-240,-120,0):
        x,hidden=simulate.generate(seed,day)
        ref=batch(seed,day)
        np.testing.assert_allclose(learn.features(x),ref.z,rtol=0,atol=1e-14)
        assert np.array_equal(x.uid,ref.uid)
        for case in CASES if day==0 else ("future",):
            log,p=simulate.reveal(x,hidden,case)
            for left,right in ((log.arm,ref.arm),(log.y,ref.y(case)),(log.observed,ref.observed),
                               (log.probability,ref.prop)):
                assert np.array_equal(left,right)
            np.testing.assert_allclose(p,ref.potential(case),rtol=0,atol=1e-14)


def test_target_hidden_unavailable_and_changed_after_selection(monkeypatch):
    # Same public cohorts, independent of future hidden features, outcomes and assigned arms.
    real=api.generate
    original=api.run(8801)
    seen=[]
    class Token:
        @property
        def shared_u(self):
            assert seen==["decided"]
            return self.unlocked
    mark=Token()
    reveal=api.reveal
    fitted=api.decide
    def lock(seed,day):
        x,_=real(seed,day)
        return x,mark
    def decide(x,fit):
        assert not seen
        policy=fitted(x,fit)
        seen.append("decided")
        return policy
    def unlock(x,token,case):
        assert token is mark and seen==["decided"]
        _,hidden=real(8801,0)
        altered=replace(hidden,demand=hidden.demand[::-1],draw=hidden.draw[::-1],
                        shared_u=hidden.shared_u[::-1])
        mark.unlocked=altered.shared_u
        return reveal(x,altered,case)
    monkeypatch.setattr(api,"generate",lock)
    monkeypatch.setattr(api,"decide",decide)
    monkeypatch.setattr(api,"reveal",unlock)
    replay=api.run(8801)
    assert original["frozen_sha256"]==replay["frozen_sha256"]
    assert original["actions"]==replay["actions"]
    assert original["environments"]!=replay["environments"]


def test_joint_moments_by_exact_nested_uniform_intervals():
    r=api.run(8801)
    x=batch(8801,0)
    q=predictions(x,r["fit"],"T",8)
    a,b=(np.array(list(map(int,r["actions"][k]))) for k in ("R","T"))
    analytic=covariance(x,a,b,q)
    truth=np.stack([x.potential(c) for c in CASES])
    exact=np.zeros((3,3))
    for i in np.flatnonzero(a!=b):
        ev=np.zeros(3)
        second=np.zeros((3,3))
        for arm,prop in enumerate(x.prop[i]):
            endpoints=np.sort(np.r_[0.,truth[:,i,arm],1.])
            for lo,hi in zip(endpoints,endpoints[1:]):
                w=x.margin[i]*(int(a[i]==arm)-int(b[i]==arm))/prop
                v=w*((truth[:,i,arm]>(lo+hi)/2)-q[i,arm])
                ev+=prop*(hi-lo)*v
                second+=prop*(hi-lo)*np.outer(v,v)
        exact+=second-np.outer(ev,ev)
    np.testing.assert_allclose(exact,analytic,atol=1e-7,rtol=0)


def test_public_evidence_and_coupling():
    data=evidence()
    joint=json.loads((HERE/"coupling.json").read_bytes())
    assert data["disclaimer"]==joint["disclaimer"]==NOTICE
    assert data["phase"]=="development" and data["source_sha256_lf"]==version()
    assert [v["seed"] for v in data["paired"]]==list(range(8801,8833))
    assert data["results"]["future"]["contrast"]["score_k"]["losses"]==25
    for i,c in enumerate(CASES):
        var=sum(row["cases"][c]["variance_k2"] for row in data["paired"])/32**2
        assert var==pytest.approx(joint["cov_k2"][i][i],rel=1e-12)
    assert joint["corr"][0][2]>.9
