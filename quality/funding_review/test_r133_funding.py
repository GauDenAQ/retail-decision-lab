"""Regression and boundary checks for the independent funding review."""
from itertools import product
import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from .__main__ import files
from .flows import observations,settle,stock
from .inputs import (D,EMPTY,LABELS,MONTHS,Z,cohort,digest,parse)
from .pricing import books,certificate,fixed_bounds
from .probes import probe,sample
from .replay import compare,replay,validate
from .stats import describe,fieller


@pytest.fixture(scope="module",autouse=True)
def one_thread():
    with threadpool_limits(limits=1):
        yield


def test_pin_panel_and_duplicate_or_invalid_numbers():
    assert len(files()[0])==30
    for text in ('{"a":2,"a":1}','[NaN]','[1e1000]','[-Infinity]'):
        with pytest.raises(ValueError):
            parse(text)


@pytest.mark.parametrize("mutation",["extra","missing","bool","duplicate","mask","digest",
                                     "null","uniform","seed","cap","negative"])
def test_reject_even_resealed(mutation):
    a,m,b = sample()
    plan = a["decisions"]["dated"]
    rows = plan["rows"]
    if mutation=="extra":
        rows[0]["fee"] = -1
    elif mutation=="missing":
        rows[0].pop("months")
    elif mutation=="bool":
        rows[0]["group"] = False
    elif mutation=="duplicate":
        rows.append(rows[-1])
    elif mutation=="mask":
        plan["masks"][0] ^= 1
    elif mutation=="digest":
        m["input_sha256"] = "0"*64
    elif mutation=="null":
        plan["masks"] = None
    elif mutation=="uniform":
        a["decisions"]["uniform"] = a["decisions"]["keep"]
    elif mutation=="seed":
        b["seed"] = 4501.0
    elif mutation=="cap":
        m["plans"]["dated"]["rows"] = [dict(group=k,months=12,bp=30) for k in range(12)]
    else:
        rows[0]["group"] = -1
    a["decision_sha256"] = digest(a["decisions"])
    with pytest.raises(ValueError):
        validate(4501,a,m,b)


def test_principal_day_identity_and_exact_tail():
    p,truth = cohort(4501)
    i = 0
    mass = np.zeros((1,30),np.int64)
    d = p.d[i]
    mass[0,d-1] = p.E4[i]
    for term,delay in product(D,(0,7)):
        days = np.array([d+delay-1,d+delay,d+term-1,d+term])
        assert stock(mass,days,delay,term).tolist()==[[0,p.E4[i],p.E4[i],0]]
    state = next(observations(p,truth))[1]
    a=sample()[0]
    ids = p.columns(a["decisions"]["dated"]["rows"])
    result = settle(p,ids,state,"base")[0]
    peaks = []
    # Single-path evaluation isolates tail order statistics.
    for j in range(256):
        part = (*state[:2],state[2][j:j+1],state[3][j:j+1])
        peaks.append(settle(p,ids,part,"base")[0]["gap_k"])
    peaks.sort(reverse=True)
    assert result["tail90_k"]==pytest.approx((sum(peaks[:25])+.6*peaks[25])/25.6,abs=1e-7)


@pytest.mark.parametrize("field,bad",[("mix",-1e-15),("fraction",1.0000000001),
                                      ("charges",False),("charges",np.inf)])
def test_price_domains(field,bad):
    p,_ = cohort(4501)
    plan = sample()[1]["plans"]["dated"]
    plan["price"][field][0] = bad
    with pytest.raises(ValueError,match="bad price"):
        certificate(books(p)["dated"],p,plan["price"],plan["objective"],p.columns(plan["rows"]))


def test_reprice_no_improvement_and_exact_limits():
    p,_ = cohort(4501)
    a,m,_ = sample()
    book = books(p)
    b = book["bucket"]
    choice = p.columns(m["plans"]["bucket"]["rows"])
    actual = b.objective(choice)
    with pytest.raises(ValueError,match="forecast or bound"):
        certificate(b,p,m["plans"]["bucket"]["price"],actual+1,choice)
    prior = choice.copy()
    prior[prior.index(30)] = 27  # Change group 3 from six to three months, still feasible.
    assert (p.use[prior].sum(axis=0)<=p.caps).all()
    with pytest.raises(ValueError,match="better plan"):
        certificate(b,p,m["plans"]["bucket"]["price"],b.objective(prior),prior)
    # Restrict to three real groups. Forbid other groups through the resource cap.
    p.use[27:EMPTY,0] = p.caps[0]+1
    count,best = fixed_bounds(p,book)
    tiny = [[g*9+j for g,j in enumerate(js) if j>=0] for js in product((-1,1,4,7),repeat=3)]
    valid = [ids for ids in tiny if (p.use[ids].sum(axis=0)<=p.caps).all()]
    assert len(valid)==count
    for k,model in book.items():
        assert best[k]==pytest.approx(max(model.objective(v) for v in valid),abs=1e-7)
    # Exact equality and one numerator unit beyond the reserve and maturity caps.
    row = [dict(group=0,months=3,bp=20)]
    for i in (0,1):
        saved = p.caps.copy()
        p.caps[i] = p.use[1,i]
        assert p.columns(row)==[1]
        p.caps[i] -= 1
        with pytest.raises(ValueError,match="resource cap"):
            p.columns(row)
        p.caps[:] = saved


def test_separate_organic_bonus():
    p,truth = cohort(4501)
    _,_,_,state_old = state = next(observations(p,truth))[1]
    a=sample()[0]
    ids=p.columns(a["decisions"]["dated"]["rows"])
    value = settle(p,ids,state,"base")[0]
    natural = sum(int(p.A[i])*D[MONTHS.index(m)]*bp*int(state_old[:,i].sum())
                  for j in ids for g,m,bp in [LABELS[j]] for i in np.flatnonzero(p.g==g))
    assert value["organic_in_bonus_k"]==pytest.approx(natural/(256*100*Z),abs=1e-7)
    assert 0<value["organic_in_bonus_k"]<value["bonus_k"]
    assert value["net_bank_k"]==pytest.approx(value["product_k"]-value["internal_k"],abs=1e-7)
    assert value["score_k"]==pytest.approx(value["gross_k"]-sum(value[k] for k in
           ("idle_k","bonus_k","contact_k","internal_cost_k")),abs=1e-7)


def test_author_boundary_cases_and_forged_scores():
    assert probe()["reviewer_rejected_all"]
    a,m,b = sample()
    m["base"]["dated"]["score_k"] = b["methods"]["dated"]["score_k"] = 1e8
    with pytest.raises(ValueError,match="menu/dated/score_k"):
        replay(4501,a,m,b)
    for v in (False,np.nan,-np.inf):
        with pytest.raises(ValueError):
            compare(v,0.)


@pytest.mark.parametrize("suffix",["","20"])
def test_intervals_invert_t(suffix):
    rows = files()[-1]["rows"]
    def delta(key):
        return np.array([r["methods"]["dated"+suffix][key]-
                         r["methods"]["bucket"+suffix][key] for r in rows])
    x,y = delta("score_k"),delta("shortage_k_days")/Z
    lo,hi = fieller(x,y)
    assert abs(describe(x-lo*y)["ci95"][0])<1e-6
    assert lo<x.mean()/y.mean()
    if suffix:
        assert hi is None and describe(x-1e6*y)["ci95"][1]>0
    else:
        assert hi>x.mean()/y.mean() and abs(describe(x-hi*y)["ci95"][1])<1e-6


def test_reversal_and_primary_extremes():
    a,m,_,_,bridge = files()
    for seed in (4512,4517,4530):
        i = seed-4501
        d = replay(seed,a[i],m[i],bridge["rows"][i])
        assert d["scenes"]["base"]["keep"]["score_k"]==0
        assert d["scenes"]["reversal"]["keep"]["score_k"]==0
        if seed==4512:
            assert d["menu"]["dated20"]["score_k"]<d["menu"]["bucket20"]["score_k"]
        if seed==4517:
            assert d["scenes"]["late"]["dated"]["score_k"]<d["scenes"]["late"]["bucket"]["score_k"]
