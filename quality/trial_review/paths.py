"""Independent RDL-57 boundaries, calendar and whole-path numerical oracle."""

from functools import lru_cache
from math import erfc, exp, fsum, pi, prod, sqrt

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ndtr, ndtri

from .p12 import require

# Truth in units of 1/20 thousand. All cash entries during simulation are integers.
WORLDS = dict(null=((0,0,0),1,0), benefit=((13,34,38),1,0), mixed=((0,34,-38),1,0),
              delayed=((0,34,-38),1,7), volatile=((0,0,0),1.5,0))
NEW = ("fixed","peek","bonf","adjacent","guard")
OLD = ("v1_equal","v1_neyman","v1_interim","v1_opt")


def tail(x):
    return erfc(x/sqrt(2))/2


def crossing(u, v, rho):
    """Integral wrt the current observation, independent of the Riemann sum."""
    if v is None:
        return tail(u)
    sd = sqrt(1-rho*rho)
    def integrand(y):
        return exp(-.5*y*y)*tail((rho*y-v)/sd)/sqrt(2*pi)
    p, err = quad(integrand, u, np.inf, epsabs=2e-14, epsrel=5e-13)
    require(err < 1e-11, "unstable two-look integral")
    return p


def left(u, v, rho):
    if v is None:
        return tail(u)
    # Abel transformation. Includes the entire unbounded last interval.
    x = np.linspace(u,u+4,513)
    h = ndtr((v-rho*x)/sqrt(1-rho*rho))
    return float(h[0]*tail(u) + np.diff(h) @ ndtr(-x[1:]))


@lru_cache(maxsize=12)
def boundaries(blocks):
    n = min(blocks,4)
    previous, v = 0, None
    result = []
    for i in range(1,n+1):
        k = -(-blocks*i//n)
        rho = sqrt(previous/k)
        alpha = (k*k-previous*previous)/(60*blocks*blocks)
        target = alpha*(1-1e-8)
        u = brentq(lambda y: left(y,v,rho)-target, .1, 8., xtol=1e-14)
        p = crossing(u,v,rho)
        require(0 < p <= alpha and p <= left(u,v,rho)+2e-14, "false alpha bound")
        result.append((k,u,-float(ndtri(alpha)),alpha,p))
        previous, v = k,u
    return tuple(result)


def stages(name, g, plan, flow, lag):
    """List (start block, end block, lower, upper, day, received, spent, recruitment days)."""
    n, count = plan["pairs"][g],plan["looks"][g]
    if not n:
        return ()
    capacity, blocks = flow//7, n//20
    if name in OLD:
        z = -float(ndtri(1/(60*count)))
        tests = [(i*blocks//count, (i+1)*blocks//count,-z,z) for i in range(count)]
    else:
        tests = []
        for k,u,b,_,_ in boundaries(blocks):
            if name == "fixed" and k != blocks:
                continue
            threshold = (u if name=="adjacent" else 1.5*u if name=="guard" else
                         b if name=="bonf" else -float(ndtri(1/60)))
            tests.append((0,k,-1.5,threshold))
    require(len(tests)==count, "wrong look count")
    # Explicit enrollment day for each pair; a fresh cohort starts after the lag.
    pattern = []
    cursor = 0
    for j in range(count if name in OLD else 1):
        length = n//count if name in OLD else n
        pattern.extend(cursor+1+i//capacity for i in range(length))
        cursor = pattern[-1]+lag
    events = []
    for start,k,lo,hi in tests:
        day = pattern[20*k-1]+lag
        days = [d for d in pattern if d<=day]
        paid = len(set(days))
        fee = (g+1)*len(days)+(4+2*g)*paid
        events.append((start,k,lo,hi,day,len(days),fee,paid))
    require(events[-1][4] <= 90 and events[-1][7] == plan["days"][g], "calendar")
    return tuple(events)


@lru_cache(maxsize=4)
def cosine_rule(n):
    # Clenshaw-Curtis: integrate interpolating Chebyshev polynomials exactly.
    t = np.cos(np.arange(n+1)*pi/n)
    v = np.polynomial.chebyshev.chebvander(t,n)
    moments = np.array([0. if i%2 else 2/(1-i*i) for i in range(n+1)])
    return t,np.linalg.solve(v.T,moments)


@lru_cache(maxsize=2048)
def probabilities(schedule, drift, scale, order=48):
    """Integrate the joint density on each complete continuation rectangle.

    No propagation of a discretized survivor density. Keep the full tensor of
    intermediate coordinates (at most three). Fresh V1 blocks have rho zero.
    """
    roots, weights = cosine_rule(order)
    history = np.ones(1)
    last = np.zeros(1)
    prev = 0
    result = []
    for j,(start,k,low,high) in enumerate(schedule):
        rho = 0. if start or not j else sqrt(prev/k)
        sd = sqrt(1-rho*rho)
        lo = (low-drift*sqrt(k-start))/scale
        hi = (high-drift*sqrt(k-start))/scale
        means = last*rho
        win = float((history*ndtr((means-hi)/sd)).sum())
        down = float((history*ndtr((lo-means)/sd)).sum())
        if j+1 == len(schedule):
            stop = float(history.sum())
        else:
            stop = win+down
            last = (hi+lo)/2 + roots*(hi-lo)/2
            z = (last-means[:,None])/sd
            kernel = (hi-lo)*weights*np.exp(-.5*z*z)/(2*sd*sqrt(2*pi))
            history = history[...,None]*kernel
        result.append((win,stop))
        prev = k
    require(abs(fsum(p for _,p in result)-1)<1e-10, "joint quadrature")
    return result


def expected(events, traffic, world):
    effects,scale,_ = world
    releases, early, dates = [],[],[]
    expense = during = after = pairs = unused = 0.
    for g,(ev,flow,delta) in enumerate(zip(events,traffic,effects)):
        if not ev:
            releases.append(0.)
            early.append(0.)
            dates.append([(0,1.)])
            continue
        drift = delta/20*sqrt(10)/(4+3*g)
        prob = probabilities(tuple(r[:4] for r in ev), drift,scale)
        early.append(sum(p for _,p in prob[:-1]))
        releases.append(sum(w for w,_ in prob))
        dates.append([])
        for (_,k,_,_,day,n,cost,_),(win,stop) in zip(ev,prob,strict=True):
            dates[-1].append((day,stop))
            expense += stop*cost
            during += stop*n*delta/20
            after += win*(90-day)*flow*delta/20
            pairs += stop*n
            unused += stop*(n-20*k)
    # E max D = sum_{d>=0} P(some group is still running after d).
    days = fsum(1-prod(sum(p for t,p in dist if t<=d) for dist in dates)
                for d in range(max(t for dist in dates for t,_ in dist)))
    good = [x for x,d in zip(releases,effects) if d>0]
    correct = prod(x if d>0 else 1-x for x,d in zip(releases,effects))
    profit = during+after-expense
    out = dict(fwer=1-prod(1-x for x,d in zip(releases,effects) if d<=0),
               harm=1-prod(1-x for x,d in zip(releases,effects) if d<0),
               missed=1-prod(good),wrong=1-correct,early=1-prod(1-x for x in early),
               days=days,pairs=pairs,unused=unused,spent_k=expense,during_k=during,
               profit_k=profit,regret_k=90*sum(t*max(d,0) for t,d in zip(traffic,effects))/20-profit)
    if good:
        out["power"] = sum(good)/len(good)
    out.update({f"release_{g}":x for g,x in enumerate(releases)})
    return out


def replay(events, traffic, world, noise, commitment):
    """Post-hoc first-exit reconstruction using prefix sums and integer cash."""
    effects,scale,_ = world
    size = len(noise)
    take = np.zeros((3,size),bool)
    days = np.zeros((3,size),np.int64)
    paid = np.zeros(size,np.int64)
    n = np.zeros_like(paid)
    used, during, after, wait, wrong = (np.zeros_like(paid) for _ in range(5))
    early = np.zeros(size,bool)
    for g,(ev,flow,d) in enumerate(zip(events,traffic,effects)):
        if not ev:
            wrong += max(0,d)*90*flow
            continue
        z = np.stack([(noise[:,g,k]-noise[:,g,l])*scale/sqrt(k-l) +
                      d*sqrt(10*(k-l))/(20*(4+3*g)) for l,k,*_ in ev])
        lo = np.array([x[2] for x in ev])[:,None]
        hi = np.array([x[3] for x in ev])[:,None]
        hit = z>hi
        stop = hit | (z<lo)
        stop[-1] = True
        index = stop.argmax(0)
        take[g] = hit[index,np.arange(size)]
        early |= index<len(ev)-1
        counts,dates,intake,bill = np.array([(20*k,date,r,cost) for _,k,_,_,date,r,cost,_ in ev]).T[:,index]
        days[g] = dates
        n += intake
        used += counts
        paid += bill
        during += d*intake
        after += d*flow*(90-dates)*take[g]
        wait += (flow*dates-intake)*d if d>0 else -d*intake
        wrong += (take[g] != (d>0))*abs(d)*flow*(90-dates)
    require(paid.max()<=commitment and np.all(n>=used), "budget or label balance")
    cash = during+after-20*paid
    oracle = 90*sum(t*max(0,d) for t,d in zip(traffic,effects))
    require(np.all(oracle-cash == wait+wrong+20*paid), "integer cash imbalance")
    delta = np.array(effects)
    wins = take[delta>0]
    output = dict(fwer=take[delta<=0].any(0),harm=take[delta<0].any(0),
                  wrong=(take!=(delta>0)[:,None]).any(0), missed=(~wins).any(0),early=early,
                  pairs=n,unused=n-used,days=days.max(0),spent_k=paid,during_k=during/20,
                  profit_k=cash/20,regret_k=(oracle-cash)/20,
                  trial_loss_k=wait/20,selection_loss_k=wrong/20)
    output.update({f"release_{g}":v for g,v in enumerate(take)})
    if len(wins):
        output["power"] = wins.mean(0)
    return {k:v.astype(float,copy=False) for k,v in output.items()}

