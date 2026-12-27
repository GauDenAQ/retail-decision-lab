"""Matched simulations and deterministic integration with drift in Gaussian blocks."""

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from math import fsum, prod, sqrt, pi

import numpy as np
from scipy.special import ndtr

from quality.trial_review import panel, paths
from quality.trial_review.p12 import NOTICE, require
from .limits import METHODS, certificate, plan
from .records import HERE

RAMP=tuple(float(x) for x in np.linspace(.65,1.5,12))
ONE=(1.,)*12
MAXIMUM=(1.5,)*12
ZERO=(0.,)*12
CASES={"clean":(ONE,0.,ZERO), "ramp":(RAMP,.35,ZERO),
       "fall":(RAMP[::-1],.35,ZERO),"jump":((.65,)*3+(1.5,)*9,.35,ZERO),
       "edge":(MAXIMUM,.35,ZERO),"outside":(MAXIMUM,.75,ZERO),
       "bias":(MAXIMUM,.35,(0.,)*3+(.6,)*9)}
METRICS=("fwer","power","profit_k","pairs")
PIN="ba2006675258ea26a2e753a13b3ea7deeac60a428f93f86349b35de2de828b81"


def parameters(scenario,grid):
    """Moments of all cumulative Zs under the global null. No Markov shortcut."""
    s,rho,bias=CASES[scenario]
    ix=np.arange(12)
    cov=np.outer(s,s)*rho**np.abs(ix[:,None]-ix)
    A=np.array([(ix<k)/sqrt(k) for k,_ in grid])
    return A@bias,A@cov@A.T


@lru_cache(maxsize=12,typed=True)
def knots(order):
    # Immutable backing storage prevents a caller from changing subsequent integrals.
    return tuple(np.frombuffer(v.tobytes(),dtype=v.dtype)
                 for v in np.polynomial.legendre.leggauss(order))


def integrate(grid,mu,cov,order):
    """Integrate first-win probability over all previous continuation rectangles."""
    x,w=knots(order)
    reached=np.array(1.)
    coords=[]
    win=0.
    for j,(_,z) in enumerate(grid):
        coeff=np.linalg.solve(cov[:j,:j],cov[:j,j]) if j else np.empty(0)
        cond_sd=sqrt(cov[j,j]-float(cov[j,:j]@coeff))
        center=np.full(reached.shape,mu[j])
        for h,values in enumerate(coords):
            center+=coeff[h]*(values-mu[h]).reshape((1,)*h+(-1,)+(1,)*(j-h-1))
        win+=float(np.sum(reached*ndtr((center-z)/cond_sd)))
        if j+1==len(grid):
            break
        points=(x+1)*(z+1.5)/2-1.5
        coords.append(points)
        density=np.exp(-.5*((points-center[...,None])/cond_sd)**2)/(sqrt(2*pi)*cond_sd)
        reached=reached[...,None]*density*(w*(z+1.5)/2)
    require(0<=win<=1,"invalid integral")
    return win


def risk(scenario,blocks,method):
    require(type(blocks) is int and 1<=blocks<=12,"invalid horizon")
    require(type(scenario) is str and scenario in CASES and
            type(method) is str and method in METHODS,"invalid risk specification")
    return _risk(scenario,blocks,method)


@lru_cache(maxsize=512,typed=True)
def _risk(scenario,blocks,method):
    grid=plan(blocks)[method]
    mu,cov=parameters(scenario,grid)
    prev=integrate(grid,mu,cov,24)
    for order in (40,64,96):
        value=integrate(grid,mu,cov,order)
        if abs(value-prev)<2e-10:
            return value
        prev=value
    raise ArithmeticError("quadrature disagreement")


def paths_common(noise,scenario):
    sd,rho,bias=CASES[scenario]
    u=noise.copy()
    for j in range(1,12):
        u[:,:,j]=rho*u[:,:,j-1]+sqrt(1-rho*rho)*u[:,:,j]
    return np.pad(np.cumsum(u*sd+bias,axis=2),((0,0),(0,0),(1,0)))


def calendar(flow,sizes,method):
    # Same recruitment across methods. Only the first exit changes the bill.
    require(type(flow) in (list,tuple) and type(sizes) in (list,tuple)
            and len(sizes)==len(flow)==3,"three registered strata required")
    require(all(type(n) is int and 20<=n<=240 and n%20==0 for n in sizes),
            "invalid registered block size")
    require(all(type(a) is int and a>=7 for a in flow),"invalid recruitment capacity")
    require(type(method) is str and method in METHODS,"invalid method")
    specs=dict(pairs=sizes,days=[-(-n//(a//7)) for n,a in zip(sizes,flow)],
               looks=[len(plan(n//20)[method]) for n in sizes])
    events=[]
    for g,n in enumerate(sizes):
        baseline=paths.stages("fixed" if method=="fixed" else "adjacent",g,specs,flow[g],0)
        arm=[]
        for row,(k,z) in zip(baseline,plan(n//20)[method],strict=True):
            require(row[1]==k,"registered grid")
            arm.append((0,k,-1.5,z,*row[4:]))
        events.append(tuple(arm))
    return events


def summary(samples):
    require(len(samples)==30,"seed coverage")
    mean=fsum(x for x,_ in samples)/30
    se=sqrt(fsum(v for _,v in samples)/(900*panel.R))
    return dict(mean=mean,se=se,ci95=[mean-1.96*se,mean+1.96*se] if se else None)


def validate_draw(i, noise, local, saved, discrepancies=None):
    """Compare exact draws by default. Opt-in grid mode records both digests."""
    require(sha256(noise.astype("<f8").tobytes()).hexdigest()==local, "local draw mismatch")
    if discrepancies is None:
        require(local == saved, "draw mismatch")
    else:
        from quality.portability.values import check_noise
        check_noise(i, noise, saved)
        if local != saved:
            discrepancies.append(dict(seed=i, local=local, reference=saved))


def measure(*, discrepancies=None):
    require(panel.digest(HERE/"PROTOCOL.md")==PIN,"protocol")
    source=panel.read()
    registered={str(n):dict(arms=plan(n),proof=certificate(n)) for n in range(1,13)}
    samples=defaultdict(list)
    theory=defaultdict(list)
    trace=[]
    for row in source["traces"]:
        i=row["seed"]
        data,noise_hash,_=panel.inputs(i)
        sizes=panel.allocate(data)
        flow=data["traffic"]
        ref=row["plans"]["fixed"]
        require(tuple(ref["pairs"])==sizes and row["traffic"]==flow,"allocation")
        rng=np.random.default_rng(np.random.SeedSequence(i,spawn_key=(57,0)))
        noise=rng.standard_normal((panel.R,3,12))
        validate_draw(i,noise,noise_hash,row["noise_hash"],discrepancies)
        item=dict(seed=i,traffic=flow,pairs=sizes,noise_hash=noise_hash,
                  commitment_k=ref["committed_k"],cells={})
        events={name:calendar(flow,sizes,name) for name in METHODS}
        require(all(sum(a[-1][6] for a in ev)==ref["committed_k"]<=950
                    for ev in events.values()),"fund")
        for case in CASES:
            prefix=paths_common(noise,case)
            detail={}
            for name in METHODS:
                p=1-prod(1-risk(case,n//20,name) for n in sizes)
                theory[case,name].append(p)
                if name in ("bands","union","fixed") and case not in ("outside","bias"):
                    require(p<=.05+1e-10,"false protection")
            for effects in ("null","benefit"):
                label=case+"."+effects
                # Use integer cash reconstruction and the first exit only.
                values={n:paths.replay(events[n],flow,paths.WORLDS[effects],prefix,
                                        ref["committed_k"]) for n in METHODS}
                detail[effects]={}
                for name in (*METHODS,"bands-guard","bands-union"):
                    left,_,right=name.partition("-")
                    select=("fwer","profit_k","pairs") if effects=="null" else ("power","profit_k","pairs")
                    means=[]
                    for field in select:
                        x=values[left][field]
                        if right:
                            x=x-values[right][field]
                        m,v=panel.moment(x)
                        samples[label,name,field].append((m,v))
                        means.append(m)
                        if case=="clean" and name in ("guard","adjacent"):
                            panel.close(row["trials"][effects][name][panel.FIELDS.index(field)],m,
                                        "original replay",1e-8)
                    if not right:
                        detail[effects][name]=means
            item["cells"][case]=detail
        trace.append(item)
    tables={}
    for (label,name,field),series in samples.items():
        out=summary(series)
        if field=="fwer":
            case=label.split(".")[0]
            a,_,b=name.partition("-")
            out["integral"]=(fsum(theory[case,a])-(fsum(theory[case,b]) if b else 0))/30
        tables.setdefault(label,{}).setdefault(name,{})[field]=out
    primary=tables["edge.null"]["bands"]["fwer"]
    return dict(disclaimer=NOTICE,posthoc=True,protocol_sha256_lf=PIN,
                source_sha256_lf=panel.digest(panel.ORIGIN/"development.json"),
                scope="D",replications=panel.R,scenarios=CASES,primary=primary,
                fields=dict(null=["fwer","profit_k","pairs"],benefit=["power","profit_k","pairs"]),
                designs=registered,summary=tables,traces=trace)

