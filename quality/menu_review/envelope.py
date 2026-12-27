"""Identification checks in retained units, using a sparse dual and IPM."""
import warnings

import numpy as np
from scipy.optimize import linprog, OptimizeWarning
from scipy.sparse import eye, hstack

from . import NAMES, STATES, require
from .book import counts, FIXED, N
from .frontier import terms


def cashflows(markets, policies):
    group = markets[0].group
    base = [(group==g).astype(float)-(group==g).mean() for g in (0,1)]
    general, strict = base.copy(),base.copy()
    gross = {name:np.zeros(N) for name in NAMES}
    cost = dict.fromkeys(NAMES,0.)
    ids = np.unique(np.concatenate([r.action.ravel() for rules in policies.values() for r in rules]))
    for m in markets:
        general.append(m.mass*(m.p_i-m.p))
        for g in range(3):
            pop = m.mass*(group==g)
            strict.append(pop*(m.p_i - pop@m.p_i/pop.sum()))
        margin = m.contributions(ids)
        for name, rules in policies.items():
            for part in rules:
                f, c = terms(part.j+part.m)
                joint = np.outer(counts(part.j,.75),counts(part.m,m.p))
                prob = np.bincount(part.action.ravel(),joint.ravel(),minlength=len(FIXED))[ids]
                h = part.weight/len(markets)
                gross[name] += (prob@margin)*(h*f)
                cost[name] += h*(c+f*(prob@FIXED[ids]))
    return np.array(general), np.array(strict), gross, cost


def minimum(c, D, e):
    """min c.x with Dx=e and 0<=x<=1 via max e.z-sum(t), D'z-t<=c, t>=0."""
    rows, n = D.shape
    scale = np.max(abs(D),axis=1)
    require(np.min(scale)>0, "empty constraint")
    B = hstack([(D/scale[:,None]).T,-eye(n)],format="csc")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message=r"Unrecognized options detected: .*threads.*",
                                category=OptimizeWarning)
        out = linprog(np.r_[-e/scale,np.ones(n)], A_ub=B, b_ub=c,
                      bounds=[(None,None)]*rows+[(0,None)]*n,method="highs-ipm",
                      options={"threads":1,"presolve":False,"primal_feasibility_tolerance":1e-9,
                               "dual_feasibility_tolerance":1e-9,"ipm_optimality_tolerance":1e-11})
    require(out.success and out.nit>0, out.message)
    z = out.x[:rows]/scale
    x = -out.ineqlin.marginals
    require(x.min()>=-1e-8 and x.max()<=1+1e-8, "dual price out of box")
    x = x.clip(0,1)
    residual = c-D.T@z
    lower = e@z+np.minimum(0,residual).sum()
    gap = max(abs(c@x-lower),abs(lower+out.fun))
    require(gap<1e-6 and max(abs(D@x-e))<1e-6, "IPM gap or constraints")
    return x, float(gap)


def optimize(A, v, target=None, q=.75):
    ones = np.ones_like(v)
    if target is None:
        return minimum(v,np.vstack([A,ones]),np.r_[np.zeros(len(A)),q*len(v)])
    # At maximal retained mass the profit constraint binds by interpolation with x=1.
    require(0<target<v.sum(),"no interior threshold")
    return minimum(-ones,np.vstack([A,v]),np.r_[np.zeros(len(A)),target])


def decode(cert, n, dim):
    require(set(cert)=={"whole","fractional","dual","penalty"}
            and type(cert["dual"]) is list and len(cert["dual"])==dim
            and all(type(t) is float and np.isfinite(t) for t in cert["dual"]+[cert["penalty"]]),
            "bad dual fields")
    y = np.zeros(n)
    def put(i,t):
        require(type(i) is int and 0<=i<n and y[i]==0,"bad index")
        y[i]=t
    for i in cert["whole"]:
        put(i,1.)
    for i,t in cert["fractional"]:
        require(type(t) is float and 0<t<1,"bad fraction")
        put(i,t)
    return 1-y


def witness(cert, A, v, fixed, boundary):
    """Verify the author's dual by complementary slackness at the submitted point."""
    n = len(v)
    x = decode(cert,n,len(A)+int(not boundary))
    require(max(abs(A@x))<1e-6 and x.mean()>0,"unbalanced witness")
    mu = cert["penalty"]
    z = np.array(cert["dual"])
    if boundary:
        require(mu<=0 and abs(v@x-fixed)<1e-5,"break-even")
        r = 1/n+mu*v-z@A
        extra = abs(mu*(v@x-fixed))
    else:
        require(mu==0 and abs(x.sum()-.75*n)<1e-6,"fixed coverage")
        r = -v-z[:-1]@A-z[-1]
        extra = abs(z[-1]*(x.sum()-.75*n))
    gap = extra+np.sum(abs(r)*np.where(r<0,x,1-x))+abs(z[:len(A)]@(A@x))
    require(gap<(1e-8 if boundary else 1e-5),"witness complementary slackness")
    return x,float(gap)


def signal_error(markets, x, strict):
    err = 0.
    for m in markets:
        for g in ([None,0,1,2] if strict else [None]):
            w = m.mass if g is None else m.mass*(m.group==g)
            err = max(err,abs(w@x/w.sum()-x.mean()),
                      abs((w*x)@m.p_i/(w@x)-w@m.p_i/w.sum()))
    require(err<1e-9,"probability changed")
    return float(err)


def inspect(seed, markets, policies, record, rows):
    require(set(record)=={"seed","limit","stress","scores","uniform_limit","selective_limit"}
            and type(record["seed"]) is int and record["seed"]==seed
            and record["scores"].keys()==set(NAMES),"witness fields")
    A,B,V,C = cashflows(markets,policies)
    v,c = V["option"],C["option"]
    def money(name,x):
        return float(V[name]@x-C[name])
    def score(name):
        return np.mean([rows[seed,s,"0.75",name]["score"] for s in STATES])
    require(max(abs(money(k,np.full(N,.75))-score(k)) for k in NAMES)<1e-6,"unit ledger")
    u,g1 = witness(record["limit"],A,v,c,True)
    w,g2 = witness(record["stress"],A,v,c,False)
    require(abs(record["uniform_limit"]-(1-c/v.sum()))<1e-9
            and abs(record["selective_limit"]-(1-u.mean()))<1e-9,"threshold")
    witness_error = max(abs(record["scores"][k]-money(k,w)) for k in NAMES)
    require(witness_error<1e-5,"witness money")
    a,ga = optimize(A,v,c)
    b,gb = optimize(A,v)
    dt = abs(a.mean()-u.mean())
    ds = abs(money("option",b)-money("option",w))
    require(dt<1e-8 and ds<1e-5,"independent LP does not match")
    d,gd = optimize(B,v,c)
    require(d.mean()<=a.mean()+1e-8, "subset")
    # Keep subgroup paid rates fixed, search opposite rankings at identical q.
    delta = V["robust"]-v
    lo,gl = optimize(B,delta)
    hi,gh = optimize(B,-delta)
    def change(x):
        return money("robust",x)-money("option",x)
    lower,upper = change(lo),change(hi)
    require(lower-1e-6<=score("robust")-score("option")<=upper+1e-6,"ranking interval")
    error = max(signal_error(markets,x,t) for x,t in
                [(a,False),(b,False),(u,False),(w,False),(d,True),(lo,True),(hi,True)])
    def thin(x,q):
        require(q<=x.mean(),"excess mass")
        return money("option",x*q/x.mean())
    return dict(seed=seed,uniform=float(1-c/v.sum()),original=float(1-a.mean()),
                strict=float(1-d.mean()),fixed75=money("option",b),robust75=money("robust",w),
                mid75=money("mid",w),delta_low=lower,delta_high=upper,
                regular50=float(.5*v.sum()-c),thin50=thin(a,.5),
                strict50=thin(d,.5) if d.mean()>=.5 else None,
                regular70=float(.7*v.sum()-c),thin70=thin(a,.7) if a.mean()>=.7 else None,
                strict70=thin(d,.7) if d.mean()>=.7 else None,
                errors=dict(limit=float(dt),stress=ds,signals=error,cash=witness_error,
                            complement_limit=g1,complement_stress=g2,ipm=max(ga,gb,gd,gl,gh)))
