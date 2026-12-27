"""Independent enumeration by term partitions, and direct checks of selected objectives."""
from math import isclose
from functools import lru_cache

import numpy as np
from scipy.special import ndtr, ndtri

from . import GROUPS, PREMIUM, STARTS
from .dates import COUNT, p, require, rows


@lru_cache(maxsize=COUNT)
def subsets(mask):
    a = [0]
    m = mask
    while m:
        a.append(m)
        m = (m-1)&mask
    x = np.asarray(a,dtype=np.int64)
    x.flags.writeable = False
    return x


def individual_limits(q):
    """Rebuild integer constraints without the mask matrix or search half tables."""
    cost, principal = np.zeros((3,COUNT),np.int64),np.zeros(COUNT,np.int64)
    active, total = 0, 0
    for g,amount,days in zip(q.group,q.cents,q.days):
        bit = 1 << int(g)
        active |= bit
        total += int(amount)
        principal[bit] += int(amount)
        cost[:,bit] += 20*int(amount)*days + 40*3650000
    for m in range(1,COUNT):
        bit = m & -m
        if bit != m:
            cost[:,m] = cost[:,bit]+cost[:,m ^ bit]
            principal[m] = principal[bit]+principal[m ^ bit]
    allowed = 100*principal <= np.array([42,60,40])[:,None]*total
    return active,cost,allowed,total*5*365


def certify(q,obj,count,top):
    """Each disjoint triple (a,b,c) occurs only in the block a|b. Ignore solver status."""
    active,cost,allowed,cap = individual_limits(q)
    best = {k:(-np.inf,None) for k in ("dated","bucket","nominal")}
    total = 0
    for union in range(COUNT):
        if union & ~active:
            continue
        a = subsets(union)
        b = union ^ a
        c = subsets(active ^ union)
        ab = allowed[0,a] & allowed[1,b] & (cost[0,a]+cost[1,b] <= cap)
        a,b,c = a[ab],b[ab],c[allowed[2,c]]
        if not len(a):
            continue
        i,j = np.where((cap-cost[0,a]-cost[1,b])[:,None] >= cost[2,c][None,:])
        if not len(i):
            continue
        total += len(i)
        x,y,z = a[i],b[i],c[j]
        for k,v in (("dated",obj.dated),("bucket",obj.pooled),("nominal",obj.nominal)):
            values = v[0,x]+v[1,y]+v[2,z]
            if k!="nominal":
                values = np.minimum.reduce(values,axis=1)
            mx = float(np.max(values))
            if mx >= best[k][0]:
                ms = np.flatnonzero(values==mx)
                choice = min((int(x[u]),int(y[u]),int(z[u])) for u in ms)
                if mx > best[k][0] or choice < best[k][1]:
                    best[k] = (mx,choice)
    require(count==total and set(top)==set(best),"Wrong feasible count or objective list")
    for name,(upper,masks) in best.items():
        require(top[name].masks==masks and top[name].objective==upper,
                f"Alternate exhaustive bound differs for {name}")
    return {k:v[0] for k,v in best.items()}


def direct(q, due, masks):
    """List people actually offered. Compute all dates via a dense indicator, no event scan."""
    from pilots.deposits import planner
    legacy = planner.build(q)
    labels = [(r["group"],r["months"],r["bp"]) for r in rows(masks)]
    columns = [legacy.labels.index(label) for label in labels]
    require(legacy.feasible(columns), "Original adaptive constraints")
    old = legacy.score(columns)
    # Physicists' Hermite convention, independently normalized for a standard normal.
    z,weight = np.polynomial.hermite.hermgauss(5)
    weight = np.append(weight / np.sqrt(np.pi),0.)
    pred = np.zeros((6,4))
    price = np.array([[165,190,215],[120,145,170],[205,170,125],[205,230,255]],float)
    total = int(q.cents.sum()) / 100
    for term,m in enumerate(masks):
        pick = np.flatnonzero((m >> q.group)&1)
        if not len(pick):
            continue
        def conditional(x):
            node = (ndtri(x)[None,:] - np.sqrt(.32)*z[:,None])/np.sqrt(.84)
            return np.vstack([ndtr(node),x])

        anchor = q.p0[pick]
        accepted = conditional(1-(1-anchor)*np.exp(-20*q.elasticity[pick]*p.FIT[term]))
        extra = accepted - conditional(anchor)
        amount = q.cents[pick]/100
        moved = np.minimum(.21*amount, q.balance[pick]/100)
        days = q.days[pick,term]
        dates = STARTS[term]+np.arange((91,182,365)[term])
        live = (due[pick,None] <= dates) & (dates < (due[pick]+days)[:,None])
        deployed = (extra*(amount-moved)) @ live
        useful = np.minimum(deployed,(.018,.030,.022)[term]*total).sum(axis=1)
        idle = extra @ ((amount-moved)*days) - useful
        expenses = 25*idle + 60*(extra @ (moved*days)) + 20*(accepted @ (amount*days))
        pred += (useful[:,None]*price[:,term]-expenses[:,None])/3650000 - len(pick)*.40
    per_curve = weight @ pred
    robust = .8*(per_curve @ [.4,.2,.2,.2]) + .2*per_curve.min()
    return dict(bucket=float(old), dated=float(robust), nominal=float(pred[-1,0]))


def inspect(q,due,obj,plans,top):
    active,cost,allowed,cap = individual_limits(q)
    expected = 0
    for g in range(GROUPS):
        trial = expected | (1<<g)
        if (active & trial)==trial and allowed[1,trial] and cost[1,trial] <= cap:
            expected = trial
    require(plans["uniform"]==(0,expected,0) and plans["keep"]==(0,0,0), "Comparators")
    require(set(plans)=={"uniform","keep","bucket","dated","nominal"} and
            all(plans[k]==v.masks for k,v in top.items()),"Wrong selected portfolio")
    max_error = 0.
    for masks in plans.values():
        booked = obj.limits.audit(masks)
        require(sum(int(cost[j,m]) for j,m in enumerate(masks)) == booked <= cap,
                "Commitment mismatch")
        expected_values = direct(q,due,masks)
        compiled = obj.values(masks)
        for k,v in expected_values.items():
            max_error = max(max_error,abs(compiled[k]-v))
            require(isclose(v,compiled[k],abs_tol=1e-6,rel_tol=0),f"Direct score mismatch {k}")
    return max_error

