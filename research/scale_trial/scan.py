"""All-edge audit using segmented maxima, exact tick fallback at integer products."""
import math
import numpy as np
from research.stream_bound import PRICES,SCHEDULES
from research.stream_bound.integer import valid
from . import require


def rounded(v):
    require(v.dtype==np.float64 and v.ndim==1 and np.isfinite(v).all()
            and (np.abs(v)<=10000).all(),"audit values")
    # In [-1e13,1e13] every integer is exactly representable. If the nearest binary64
    # product is not an integer, the exact product lies between the same two integers.
    scaled = v*1_000_000_000
    low = np.floor(scaled).astype(np.int64)
    high = np.ceil(scaled).astype(np.int64)
    for j in np.flatnonzero(low==high):
        a,b = float(v[j]).as_integer_ratio()
        c = a*1_000_000_000
        low[j],high[j] = c//b,-(-c//b)
    return low,high


def inspect_edges(d,points,old,picks):
    n = d["n"]
    ids,ch,v,cost = (np.asarray(d[k]) for k in ("id","channel","value","cost"))
    require(1<=n<=10000 and ids.shape==ch.shape==cost.shape==v.shape
            and ids.dtype.kind in "iu" and ch.dtype.kind in "iu"
            and ((ids>=0)&(ids<n)).all() and ((ch>=0)&(ch<3)).all()
            and np.all(d["eligible"]) and ((cost>=0)&(cost<=1000)).all(),"audit input")
    cash = np.rint(cost*1000).astype(np.int64)
    require(((cash%50)==0).all() and np.array_equal(cash/1000,cost),"audit grid")
    low,high = rounded(v)
    selected = {}
    for k in SCHEDULES:
        rows = picks[k]
        require(type(rows) is list and len(rows)<=n
                and all(type(j) is int and 0<=j<len(ids) for j in rows)
                and rows==sorted(set(rows)),"offer list")
        for j in rows:
            i,c,p = int(ids[j]),int(ch[j]),int(d["product"][j])
            family = p%6
            spend = float(d["spend"][i])-(4000. if family==2 else 0.)
            tier = int(spend/(spend+6200)*len(range(family,50,6)))
            require(d["consent"][i] and int(d["recent"][i])<2 and 0<=p<50
                    and p//6==tier and int(d["day"][j]) in d["days"],"eligibility")
            selected[j] = (i,c,int(cash[j]),int(low[j]),float(v[j]))
    require(set(points)==set(PRICES) and all(valid(q) for q in points.values()),"audit prices")
    if not len(ids):
        return dict.fromkeys(PRICES,0),0.,selected
    # No reliance on offer order. At most n nonnegative maxima of at most 10^13.
    order = np.argsort(ids,kind="stable")
    idx = np.r_[0,np.flatnonzero(ids[order][1:]!=ids[order][:-1])+1]
    def best(net):
        return np.maximum(np.maximum.reduceat(net[order],idx),0)
    values = {k:int(best(high-np.asarray(p)[ch]-p[3]*cash).sum()) for k,p in points.items()}
    reference = math.fsum(best(v-np.asarray(old)[ch]-old[3]*cost))
    return values,reference,selected
