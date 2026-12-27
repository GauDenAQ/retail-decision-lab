"""P12 schedules. Direct Cartesian enumeration and independent paired evaluation."""

from itertools import product
from math import ceil, fsum, sqrt

import lab
import numpy as np
from scipy.special import ndtr, ndtri

from .oracle import check, near


def menu(d,cfg,g):
    yield (0,0,0),0,0.
    cap=d["capacity"][g]
    if not cap:
        return
    delta=d["effect"][g]
    for n in range(20,241,20):
        for looks in (1,2):
            if n%(20*looks):
                continue
            days=ceil(n/(cap*looks))
            fee=n//looks*(g+1)+days*(4+2*g)
            if days*looks>cfg["max_days"]:
                continue
            z=-ndtri(cfg["alpha"]/(3*looks))
            effect=delta*sqrt(n/(2*looks))/d["sd"][g]
            good=ndtr(effect-z)
            reach=ndtr(z-effect)-ndtr(-z-effect)
            amount=fsum(reach**t*(delta*n/looks-fee+good*delta*d["traffic"][g]*
                                   (90-(t+1)*days)) for t in range(looks))
            yield (n,looks,days*looks),fee*looks,amount


def exhaustive(d,cfg):
    groups=[list(menu(d,cfg,g)) for g in range(3)]
    values={}
    for choices in product(*groups):
        schedule,bill,gain=zip(*choices)
        if sum(bill)<=cfg["budget_k"]:
            values[schedule]=(sum(bill),fsum(gain))
    return values


def verify_forecast(d,cfg,decision,certificate,values):
    def key(rows):
        check([r["segment"] for r in rows]==[0,1,2],"segment order")
        return tuple((r["pairs"],r["looks"],r["days"]) for r in rows)
    price,value=values[key(decision["rows"])]
    best=max(x[1] for x in values.values())
    check(certificate["feasible"]==len(values),"count")
    check(price==decision["committed"]==certificate["committed_k"],"commitment")
    near(decision["objective"],value,"value",1e-7)
    near(certificate["upper_k"],best,"upper",1e-7)
    near(values[key(certificate["witness"])][1],best,"witness",1e-7)
    if decision["status"]=="OPTIMAL":
        near(best,value,"optimal",1e-7)


def score(d,cfg,decision,seed):
    rng=np.random.default_rng(np.random.SeedSequence(seed,spawn_key=(3,)))
    effect=np.array(d["effect"])+abs(cfg["effect_scale"])*cfg["uncertainty"]*rng.normal(size=3)*d["sd"]
    n=cfg["replications"]
    draws=rng.standard_normal((n,3,12))
    total=np.zeros(n)
    spent=np.zeros(n)
    null=np.zeros(n,bool)
    for g,row in enumerate(decision["rows"]):
        looks=row["looks"]
        if not looks:
            continue
        count=row["pairs"]//looks
        days=row["days"]//looks
        block=count//20
        z=-ndtri(cfg["alpha"]/(3*looks))
        x=draws[:,g,:block*looks].reshape(n,looks,block).mean(2)*sqrt(block)
        for delta in (None,float(effect[g])):
            y=x if delta is None else x+delta*sqrt(count/2)/d["sd"][g]
            duration=np.ones(n,np.int64)
            if looks==2:
                duration+=(abs(y[:,0])<=z)
            win=y[np.arange(n),duration-1]>z
            if delta is None:
                null |= win
            else:
                spent+=duration*(count*(g+1)+days*(4+2*g))
                total+=delta*(count*duration+win*(90-days*duration)*d["traffic"][g])
    check(max(spent)<=decision["committed"],"max liability")
    return float((total-spent).mean()),float(null.mean())
