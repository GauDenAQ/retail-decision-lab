"""Post-decision paired renewals, economic book and separate principal ledger."""
import math
import numpy as np
from scipy.special import ndtr

from . import BUFFER, HORIZON, METHODS, PREMIUM, SCENES
from .dates import levels, p, require, rows, target
from .objective import match

TOL = 1.e-6


def avg(values):
    return float(np.mean(values))


def tail90(values):
    """Mean of largest 1/10, including exact fractional weight at a boundary atom."""
    a = np.asarray(values,dtype=float)
    require(a.ndim==1 and len(a)>0 and np.isfinite(a).all(), "Tail inputs")
    top = np.sort(a)[::-1]
    k, remainder = divmod(len(a),10)
    return float((10*top[:k].sum()+remainder*top[k])/len(a))


def bridge(supply,need,buffer):
    """Close-of-day principal deficit. Buffer is a stock, not a recurring expense."""
    require(supply.ndim==2 and need.shape==(supply.shape[1],)
            and buffer>=0 and np.isfinite(supply).all(), "Balance sheet shape")
    require(np.max(np.abs(supply[:,-1]))<TOL and abs(need[-1])<TOL, "Open maturity")
    deficit = np.maximum(need-supply,0.)
    excess = np.maximum(0.,deficit-buffer)
    peak = excess.max(axis=1)
    return dict(bridge_k=avg(deficit.max(axis=1)), breach_rate=avg(peak>TOL),
                gap_k=avg(peak),days_short=avg((excess>TOL).sum(axis=1)),
                tail90_k=tail90(peak))


def draws(future,rho):
    v = np.sqrt(rho)*future.common[:,None]+np.sqrt(1-rho)*future.individual
    u = ndtr(np.vstack([v,-v]))
    old = (u<future.base) | (future.base==1)
    new = []
    for fit in p.FIT:
        prob = future.base-(1-future.base)*np.expm1(-PREMIUM*fit*future.slope)
        accepted = (u<prob) | (prob==1)
        require(not np.any(old & ~accepted), "Renewal order")
        new.append(accepted)
    return old,new


def ledger(q,due,masks,limits,state,scene):
    curve,_,starts,lag = SCENES[scene]
    old,new = state
    n = len(old)
    total = int(q.cents.sum())/p.CENT
    need = target(total,starts)
    stock = np.zeros((n,HORIZON))
    reset = np.zeros_like(stock) if scene=="base" else None
    value, idle, interest, organic, cheap, before, aggregate_gap, internal, product, locked = (
        np.zeros((10,n),float)
    )
    contacts = 0
    booked = limits.audit(masks)/(p.CENT*p.DEN)
    for j,mask in enumerate(masks):
        pick = np.flatnonzero((mask >> q.group) & 1)
        if not len(pick):
            continue
        contacts += len(pick)
        A = q.cents[pick]/p.CENT
        B = q.balance[pick]/p.CENT
        I = np.minimum(.21*A,B)
        d = due[pick]
        duration = q.days[pick,j]
        prior = old[:,pick]
        accepted = new[j][:,pick]
        induced = accepted & ~prior
        principal = induced*(A-I)
        full = principal @ duration
        available = levels(principal,d+lag,d+duration)
        stock += available
        _, covered = match(available,need[j])
        capped = np.minimum(full,need[j].sum())
        require(np.all(covered<=capped+1.e-4),"Dated volume exceeds pooled volume")
        if reset is not None and j!=1:
            base = prior*A
            reset += levels(base,d,d+duration)-levels(base,d,d+q.days[pick,1])
        value += covered*curve[j]/p.DEN
        idle += (full-covered)*p.IDLE_BP/p.DEN
        locked += principal.sum(axis=1)*lag*p.IDLE_BP/p.DEN
        before += (capped*curve[j]-(full-capped)*p.IDLE_BP)/p.DEN
        aggregate_gap += (capped-covered)*(curve[j]+p.IDLE_BP)/p.DEN
        interest += accepted @ (A*duration*PREMIUM/p.DEN)
        organic += prior @ (A*duration*PREMIUM/p.DEN)
        cheap += induced @ (I*duration*p.CHEAP_BP/p.DEN)
        internal += induced @ I
        product += induced @ A
    contact = contacts*p.CALL_CENTS / p.CENT
    require(np.all(interest+contact<=booked+TOL) and np.all(organic<=interest+TOL),
            "Interest reserve exceeded")
    require(np.all(locked<=idle+TOL),"Inaccessible principal cannot earn matching value")
    cost = contact+interest+cheap
    score = value-idle-cost
    legacy = before-cost
    require(np.allclose(legacy-score, aggregate_gap,atol=TOL,rtol=0) and
            np.all(score<=legacy+TOL), "Time matching identity")
    liquidity = bridge(stock,need.sum(axis=0),total*BUFFER)
    numbers = dict(score_k=avg(score), bucket_score_k=avg(legacy), timing_k=avg(legacy-score),
                   p10_k=float(np.quantile(score,.1)), loss_rate=avg(score < -TOL),
                   contacts=contacts, reserved_k=booked, gross_k=avg(value),
                   idle_k=avg(idle), locked_within_idle_k=avg(locked), contact_k=contact,
                   bonus_k=avg(interest), organic_in_bonus_k=avg(organic), internal_cost_k=avg(cheap),
                   product_k=avg(product), internal_k=avg(internal), net_bank_k=avg(product-internal),
                   **liquidity)
    alternative = None
    if reset is not None:
        alternative = bridge(stock+reset,need.sum(axis=0),total*BUFFER)
    return numbers,alternative


def evaluate(q,due,future,plans,obj):
    require(set(plans)==set(METHODS),"Missing method")
    output,scenario_inputs,comparators = {},{},{}
    for name,(curve,rho,_,_) in SCENES.items():
        if rho not in scenario_inputs:
            scenario_inputs[rho]=draws(future,rho)
        output[name]={}
        for method in METHODS:
            score,alternative = ledger(q,due,plans[method],obj.limits,scenario_inputs[rho],name)
            output[name][method] = score
            if name=="base":
                comparators[method]=alternative
    # Cross-check on three distinct curve/correlation pairs against the older scorer.
    from pilots.deposits.cash import settle
    decisions = {k:dict(rows=rows(m),objective=obj.values(m)["bucket"]) for k,m in plans.items()}
    original = {}
    for name,(curve,rho,_,_) in SCENES.items():
        if (curve,rho) not in original:
            original[curve,rho] = settle(q,future,decisions,curve,rho)
        for k in METHODS:
            other = original[curve,rho][k]
            for old,new in (("score","bucket_score_k"),("interest_k","bonus_k"),
                            ("internal_k","internal_k"),("product_k","product_k"),
                            ("organic_interest_k","organic_in_bonus_k"),("reserved_k","reserved_k"),
                            ("contact_k","contact_k"),("internal_cost_k","internal_cost_k")):
                require(math.isclose(other[old],output[name][k][new],abs_tol=TOL,rel_tol=0),
                        f"Prior scorer differs in {name} {k} {old}")
    return output,comparators

