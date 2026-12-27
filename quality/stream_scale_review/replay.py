"""Replay all cases under instrumentation; no writes in the author's package."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json

from . import HERE, SRC, DEV, PLAN, NOTICE, need
from .records import archived, chain, hash_of, identity, lock
from quality.stream_bound_review.review import AUTHOR, CASES, read, same, stream
from research.stream_bound import master
from research.stream_scale import pipeline, journal, check
import numpy as np
from threadpoolctl import threadpool_limits


def legacy(rows):
    p=rows[0]
    count=p["n"]//p["block"]
    blocks=[]
    for i in range(count):
        a,b=rows[1+i],rows[count+2+i]
        blocks.append(dict(start=a["start"],size=a["size"],edges=a["edges"],terms=b["terms"],
                           picks=dict(v0=a["picks"],**b["picks"]),**rows[count+1][i]))
    final=rows[-1].copy()
    del final["edges"]
    return dict(disclaimer=NOTICE,block=p["block"],n=p["n"],products=50,schema="P01-bound-v1",
                scale=p["scale"],seed=p["seed"],source_sha256=p["p01"],blocks=blocks,**final)


def verify_response(d,r):
    ch=np.asarray(d["channel"])
    valid=(d["eligible"] & (d["value"]>0) & (d["cost"]<=d["budget"]) &
           (np.asarray(d["capacities"])[ch]>0) & d["consent"][d["id"]] & (d["recent"][d["id"]]<2))
    count=int(np.count_nonzero(valid))
    need(r["variables"]==r["eligible_positive"]==count and type(r["variables"]) is int,"variable count")
    need(count>0 and r["status"]=="FEASIBLE" and r["method"]=="dual_repair","unexpected status")
    need(len(r["prices"])==4 and all(type(v) is float and v>=0 and np.isfinite(v) for v in r["prices"]),
         "missing dual prices")
    need(all(valid[row["offer"]] for row in r["rows"]),"ineligible choice")
    return count


def one(key,original=None):
    s,n,w=key
    p=identity(key)
    build,solve,lp=stream.build_block,stream.model.solve,master.linprog
    minimize=stream.model.minimize
    internal={}
    abnormal=[]
    def heuristic(*args,**kwargs):
        answer=minimize(*args,**kwargs)
        state=f"{int(answer.status)}: {answer.message}".strip()
        internal[state]=internal.get(state,0)+1
        if not answer.success:
            i=len(solves)
            mode="v0" if i<n//w else ("pooled","free")[(i-n//w)%2]
            abnormal.append(dict(mode=mode,start=inputs[-1],status=int(answer.status),
                                 iterations=int(answer.nit),finite=bool(np.isfinite(answer.x).all())))
        return answer
    inputs,solves,programs=[],[],[]
    class Input:
        def __init__(self,obs):
            self.obs=obs
        def __getitem__(self,index):
            need(type(index) is int and index==0,"latent access")
            return self.obs
    def source(start,width,seed,products):
        need((seed,width,products)==(s,w,50) and 0<=start<=n-w,"out of plan")
        inputs.append(start)
        return Input(build(start,width,seed,products)[0])
    def model(d,cfg):
        same(cfg,dict(milp_edges=0,seconds=25.,dual_steps=25),"v0 config")
        r=solve(d,cfg)
        solves.append((d["offset"],verify_response(d,r)))
        return r
    def program(cost,**kw):
        need(kw["options"]["threads"]==1,"worker count")
        sol=lp(cost,**kw)
        need(sol.status==0 and sol.success and sol.x is not None,"LP status")
        A,b=kw["A_eq"],kw["b_eq"]
        y=sol.eqlin.marginals
        # Diagnostic tolerances for restricted floating LPs only. No integer certificate slack.
        need(min(sol.x)>=-1e-7 and max(abs(A@sol.x-b))<=1e-6 and
             min(cost-A.T@y)>=-1e-6 and abs(cost@sol.x-b@y)<=1e-6,"restricted LP primal/dual")
        programs.append(int(sol.status))
        return sol
    with TemporaryDirectory(dir=HERE) as tmp:
        path=Path(tmp)/"trial"
        j=journal.Journal(path,p,hash_of(p),"run",journal.Meter())
        with patch.object(stream,"build_block",source),patch.object(stream.model,"solve",model), \
             patch.object(stream.model,"minimize",heuristic), \
             patch.object(master,"linprog",program),patch.object(stream.model,"evaluate",
                side_effect=AssertionError("scoring")):
            result=pipeline.advance(j)
        times=list(range(0,n,w))
        need(inputs==times*2 and [a for a,_ in solves]==times+[i for i in times for _ in range(2)]
             and programs==[0,0],"trace order")
        rows,_=chain(path,key,j.head)
        checked=journal.Journal(path,p,hash_of(p),"check",journal.Meter(),j.head)
        with patch.object(stream.model,"solve",side_effect=AssertionError("solve during audit")), \
             patch.object(master,"linprog",side_effect=AssertionError("LP during audit")):
            same(check.verify(checked),result,"check")
    if original is not None:
        same(legacy(rows),original,"RDL-126 compatibility")
    else:
        old,report=archived(key)
        same(rows,old,"RDL-134 replay")
        need(report["head"]==j.head,"runtime head")
    return rows,dict(seed=s,n=n,head=j.head,reads=len(inputs),calls=len(solves),lp=len(programs),
                     min_variables=min(q for _,q in solves),lbfgsb=internal,abnormal=abnormal)


def replay():
    lock()
    lines=(AUTHOR/"development.jsonl").read_bytes().splitlines()
    out=[]
    with threadpool_limits(1):
        for key,line in zip(CASES,lines,strict=True):
            _,r=one(key,read(line))
            out.append(r)
        trace=[]
        for key in DEV:
            rows,r=one(key)
            out.append(r)
            blocks=[dict(start=t,**dict.fromkeys(["v0","pooled","free"],"FEASIBLE/dual_repair"))
                    for t in range(0,key[1],key[2])]
            trace.append(dict(name=f"dev_{key[1]}_{key[0]}",replayed_head=r["head"],blocks=blocks,
                              lp_prefix=0,lp_final=0,final="FEASIBLE",prefix="FEASIBLE",
                              free_prefix_ok=rows[-1]["schedules"]["free"]["prefix_ok"]))
    same(dict(disclaimer=NOTICE,post_hoc=True,plans_sha256=PLAN,cases=trace),
         read((SRC/"runtime_status.json").read_bytes()),"status report")
    lock()
    return dict(disclaimer=NOTICE,cases=out,totals={k:sum(row[k] for row in out) for k in ("reads","calls","lp")})


if __name__=="__main__":
    print(json.dumps(replay(),ensure_ascii=False,indent=2))
