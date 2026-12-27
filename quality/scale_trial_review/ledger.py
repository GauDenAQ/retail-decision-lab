"""Read only a finished, explicitly identified export. Reconstruct cases and the statistical test."""
from . import DEV,P01,NOTICE,STAGES,ZERO,S,need
from .common import safe,read,same,tag,hexid,registration,decision,verify_pin
from .audit import files,calculate
import math


def number(x):
    return type(x) is float and math.isfinite(x) and x>=0


def resource(d,cfg,field):
    need(number(d[field]) and d[field]<=cfg["seconds"] and number(d["peak_mib"]) and
         0<d["peak_mib"]<=cfg["memory_mib"] and number(d["cpu_s"]) and number(d["lp_s"])
         and d["lp_s"]<=d[field],"resources")


def timeline(root,p,pin,head,commit,reviews,last):
    need(last in STAGES and hexid(head) and hexid(commit,40),"external anchors")
    stages=STAGES[:STAGES.index(last)+1]
    need(len(reviews)==len(stages) and all(hexid(x) for x in reviews),"review list")
    seq=0
    prev=ZERO
    ns=0
    def take(stage,index,allowed):
        nonlocal seq,prev,ns
        event=read(root/f"{seq:05d}.event")
        t=event["time_ns"]
        need(type(t) is int and t>0 and t>=ns,"clock")
        kind=event["kind"]
        need(kind in allowed,"unexpected transition or failed run")
        payload=dict(seq=seq,prev=prev,registration=pin,stage=stage,index=index,kind=kind,
                     data=event["data"],time_ns=t,disclaimer=NOTICE)
        prev=tag(payload)
        same(event,dict(**payload,sha256=prev),"event chain")
        ns=t
        seq+=1
        return kind,event["data"]
    cases=[]
    outcomes=[]
    for stage,review in zip(stages,reviews):
        cfg=p["stages"][stage]
        size=cfg["count"]
        same(take(stage,0,["GATE"])[1],dict(commit=commit,review=review),"approval")
        current=[]
        for i in range(size):
            pauses=[]
            spent=0.
            while True:
                _,op=take(stage,i,["OPEN"])
                same(op,dict(checkpoint=pauses[-1] if pauses else ZERO,attempt=len(pauses)+1),"attempt")
                kind,d=take(stage,i,["PAUSE","DONE"])
                if kind=="DONE":
                    break
                need(set(d)==set("spent head reason peak_mib cpu_s lp_s".split())
                     and number(d["spent"]) and spent<=d["spent"]<=cfg["seconds"]
                     and (hexid(d["head"]) or d["head"]==ZERO),"pause")
                if d["reason"]=="process_lost":
                    need(all(d[k] is None for k in ("cpu_s","lp_s","peak_mib")),"lost metrics")
                else:
                    need(d["reason"]=="checkpoint","pause reason")
                    resource(d,cfg,"spent")
                spent=d["spent"]
                pauses.append(d["head"])
            need(set(d)==set("head plan steps bytes metrics last_build_s check_s attempts v0_s v0_build_s "
                             "v0_check_s v0_temp_bytes elapsed_s cpu_s lp_s peak_mib".split()),"receipt schema")
            resource(d,cfg,"elapsed_s")
            need(hexid(d["head"]) and hexid(d["plan"]) and type(d["v0_temp_bytes"]) is int
                 and d["v0_temp_bytes"]>0 and all(number(d[k]) for k in
                 ("last_build_s","check_s","v0_build_s","v0_check_s","v0_s"))
                 and d["v0_s"]+1e-6>=d["v0_build_s"]+d["v0_check_s"]
                 and d["elapsed_s"]+1e-6>=spent+d["last_build_s"]+d["check_s"]+d["v0_s"],"case timing")
            same(d["attempts"],len(pauses)+1,"attempt count")
            cases.append((stage,i,d,pauses))
            current.append(d)
        same(take(stage,size,["VERIFY_OPEN"])[1],{},"check start")
        _,checked=take(stage,size,["CHECKED"])
        need(set(checked)=={"timing","primary"} and len(checked["timing"])==size,"checks")
        for t,d in zip(checked["timing"],current):
            need(set(t)==set("elapsed_s cpu_s lp_s peak_mib replay_s recheck_s".split()),"recheck timing")
            resource(t,cfg,"elapsed_s")
            need(number(t["recheck_s"]) and number(t["replay_s"]) and
                 t["replay_s"]<=t["recheck_s"]+1e-4 and t["recheck_s"]==t["elapsed_s"]-d["elapsed_s"],
                 "recheck accounting")
        outcomes.append(checked["primary"])
    need(prev==head and len(list(root.glob("*.event")))==seq,"final event")
    expected={f"{stage}_{i:02d}" for stage,i,_,_ in cases}
    need({path.name for path in root.iterdir() if path.is_dir()}==expected,"extra or missing case")
    return cases,outcomes


def verify(root,p,pin,head,commit,reviews,last,*,dry):
    safe(root)
    registration(p,pin,dry)
    cases,outcomes=timeline(root,p,pin,head,commit,reviews,last)
    # Do not touch a generator until *all* identities, chains, pauses and the ordered digest match.
    order=[]
    verified=[]
    for stage,i,d,pauses in cases:
        folder=root/f"{stage}_{i:02d}"
        safe(folder)
        seed=read(folder/"000000.json.gz",True)["data"]["seed"]
        need(type(seed) is int and (seed==DEV[i] if dry else 2**62<=seed<2**63),"cohort domain")
        if stage==STAGES[0]:
            order.append(seed)
        else:
            need(seed==order[i],"stage sample drift")
        plan=dict(**p["stages"][stage],registration=pin,stage=stage,index=i,seed=seed,products=50,
                  threads=1,p01=P01,scale=S,disclaimer=NOTICE)
        get=files(folder,plan,d,pauses)
        verified.append((plan,get,d))
    need(len(order)==len(set(order))==p["stages"][STAGES[0]]["count"]
         and tag(order)==p["seeds_sha256"],"ordered seed commitment")
    primary=[]
    results=[]
    for plan,get,d in verified:
        report=calculate(get,plan,dry)
        same(report,d["metrics"],"case metrics")
        if plan["stage"]==STAGES[0]:
            primary.append(report)
        results.append(dict(stage=plan["stage"],index=plan["index"],n=plan["n"],edges=report["edges"],
                            g0=report["g0"],g1=report["g1"],hit=report["hit"],stopped=report["stopped"],
                            prefix=report["prefix"],final=report["final"],free_blocks=report["free_blocks"]))
    value=decision(primary,dry)
    for answer in outcomes:
        same(value,answer,"primary statistic")
    # Confirm external chain again after the arithmetic pass.
    same(timeline(root,p,pin,head,commit,reviews,last),[cases,outcomes],"events changed")
    for (stage,i,d,pauses),(plan,_,_) in zip(cases,verified):
        files(root/f"{stage}_{i:02d}",plan,d,pauses)
    verify_pin()
    return dict(disclaimer=NOTICE,dry=dry,verified=True,unit="VND",primary=value,
                cases=results,edges=sum(r["edges"] for r in results))
