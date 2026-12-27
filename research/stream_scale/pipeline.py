"""Finite snapshots for a two-pass incumbent and dual certificate."""
import math
import time

from research.stream_bound import PRICES,SCHEDULES,limits
from research.stream_bound.integer import Block,prices,valid
from research.stream_bound.packing import polish
from research.stream_bound.master import columns,master
from research.stream_bound.trial import observed,minus,add,dot,book,new,select
from .guard import solve,fingerprint,eligibility
from . import SCALE,stream,require
from .journal import validate_plan


def first(j,index):
    p = j.p
    size = p["block"]
    start = (index-1)*size
    d = observed(start,size,p["seed"])
    b = Block.load(d)
    eligibility(d,b)
    before = fingerprint(d)
    used = [0]*4 if index==1 else j.get(index-1)["used"]
    ix,raw,obj = solve(d,b,minus(limits(start+size),used))
    first_price = raw if index==1 else j.get(1)["raw"]
    require(valid(prices(raw)),"out-of-range local price")
    require(fingerprint(d)==before,"solver changed offers")
    return dict(start=start,size=size,edges=len(b.ids),fingerprint=before,
                used=add(used,b.use(ix)),picks=ix,raw=raw,objective_k=obj,
                columns=columns(d,b,first_price,raw,ix))


def pricing(j):
    size = j.p["block"]
    groups = [j.get(k)["columns"] for k in range(1,j.count+1)]
    ends = [k*size for k in range(1,j.count+1)]
    a = prices(j.get(1)["raw"])
    start = time.perf_counter()
    nested,pooled = master(groups,ends,True)
    shared,free = master(groups,ends,False)
    j.meter.lp = time.perf_counter()-start
    require(all(valid(x) for x in [a,*nested,*shared]),"price overflow")
    return [dict(prices=dict(v0=a,nested=nested[k],shared=shared[k]),
                 targets=dict(v0=limits(end),pooled=pooled[k],free=free[k]))
            for k,end in enumerate(ends)]


def second(j,index):
    i = index-j.count-1
    old = j.get(i)
    setting = j.get(j.count+1)[i-1]
    start,size = old["start"],old["size"]
    end = start+size
    d = observed(start,size,j.p["seed"])
    require(fingerprint(d)==old["fingerprint"],"observations differ between passes")
    b = Block.load(d)
    eligibility(d,b)
    if i==1:
        schedules = {k:new() for k in SCHEDULES}
        totals = dict.fromkeys(PRICES,0)
    else:
        previous = j.get(index-1)
        schedules,totals = previous["schedules"],previous["total_ticks"]
    terms = {}
    for k,point in setting["prices"].items():
        terms[k] = b.terms(point)
        total = terms[k]+dot(point,minus(limits(end),limits(start)))
        require(type(total) is int and total>=0,"dual integer")
        totals[k] += total
    picks = {}
    for k in SCHEDULES:
        target = setting["targets"][k]
        if k=="v0":
            ix = old["picks"]
        else:
            available = minus(target,schedules[k]["used"])
            ix,raw,_ = solve(d,b,available)
            point = prices(raw)
            require(valid(point),"local price overflow")
            ix = polish(b,ix,point,available)
            picks[k] = ix
        book(schedules[k],b,ix,target,end)
    require(schedules["v0"]["used"]==old["used"],"incumbent mismatch")
    require(fingerprint(d)==old["fingerprint"],"solver changed offers")
    return dict(start=start,size=size,edges=len(b.ids),picks=picks,terms=terms,
                total_ticks=totals,schedules=schedules,
                old_terms_k=stream._dual_terms(d,j.get(1)["raw"]))


def finish(j):
    validate_plan(j.p,j.pin)
    last = j.get(2*j.count+1)
    bounds = {k:-(-x//SCALE) for k,x in last["total_ticks"].items()}
    schedules = last["schedules"]
    objective = terms = 0.
    edges = 0
    for k in range(1,j.count+1):
        first_row = j.get(k)
        objective += first_row["objective_k"]
        edges += first_row["edges"]
        terms += j.get(k+j.count+1)["old_terms_k"]
    raw = j.get(1)["raw"]
    L = limits(j.p["n"])
    upper = terms+math.fsum(x*y for x,y in zip(raw,L[:3]+[L[3]/1000]))
    return dict(edges=edges,schedules=schedules,bounds=bounds,
                prefix=select(schedules,bounds,True),final=select(schedules,bounds,False),
                v0_float_k=dict(prices=raw,objective=objective,bound=upper))


def advance(j,max_new=None):
    require(max_new is None or type(max_new) is int and max_new>=1,"max_new")
    before = len(j.heads)
    while not j.complete and (max_new is None or len(j.heads)-before<max_new):
        j.meter.guard(j.p,j.size)
        t = len(j.heads)
        if t==0:
            row = j.p
        elif t<=j.count:
            row = first(j,t)
        elif t==j.count+1:
            row = pricing(j)
        elif t<=2*j.count+1:
            row = second(j,t)
        else:
            row = finish(j)
        j.append(row)
        del row
    j.meter.guard(j.p,j.size)
    return j.get(len(j.heads)-1) if j.complete else None
