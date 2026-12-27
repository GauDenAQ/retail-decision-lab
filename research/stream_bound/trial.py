"""Two passes over observed P01 offers. No evaluation or access to latent variables."""
from hashlib import sha256
import math
import numpy as np
from threadpoolctl import threadpool_limits

from projects.P01 import stream
from . import (NOTICE,SCHEMA,VERSION,SCALE,SCHEDULES,PRICES,config,limits,require)
from .integer import Block,prices
from .master import columns,master
from .packing import solve,polish


def observed(start,size,seed):
    return stream.build_block(start,size,seed,50)[0]


def fingerprint(d):
    h = sha256()
    for key in ("id","product","channel","day","value","cost"):
        h.update(d[key].tobytes())
    return h.digest()


def minus(a,b):
    return [x-y for x,y in zip(a,b,strict=True)]


def add(a,b):
    return [x+y for x,y in zip(a,b,strict=True)]


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def new():
    return dict(used=[0]*4,ticks=0,contacts=0,prefix_ok=True)


def book(ledger,b,ix,target,end):
    ledger["used"] = add(ledger["used"],b.use(ix))
    require(min(minus(target,ledger["used"]))>=0,"target exceeded")
    ledger["ticks"] += b.score(ix)
    ledger["lower_vnd"] = ledger["ticks"]//SCALE
    ledger["contacts"] += len(ix)
    ledger["prefix_ok"] &= min(minus(limits(end),ledger["used"]))>=0


def select(schedules,bounds,prefix):
    choices = [k for k in SCHEDULES if not prefix or schedules[k]["prefix_ok"]]
    winner = max(choices,key=lambda k:schedules[k]["ticks"])
    lower = schedules[winner]["lower_vnd"]
    upper = min(bounds[k] for k in (PRICES if prefix else PRICES[:2]))
    require(upper>=lower,"upper below incumbent")
    return dict(winner=winner,lower_vnd=lower,upper_vnd=upper,gap_vnd=upper-lower)


def first_pass(seed,n,block):
    rows,groups,ends,hashes = [],[],[],[]
    used = [0]*4
    base = None
    objective = terms = 0.
    for start in range(0,n,block):
        size = min(block,n-start)
        d = observed(start,size,seed)
        hashes.append(fingerprint(d))
        b = Block.load(d)
        cap = limits(start+size)
        ix,raw,obj = solve(d,b,minus(cap,used))
        if base is None:
            base = raw
        objective += obj
        terms += stream._dual_terms(d,base)
        used = add(used,b.use(ix))
        groups.append(columns(d,b,base,raw,ix))
        ends.append(start+size)
        rows.append(dict(start=start,size=size,edges=len(b.ids),picks={"v0":ix},targets={"v0":cap},
                         prices={"v0":prices(base)}))
        del b,d
    L = limits(n)
    v0 = dict(objective=objective,bound=terms+math.fsum(
        x*y for x,y in zip(base,L[:3]+[L[3]/1000])),prices=base)
    for k,p,prefix in (("pooled","nested",True),("free","shared",False)):
        vectors,targets = master(groups,ends,prefix)
        for row,vector,target in zip(rows,vectors,targets,strict=True):
            row["prices"][p] = vector
            row["targets"][k] = target
    return rows,hashes,v0


def run(seed,n,block):
    config(seed,n,block)
    require(stream._version()==VERSION,"P01 source version")
    with threadpool_limits(limits=1):
        rows,hashes,ref = first_pass(seed,n,block)
        sums = dict.fromkeys(PRICES,0)
        schedules = {k:new() for k in SCHEDULES}
        for item,digest in zip(rows,hashes,strict=True):
            start = item["start"]
            end = start+item["size"]
            d = observed(start,item["size"],seed)
            require(fingerprint(d)==digest,"changed stream")
            b = Block.load(d)
            item["terms"] = {}
            for key,vector in item["prices"].items():
                t = b.terms(vector)
                item["terms"][key] = t
                sums[key] += t+dot(vector,minus(limits(end),limits(start)))
            for name,ledger in schedules.items():
                target = item["targets"][name]
                if name!="v0":
                    available = minus(target,ledger["used"])
                    ix,local,_ = solve(d,b,available)
                    point = prices(local)
                    b.terms(point)  # validates safe integer range for reduced profits
                    item["picks"][name] = polish(b,ix,point,available)
                book(ledger,b,item["picks"][name],target,end)
            del b,d
    bounds = {key:-(-total//SCALE) for key,total in sums.items()}
    return dict(schema=SCHEMA,disclaimer=NOTICE,seed=seed,n=n,block=block,products=50,scale=SCALE,
                blocks=rows,schedules=schedules,bounds=bounds,prefix=select(schedules,bounds,True),
                final=select(schedules,bounds,False),v0_float_k=ref,source_sha256=VERSION)
