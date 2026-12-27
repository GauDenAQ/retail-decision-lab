"""Ledger and service checks. No imports from planning, simulation or optimizer functions."""

from __future__ import annotations

from math import fsum, isfinite

import numpy as np

from pilots.refill import audit as original
from pilots.refill import spec
from studies.inventory.forecast import fit
from . import METHODS, SCENES, STAGES, ADAPTIVE


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def same(raw, wanted, where):
    check(type(raw) is type(wanted), where+".type")
    if isinstance(wanted,dict):
        check(set(raw)==set(wanted),where+".keys")
        for key,val in wanted.items():
            same(raw[key],val,where+"."+key)
    elif isinstance(wanted,list):
        check(len(raw)==len(wanted),where+".length")
        for x,y in zip(raw,wanted):
            same(x,y,where)
    elif isinstance(wanted,float):
        check(isfinite(raw) and abs(raw-wanted)<1e-10,where)
    else:
        check(raw==wanted,where)


def capacity_upper(initial,capacities,requests,limit):
    """Alternate finite-state evaluation indexed by remaining visits and stock, maximizing served."""
    n,horizon = requests.shape
    width = int(max(capacities))+1
    bins = np.arange(width)
    size = min(horizon,limit)+1
    state = np.zeros((n,size,width),dtype=np.int64)
    col = np.arange(n)
    cap = np.asarray(capacities)
    # More trips than needed are permitted. Only a visit that fills to capacity need be considered.
    for t in reversed(range(horizon)):
        stock = np.maximum(bins - requests[:,t,None],0)
        skip = np.take_along_axis(state,stock[:,None,:],axis=2)+(bins-stock)[:,None,:]
        top = skip[col,:-1,cap][:,:,None].copy()
        skip[:,1:] = np.maximum(skip[:,1:],top)
        state = skip
    local = state[col,:,np.asarray(initial)]
    best = np.zeros(limit+1,dtype=np.int64)
    for p in local:
        after = best+p[0]
        for k in range(1,len(p)):
            np.maximum(after[k:],best[:-k]+p[k],out=after[k:])
        best = after
    return int(best[-1])


def bounds(data,raw,opening,observations):
    volume = np.array(raw)
    total = int(volume.sum())
    first = capacity_upper(data["initial"],data["capacities"],volume,data["visits"])
    quota = data["visits"] - sum(t<4 for _,t,_ in opening)
    stock, paid = (np.array(z) for z in observations)
    later = capacity_upper(stock[:,3]-paid[:,3],data["capacities"],volume[:,4:],quota)
    done = int(paid[:,:4].sum())
    return dict(demand=total, min_lost_free=total-first,min_lost_fixed4=total-done-later,
                locked4_lost=int(volume[:,:4].sum())-done,remaining=quota)


def local_stats(card,actual,paid,adaptive):
    # Derive each shortage-day bit and rate from full physical demand, unseen by planners.
    days = [0]*14
    lost = [0]*14
    need,got,masks,rates = [],[],[],[]
    weak = late = 0
    for demand,served in zip(actual,paid):
        bits = 0
        for t,(d,s) in enumerate(zip(demand,served)):
            if d>s:
                bits |= 1 << t
                days[t] += 1
                lost[t] += d-s
        late += bits.bit_count()>=3
        masks.append(bits)
        total, amount = sum(demand),sum(served)
        need.append(total)
        got.append(amount)
        if total:
            rates.append(amount/total)
            weak += amount*100 < total*90
    n = len(rates)
    worst = sorted(rates)[:(n+9)//10]
    fee = 300 if adaptive else 0
    demand, served = sum(need),sum(got)
    required = (98*demand+99)//100
    safe = served>=required
    direct = fee+25*card["trips"]+card["idle_bundle_days"]
    card.update(revision_k=fee,direct_k=direct,operating_k=direct+12*sum(lost),
                full_k=fee-int(card["score"]),served_bundles=served,
                gap_bundles=max(0,required-served),miss_pp=max(0.,98.-100*served/demand) if demand else 0.,
                met=safe,machines_with_demand=n,below90=weak,low_and_met=safe and 10*weak>n,
                machines_short3=late,worst_decile=fsum(worst)/len(worst) if worst else None,
                worst_machine=min(worst) if worst else None,short_by_day=days,lost_by_day=lost)
    return dict(demand=need,served=got,short_days_mask=masks)


def verify_projection(data,model,mark,old,last,method):
    """Reprice reported and preceding suffixes; never search for any policy."""
    tier = {"premium":30,"shield":72,"reserve":30}
    t = mark["day"]
    if method not in tier or not t:
        check(mark["pricing"] is None,"unexpected pricing")
        return
    price = tier[method]
    rate = max(.75,mark["factor"]) if method=="reserve" else mark["factor"]
    avg = model.mean[:,None,t:]
    q = np.maximum(0,rate*avg+rate**.5*(model.paths[:,:,t:]-avg))
    x = np.floor(q+.5).astype(np.int64)
    n,samples,horizon = x.shape

    def total(plan):
        schedule = np.zeros((horizon,n),dtype=np.int64)
        for i,day,amount in plan:
            schedule[day-t,i] = amount
        balance = last[:,None]
        cost = samples*25*len(plan)
        for j,targets in enumerate(schedule):
            supply = np.maximum(balance,targets[:,None])
            served = np.minimum(x[:,:,j],supply)
            balance = supply-served
            cost += int(balance.sum())+price*int(x[:,:,j].sum()-served.sum())
        reserve = np.asarray(data["terminal"])[:,None]
        return cost+12*int(np.maximum(0,reserve-balance).sum())

    expected = dict(price=price,rate=rate,projected_sum_k=total(mark["proposal"]),
                    previous_sum_k=total(old))
    same(mark["pricing"],expected,method+".price")
    check(expected["projected_sum_k"]<=expected["previous_sum_k"],method+".dominated")


def calendar(data, key, actions, initial, means, predictive, seen, cards):
    issued = initial
    balance = data["visits"]
    prior = 0
    check(type(cards) is list and len(cards)==4,key+".epochs")
    for mark,t,u in zip(cards,STAGES,STAGES[1:]):
        check(type(mark) is dict and set(mark)=={"day","remaining","observed","committed","factor",
                                             "proposal","pricing"}, key+".mark")
        proposal = mark["proposal"]
        original.validate(data,proposal)
        check(len(proposal)<=balance and all(day>=t for _,day,_ in proposal),key+".suffix")
        if not t or key not in ADAPTIVE:
            check(proposal==issued,key+".commitment")
        if t and key=="simple":
            check(all(y>=min(data["capacities"][i],3) for i,_,y in proposal),key+".minimum_buffer")
        same(mark["day"],t,key+".epoch")
        same(mark["remaining"],balance,key+".trips")
        scheduled = [r for r in proposal if r[1]<u]
        check(scheduled==[r for r in actions if t<=r[1]<u],key+".calendar")
        check(mark["committed"]==spec.digest(scheduled),key+".calendar hash")
        view = data["initial"] if not t else [[row[prior:t] for row in field] for field in seen]
        check(mark["observed"]==spec.digest(view),key+".window")
        name = "baseline" if key=="periodic" else key
        check(type(mark["factor"]) is float and
              original.check_factor(mark["factor"],name,means,t,view),key+".factor")
        last = (np.asarray(view[0])[:,-1]-np.asarray(view[1])[:,-1]) if t else None
        verify_projection(data,predictive,mark,issued,last,key)
        issued = [r for r in proposal if r[1]>=u]
        prior = t
        balance -= len(scheduled)


def verify(row):
    from .api import group
    seed, scene = row["seed"],row["scenario"]
    spec.check(seed,scene)
    data,rng = spec.public(seed)
    header = spec.header(data,seed,scene)
    header.update(phase=group(seed),explanation=(
        "Điểm gốc P13 bằng âm tổng chi phí trước phí sửa lịch, gồm phạt tồn cuối kỳ. "
        "Chi phí chính operating_k tính phí sửa, tách phạt tồn cuối. "
        "Mức phục vụ tính trên cầu đủ 14 ngày."))
    check(data["visits"]==604 and (data["trip_cost"],data["holding"],data["penalty"])==(25,1,12),
          "fixed charges")
    check(type(row) is dict and set(row)==set(header)|{"methods","decisions","updates","machine","bounds"},
          "record fields")
    for k,v in header.items():
        same(row[k],v,k)
    for label in ("methods","decisions","updates","machine"):
        check(type(row[label]) is dict and set(row[label])==set(METHODS),label+".keys")
    raw = original.draws(data,rng,scene)
    means = original.means(data["history"])
    predictive = fit(data["history"])
    check(np.max(abs(predictive.mean-means))<1e-9,"historical mean")
    for key in METHODS:
        selected = row["decisions"][key]
        source = "reference" if key in ADAPTIVE else key
        original_plan = row["decisions"][source]
        card,observed,_ = original.ledger(data,selected,raw)
        card["initial_hash"] = spec.digest(["P13/opening/v1",header["input_hash"],key,source,original_plan])
        local = local_stats(card,raw,observed[1],key in ADAPTIVE)
        same(row["methods"][key],card,key)
        same(row["machine"][key],local,key+".machine")
        calendar(data,key,selected,original_plan,means,predictive,observed,row["updates"][key])
        if key=="reference":
            expected = bounds(data,raw,original_plan,observed)
            same(row["bounds"],expected,"bounds")
        limit = "min_lost_fixed4" if key in ADAPTIVE or key=="reference" else "min_lost_free"
        check(card["shortage_bundles"]>=row["bounds"][limit],key+".clairvoyant limit")


def audit(record):
    try:
        verify(record)
        return []
    except (ValueError,TypeError,IndexError,KeyError,ArithmeticError,AttributeError,RecursionError) as e:
        return [f"{type(e).__name__} {e}"]


def joint(batch):
    try:
        check(set(batch)==set(SCENES),"scene list")
        for scene,row in batch.items():
            check(row["scenario"]==scene,"scene key")
            verify(row)
        check(len({v["input_hash"] for v in batch.values()})==1,"future-dependent history")
        for m in METHODS:
            check(len({row["methods"][m]["initial_hash"] for row in batch.values()})==1,
                  "future-dependent opening")
            check(batch["shift"]["updates"][m][:3]==batch["reversal"]["updates"][m][:3],
                  "anticipation of reversal")
        return []
    except (ValueError,TypeError,IndexError,KeyError,ArithmeticError,AttributeError,RecursionError) as e:
        return [f"{type(e).__name__} {e}"]
