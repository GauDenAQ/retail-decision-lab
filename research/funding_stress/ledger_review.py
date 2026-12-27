"""Reference date by person indicators, never use the event accumulator or settle()."""
import math

import numpy as np
from scipy.special import ndtr

from . import METHODS, SCENES
from .dates import require


def check_metrics(actual, expected):
    require(set(actual)==set(expected), "Missing or unexpected metric")
    for k,v in expected.items():
        if k=="contacts":
            require(type(actual[k]) is int and actual[k]==v, "Invalid contact count")
        else:
            require(type(actual[k]) is float and math.isfinite(actual[k])
                    and abs(actual[k]-v)<1.e-6, f"Reconstructed ledger differs for {k}")


def _risk(draws, needs, cushion):
    # Each row is a path. A shortage is measured at the close, once per date.
    debt = np.maximum(0.,needs-draws)
    peak = debt.max(axis=1)
    uncovered = np.maximum(peak-cushion,0.)
    # Epigraph form of discrete CVaR. All observed thresholds suffice for the minimum.
    tail = np.min(uncovered + 10*np.mean(
        np.maximum(0.,uncovered[:,None]-uncovered[None,:]),axis=0))
    return dict(bridge_k=peak.mean(),gap_k=uncovered.mean(),
                breach_rate=(uncovered>1.e-6).mean(),tail90_k=tail,
                days_short=(debt-cushion>1.e-6).sum(axis=1).mean())


def verify_one(q,due,f,masks,scene,actual,reset):
    price,corr,starts,lag = SCENES[scene]
    times = np.arange(398)
    e = np.sqrt(1-corr)*f.individual + np.sqrt(corr)*f.common[:,None]
    u = np.r_[ndtr(e), ndtr(-e)]
    old = (u < f.base) | (f.base==1.)
    n = len(u)
    total = int(q.cents.sum()) / 100
    funding,adjust = np.zeros((2,n,len(times)))
    request = np.zeros(len(times))
    flows = np.zeros((n,10))
    contacts = 0
    reserve = 0
    seen = set()
    for j in range(3):
        s = starts[j]
        horizon = (91,182,365)[j]
        daily = ((times>=s) & (times<s+horizon))*((.018,.03,.022)[j]*total)
        request += daily
        members = [g for g in range(12) if masks[j] & (1<<g)]
        require(not seen.intersection(members),"Duplicate group")
        seen.update(members)
        i = np.flatnonzero(np.isin(q.group,members))
        contacts += len(i)
        if not len(i):
            continue
        d,days = due[i],q.days[i,j]
        cents = q.cents[i]
        require(int(cents.sum())*100 <= int(q.cents.sum())*(42,60,40)[j], "Term ceiling")
        A = cents / 100
        reserve += int(cents @ days)*20 + len(i)*40*3650000
        event = 1-(1-f.base[i])*np.exp(-20*(1.12,1.,.82)[j]*f.slope[i])
        accepted = ((u[:,i]<event)|(event==1.)).astype(float)
        extra = accepted-old[:,i]
        require(np.all(extra>=0), "Inconsistent coupling")
        moved = np.minimum(.21*A,q.balance[i]/100)
        money = extra*(A-moved)
        live = (d[:,None]+lag<=times)&(times<(d+days)[:,None])
        daily_stock = money @ live.astype(float)
        funding += daily_stock
        if scene=="base":
            alternative = (d[:,None]<=times)&(times<(d+q.days[i,1])[:,None])
            adjust += (old[:,i]*A) @ (live.astype(float)-alternative.astype(float))
        full = money @ days
        useful = np.minimum(daily_stock,daily).sum(axis=1)
        pooled = np.minimum(full,daily.sum())
        flows[:,0] += price[j]*useful
        flows[:,1] += 25*(full-useful)
        flows[:,2] += 25*lag*money.sum(axis=1)
        flows[:,3] += (accepted*(20*A*days)).sum(axis=1)
        flows[:,4] += (old[:,i]*(20*A*days)).sum(axis=1)
        flows[:,5] += (extra*(60*moved*days)).sum(axis=1)
        flows[:,6] += price[j]*pooled - 25*(full-pooled)
        flows[:,7] += extra @ A
        flows[:,8] += extra @ moved
        flows[:,9] += money.sum(axis=1)
    require(reserve<=int(q.cents.sum())*5*365, "Reserve")
    gross, idle, locked, bonus, organic, internal, old_value = (flows[:,:7]/3650000).T
    cost = bonus+internal+.4*contacts
    score = gross-idle-cost
    old_score = old_value-cost
    expected = dict(score_k=score.mean(),bucket_score_k=old_score.mean(),
                    timing_k=(old_score-score).mean(),p10_k=np.percentile(score,10),
                    loss_rate=(score< -1.e-6).mean(),contacts=contacts,
                    reserved_k=reserve/365000000,gross_k=gross.mean(),idle_k=idle.mean(),
                    locked_within_idle_k=locked.mean(),contact_k=.4*contacts,
                    bonus_k=bonus.mean(),organic_in_bonus_k=organic.mean(),
                    internal_cost_k=internal.mean(),product_k=flows[:,7].mean(),
                    internal_k=flows[:,8].mean(),net_bank_k=flows[:,9].mean(),
                    **_risk(funding,request,total*.02))
    check_metrics(actual,expected)
    if scene=="base":
        check_metrics(reset,_risk(funding+adjust,request,total*.02))


def verify_seed(q,due,future,plans,scenes,reset):
    require(set(plans)==set(reset)==set(METHODS) and set(scenes)==set(SCENES),"Scope")
    for scene in SCENES:
        require(set(scenes[scene])==set(METHODS),"Methods")
        for name in METHODS:
            verify_one(q,due,future,plans[name],scene,scenes[scene][name],reset[name])

