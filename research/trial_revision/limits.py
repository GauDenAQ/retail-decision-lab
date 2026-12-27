"""Worst-case Gaussian bounds for block SD drift and nonnegative correlation."""

from functools import lru_cache
from math import fsum, isclose, isfinite, sqrt

import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtr, ndtri

from quality.trial_review.paths import boundaries, crossing
from quality.trial_review.p12 import require

MIN_SD, MAX_SD, CORR = .65, 1.5, .35
METHODS = ("adjacent","guard","union","fixed","bands")
PARTS = 64


def maximum(k):
    return MAX_SD**2*(k+2*sum((k-h)*CORR**h for h in range(1,k)))


def boxes(a,b,parts=PARTS):
    """Bounds on (SD_current/sqrt(b), SD_previous/sqrt(a), correlation)."""
    require(0<a<b<=12 and type(parts) is int and 1<=parts<=256, "variance grid")
    split = np.linspace(a*MIN_SD**2, maximum(a), parts+1)
    # V_b = V_a + V_increment + twice cross-covariance. Maxima of the
    # latter two are simultaneous at the Toeplitz upper envelope.
    upper = split[1:]+maximum(b)-maximum(a)
    return np.sqrt(upper/b), np.sqrt(split[:-1]/a), np.sqrt(split[:-1]/upper)


def rectangle_upper(u, v, rho):
    """One left sum for every variance interval, including the last tail."""
    y = u[:,None]+np.arange(513)/128
    tail = ndtr(-y)
    mass = -np.diff(tail,axis=1,append=0.)
    h = ndtr((v[:,None]-rho[:,None]*y)/np.sqrt(1-rho[:,None]**2))
    return np.sum(mass*h,axis=1)


def worst(a,b,prev,z,parts=PARTS):
    if not a:
        return float(ndtr(-z*sqrt(b/maximum(b))))
    cur,old,rho=boxes(a,b,parts)
    return float(np.max(rectangle_upper(z/cur,prev/old,rho)))


def independent_upper(a,b,prev,z):
    """Rebuild all corners from the full matrix; integrate continuous crossings."""
    idx=np.arange(b)
    matrix=MAX_SD**2*CORR**np.abs(idx[:,None]-idx[None,:])
    if not a:
        return crossing(z*sqrt(b/float(matrix.sum())),None,0.)
    top=float(matrix[:a,:a].sum())
    beyond=float(matrix.sum())-top
    bottom=MIN_SD**2*a
    step=(top-bottom)/PARTS
    def corner(i):
        small=bottom+i*step
        large=small+step+beyond
        return crossing(z*sqrt(b/large),prev*sqrt(a/small),sqrt(small/large))
    return max(corner(i) for i in range(PARTS))


def plan(blocks):
    require(type(blocks) is int and blocks in range(1,13),"invalid horizon")
    return dict(_thresholds(blocks))


@lru_cache(maxsize=12,typed=True)
def _thresholds(blocks):
    """Cache immutable tuples only. Each caller gets its own method mapping."""
    old=boundaries(blocks)
    result={name:[] for name in METHODS}
    a=0
    prev=None
    for b,u,bonf,alpha,_ in old:
        scale=sqrt(maximum(b)/b)
        target=alpha*(1-1e-8)
        z=brentq(lambda x: worst(a,b,prev,x)-target,.1,12.,xtol=2e-13)
        z+=1e-12  # retain the conservative side in floating arithmetic
        require(worst(a,b,prev,z)<=target,"invalid upper envelope")
        require(z<=scale*bonf+1e-7,"weaker than union")
        for key,x in (("adjacent",u),("guard",1.5*u),("union",scale*bonf),("bands",z)):
            result[key].append((b,float(x)))
        a,prev=b,z
    result["fixed"]=[(blocks,float(-ndtri(1/60)*sqrt(maximum(blocks)/blocks)))]
    return tuple((k,tuple(v)) for k,v in result.items())


def certificate(blocks):
    grid=plan(blocks)["bands"]
    count=min(4,blocks)
    require(len(grid)==count,"missing or extra looks")
    rows=[]
    a=0
    prev=None
    for j,(b,z) in enumerate(grid,1):
        require(type(b) is int and b==(j*blocks+count-1)//count and
                type(z) is float and isfinite(z) and z>0,"invalid registered look")
        allowance=(b*b-a*a)/(60*blocks*blocks)
        bound=worst(a,b,prev,z)
        integral=independent_upper(a,b,prev,z)
        require(0<=integral<=bound+3e-14 and 0<bound<allowance,"unverified boundary")
        rows.append(dict(block=b,alpha=allowance,upper=bound,integral=integral))
        a,prev=b,z
    require(a==blocks and isclose(fsum(q["alpha"] for q in rows),1/60,rel_tol=0,abs_tol=1e-17)
            and fsum(q["upper"] for q in rows)<1/60,"family allocation")
    return rows

