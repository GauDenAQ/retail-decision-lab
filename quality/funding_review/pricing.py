"""Forecast rebuilt by date cohorts; optimality checked without an LP optimizer."""
from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr,ndtri

from .inputs import (CURVES, D, EMPTY, FIT, L, LABELS, MONTHS, Q, START,
                     WEIGHTS, Z, check, fields)
from .flows import stock


@dataclass
class Book:
    # Last action is the zero option for any group.
    x: np.ndarray
    value: np.ndarray
    cost: np.ndarray

    def objective(self,ids):
        return (self.value @ np.minimum(1,self.x[ids].sum(axis=0))).min()-self.cost[ids].sum()


def books(p):
    s = np.sqrt(10)
    roots = np.sqrt([5+s,5-s])
    z = np.r_[-roots,0,roots[::-1]]
    w = np.array([7-2*s,7+2*s,32,7+2*s,7-2*s])/60
    def prob(x):
        return np.vstack([ndtr((ndtri(x)-.4*z[:,None])/np.sqrt(.84)),x])
    prior = prob(p.p)
    rates = .8*np.average(CURVES,axis=0,weights=WEIGHTS)+.2*np.array(CURVES)+25
    size = EMPTY+1
    pooled = np.zeros((size,5,3))
    reward = np.zeros((4,5,3))
    cost,plain = np.zeros((2,size))
    daily,weights,nominal,fair = [],[],[],[]
    for t,period in enumerate(D):
        q = p.P*Q[t]
        start,end = START[t],START[t]+L[t]
        edges = np.unique(np.clip(np.r_[p.d,p.d+period,start,end],start,end))
        width = np.diff(edges)
        volume = np.zeros((size,6,len(width)))
        for j,(g,m,b) in enumerate(LABELS):
            if m!=MONTHS[t]:
                continue
            i = p.g==g
            post = prob(1-(1-p.p[i])*np.exp(-b*FIT[t]*p.e[i]))
            delta = post-prior[:,i]
            mass = np.stack([np.bincount(p.d[i]-1,row,minlength=30)
                             for row in delta*(p.E4[i]/10000)])
            net = mass.sum(axis=1)
            volume[j] = stock(mass,edges[:-1],0,period)/q
            pooled[j,:,t] = net[:5]*period/(q*L[t])
            fixed = (net*25 + 60*(delta @ (p.I4[i]/10000)) +
                     b*(post @ (p.A[i]/100)))*period/Z + .4*i.sum()
            cost[j],plain[j] = w @ fixed[:5],fixed[-1]
        reward[:,:,t] = np.outer(rates[:,t],w*q*L[t]/Z)
        daily.append(volume[:,:5].reshape(size,-1))
        weights.append(np.outer(rates[:,t],np.outer(w,width*q/Z).ravel()))
        nominal.append(volume[:,-1])
        fair.append((CURVES[0][t]+25)*q*width/Z)
    return {"bucket":Book(pooled.reshape(size,-1),reward.reshape(4,-1),cost),
            "dated":Book(np.hstack(daily),np.hstack(weights),cost),
            "nominal":Book(np.hstack(nominal),np.concatenate(fair)[None,:],plain)}


def fixed_bounds(p,models):
    """Breadth-first expansion by group. Masks are disjoint by construction."""
    subset = ((np.arange(4096)[:,None] >> np.arange(12)) & 1).astype(float)
    tables = []
    for t in range(3):
        ids = np.arange(1+3*t,EMPTY,9)
        values = []
        for k in ("nominal","bucket","dated"):
            model = models[k]
            # Curves 0 and 3 both dominate curve 1 componentwise.
            ix = [0] if k=="nominal" else [1,2]
            live = model.x[ids].any(axis=0)
            utilized = np.minimum(1,subset @ model.x[ids][:,live])
            values.append(model.value[ix][:,live] @ utilized.T - subset @ model.cost[ids])
        tables.append(np.vstack(values))
    best = np.full(3,-np.inf)
    count = 0
    order = np.argsort(-p.use[1:EMPTY:9,0])
    def expand(k,masks,left):
        nonlocal count
        g = int(order[k])
        for t,j in enumerate([9*g+1,9*g+4,9*g+7,EMPTY]):
            fee = p.use[j]
            ok = left[0]>=fee[0]
            if t<3:
                ok &= left[t+1]>=fee[t+1]
            if not ok.any():
                continue
            new = masks[:,ok]
            if t<3:
                new[t] += 1<<g
            if k==11:
                count += new.shape[1]
                a,b,c,d,e = sum(v[:,ix] for ix,v in zip(new,tables))
                best[:] = np.maximum(best,[a.max(),np.minimum(b,c).max(),np.minimum(d,e).max()])
            else:
                yield new,left[:,ok]-fee[:,None]
    masks = np.zeros((3,1),np.uint16)
    left = p.caps[:,None]
    for k in range(11):
        children = list(expand(k,masks,left))
        masks,left = [np.hstack(x) for x in zip(*children)]
    for start in range(0,masks.shape[1],32000):
        region = slice(start,start+32000)
        list(expand(11,masks[:,region],left[:,region]))
    return count,dict(zip(("nominal","bucket","dated"),best))


def certificate(model,p,price,target,ids):
    fields(price,("mix","charges","fraction"))
    def vector(k,n,cap):
        a = price[k]
        check(type(a) is list and len(a)==n and
              all(type(v) in (float,int) and 0<=v<=cap for v in a),"bad price "+k)
        return np.array(a,float)
    mix = vector("mix",4,1)
    check(abs(mix.sum()-1)<1e-10,"invalid mixture")
    c = np.average(model.value,axis=0,weights=mix)
    theta = c*vector("fraction",len(c),1)
    lam = vector("charges",4,1e7)
    gain = model.x @ theta - model.cost - (p.use / p.caps) @ lam
    options = np.column_stack([np.arange(EMPTY).reshape(12,9),np.full(12,EMPTY)])
    maxima = gain[options].max(axis=1)
    ceiling = maxima.sum() + lam.sum() + (c-theta).sum()
    room = ceiling-target+1e-5
    check(room>=0 and abs(model.objective(ids)-target)<1e-6,"forecast or bound")
    # No future consumption or LP slack estimates. Test all complete survivors.
    selected = np.full(12,EMPTY)
    for j in ids:
        selected[j//9] = j
    groups = np.argsort(((maxima[:,None]-gain[options])<=room).sum(axis=1))
    leaves,work,seen = 0,0,False
    best = -np.inf
    def branch(depth,chosen,money,radius):
        nonlocal leaves,work,seen,best
        g = groups[depth]
        losses = maxima[g]-gain[options[g]]
        work += len(radius)*int((losses<=room).sum())
        check(work<=60_000_000,"unverified: work cap")
        a,b = np.where(radius[:,None]>=losses)
        ids = options[g,b]
        ok = (money[a]>=p.use[ids]).all(axis=1)
        pos = np.flatnonzero(ok)
        for k in range(0,len(pos),4096):
            idx = pos[k:k+4096]
            rows = chosen[a[idx]]
            rows[:,g] = ids[idx]
            if depth<11:
                branch(depth+1,rows,money[a[idx]]-p.use[ids[idx]],radius[a[idx]]-losses[b[idx]])
            else:
                leaves += len(idx)
                seen |= bool(np.any((rows==selected).all(axis=1)))
                marks = np.zeros((len(idx),EMPTY+1))
                marks[np.arange(len(idx))[:,None],rows] = 1
                score = (np.minimum(1,marks @ model.x) @ model.value.T).min(axis=1)
                best = max(best,(score-marks @ model.cost).max())
    branch(0,np.zeros((1,12),np.int16),p.caps[None,:],np.array([room]))
    check(seen and abs(best-target)<1e-5,"missing incumbent or better plan")
    return leaves,ceiling,best
