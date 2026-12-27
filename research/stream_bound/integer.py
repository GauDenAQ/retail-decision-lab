"""Outward bounds for the binary64 values actually emitted by P01."""
from dataclasses import dataclass
import math
import numpy as np
from . import UNIT, SCALE, require


def ceiling(value, unit):
    a,b = float(value).as_integer_ratio()
    return -((-a*unit)//b)


def prices(raw):
    require(len(raw)==4 and all(math.isfinite(x) and x>=0 for x in raw),"price")
    return [ceiling(x,k) for x,k in zip(raw,(UNIT,UNIT,UNIT,SCALE))]


def valid(price):
    return type(price) is list and len(price)==4 and all(
        type(x) is int and 0<=x<=bound for x,bound in zip(price,(10**15,)*3+(10**10,)))


def ticks(values):
    # Convert once without any intermediate rounding of the product.
    def pairs():
        for v in values:
            a,b = float(v).as_integer_ratio()
            lo,r = divmod(a*UNIT,b)
            yield lo
            yield lo+int(bool(r))
    a = np.fromiter(pairs(),dtype=np.int64,count=2*len(values)).reshape(-1,2)
    return a[:,0],a[:,1]


@dataclass
class Block:
    n: int
    ids: np.ndarray
    ch: np.ndarray
    cash: np.ndarray
    low: np.ndarray
    high: np.ndarray

    @classmethod
    def load(cls,d):
        n = d["n"]
        require(type(n) is int and 1<=n<=10000,"batch size")
        value,cost = (np.asarray(d[k],dtype=float) for k in ("value","cost"))
        require(value.ndim==1 and cost.shape==value.shape and np.isfinite(value).all()
                and np.isfinite(cost).all() and (abs(value)<=10000).all()
                and (cost>=0).all() and (cost<=1000).all(),"money outside safe range")
        cash = np.rint(cost*1000).astype(np.int64)
        require(np.all(cash%50==0) and np.array_equal(cash/1000,cost),"non-grid cash")
        ids,ch = (np.asarray(d[k]) for k in ("id","channel"))
        for a,limit in ((ids,n),(ch,3)):
            require(a.shape==value.shape and (not len(a) or a.dtype.kind in "iu")
                    and ((0<=a)&(a<limit)).all(),"edge references")
        require(np.asarray(d["eligible"]).shape==value.shape and np.all(d["eligible"]),
                "expected prefiltered stream")
        return cls(n,ids.astype(np.int64),ch.astype(np.int64),cash,*ticks(value))

    def terms(self,p):
        require(valid(p),"integer prices")
        # |value| <= 10^13 ticks, p[channel] <= 10^15, cash*p[3] <= 10^16.
        # Per-customer max includes zero, block sum <= 10^17.
        best = np.zeros(self.n,dtype=np.int64)
        adjusted = self.high-np.asarray(p)[self.ch]-p[3]*self.cash
        np.maximum.at(best,self.ids,adjusted)
        return int(best.sum())

    def use(self,picks):
        ix = np.asarray(picks,dtype=int)
        require(ix.ndim==1 and ((ix>=0)&(ix<len(self.ids))).all(),"offer")
        require(len(np.unique(self.ids[ix]))==len(ix),"duplicate customer")
        return np.bincount(self.ch[ix],minlength=3).tolist()+[int(self.cash[ix].sum())]

    def score(self,picks):
        return int(self.low[np.asarray(picks,dtype=int)].sum())
