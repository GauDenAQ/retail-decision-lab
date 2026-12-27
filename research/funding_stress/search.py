"""Exhaustive bidirectional search, flat fixed-size blocks, no solver success flag."""
from dataclasses import dataclass

import numpy as np

from . import GROUPS
from .dates import COUNT, require


@dataclass(frozen=True)
class Certificate:
    masks: tuple
    objective: float


def _half(start, end, L):
    """Base-4 choices for a disjoint half. Eliminate infeasible partial portfolios."""
    code = np.arange(4**(end-start))
    bit = np.arange(start,end)
    action = (code[:,None] >> (2*(bit-start))) & 3
    by_t = np.stack([(action==j) @ (1<<bit) for j in (1,2,3)],axis=0)
    cap = L.principal100[by_t]
    fee = L.reserve[np.arange(3)[:,None], by_t].sum(axis=0)
    keep = ((cap <= L.upper[1:,None]).all(axis=0) & (fee <= L.upper[0])
            & ((np.bitwise_or.reduce(by_t,axis=0) & ~L.active)==0))
    return by_t[:,keep], np.vstack([fee,cap])[:,keep]


def _record(top, key, x, ids):
    v = float(x.max())
    if key in top and top[key].objective>v:
        return
    tied = np.flatnonzero(x==v)
    code = (ids[0][tied]*COUNT + ids[1][tied])*COUNT + ids[2][tied]
    i = tied[int(code.argmin())]
    masks = tuple(int(m[i]) for m in ids)
    if key not in top or v>top[key].objective or masks<top[key].masks:
        top[key] = Certificate(masks,v)


def solve(obj):
    L = obj.limits
    a,ra = _half(0, GROUPS//2,L)
    b,rb = _half(GROUPS//2, GROUPS,L)
    top, count = {}, 0
    for s in range(0,a.shape[1],64):
        block = ra[:,s:s+64]
        usable = block[0,:,None]+rb[0,None,:] <= L.upper[0]
        for k in (1,2,3):
            usable &= block[k,:,None]+rb[k,None,:] <= L.upper[k]
        i,j = np.nonzero(usable)
        if not len(i):
            continue
        count += len(i)
        x,y,z = ids = a[:,s+i] | b[:,j]
        for key, table in (("bucket",obj.pooled),("dated",obj.dated)):
            result = (table[0,x]+table[1,y]+table[2,z]).min(axis=1)
            _record(top,key,result,ids)
        result = obj.nominal[0,x]+obj.nominal[1,y]+obj.nominal[2,z]
        _record(top,"nominal",result,ids)
    require(count > 0 and set(top)=={"bucket","dated","nominal"}, "No solution")
    for name,best in top.items():
        require(best.objective == obj.values(best.masks)[name] and best.objective>=0,
                "Score mismatch")
    require(top["dated"].objective <= top["bucket"].objective+1.e-7, "Relaxation inequality")
    return count,top


def plans(obj,top):
    masks = dict(keep=(0,0,0),**{k:r.masks for k,r in top.items()})
    L = obj.limits
    b = 0
    for g in range(GROUPS):
        if L.active & (1<<g):
            proposed = b | (1<<g)
            if (L.principal100[proposed]<=L.upper[2] and
                    L.reserve[1,proposed]<=L.upper[0]):
                b = proposed
    masks["uniform"] = (0,b,0)
    return masks

