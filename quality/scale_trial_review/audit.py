"""Review untrusted case records. No imports from the author or any solver."""
from math import floor,ulp,fsum,isfinite
import numpy as np
from . import NOTICE,need,cap,S,ZERO,P01
from .common import safe,read,same,tag,hexid
from .profiles import rebuild,fingerprint
from .policy import Table,quantize

METHODS=("v0","pooled","free")
PRICES=("v0","nested","shared")


def delta(a,b):
    return [x-y for x,y in zip(a,b,strict=True)]


def mult(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def files(root,plan,receipt,pauses):
    safe(root)
    count=plan["n"]//plan["block"]
    stages=["plan"]+["first"]*count+["prices"]+["second"]*count+["summary"]
    pin=tag(plan)
    same([receipt["plan"],receipt["steps"]],[pin,len(stages)],"plan or length")
    head=ZERO
    names=set()
    size=0
    heads=[ZERO]
    for i,stage in enumerate(stages):
        row=root/f"{i:06d}.json.gz"
        mark=root/f"{i:06d}.anchor"
        obj=read(row,True)
        payload=dict(seq=i,stage=stage,plan_sha256=pin,prev=head,disclaimer=NOTICE,data=obj["data"])
        head=tag(payload)
        same(obj,dict(**payload,sha256=head),"case chain")
        same(read(mark),dict(seq=i,head=head,plan=pin,disclaimer=NOTICE),"step receipt")
        need(mark.stat().st_size<=512,"receipt bytes")
        size+=row.stat().st_size+mark.stat().st_size
        names.update((row.name,mark.name))
        heads.append(head)
        if i==0:
            same(obj["data"],plan,"case plan")
    for path in root.iterdir():
        if path.name not in names:
            safe(path)
            need(path.name.startswith(".pending-") and path.is_file() and not path.is_symlink(),"extra file")
            size+=path.stat().st_size
    need(head==receipt["head"] and type(receipt["bytes"]) is int and size==receipt["bytes"]
         and size+receipt["v0_temp_bytes"]<=plan["disk_mib"]*2**20,"disk or head")
    positions=[heads.index(t) for t in pauses]
    need(positions==sorted(positions),"rollback")
    def get(i):
        obj=read(root/f"{i:06d}.json.gz",True)
        need(obj.pop("sha256")==heads[i+1]==tag(obj),"step changed")
        return obj["data"]
    return get


def lp(proof,groups,caps,prefix):
    # Independent direct evaluation of the restricted LP at the recorded mix and prices.
    need(set(proof)==set("code iterations variables response_sha256 prices mix".split())
         and type(proof["iterations"]) is int and proof["iterations"]>=0
         and hexid(proof["response_sha256"]),"LP metadata")
    same([proof["code"],proof["variables"]],[0,sum(map(len,groups))+4*(len(groups) if prefix else 1)],"LP status")
    q=proof["prices"]
    primal=[]
    dual=[]
    usage=[]
    for i,(p,weights,group) in enumerate(zip(q,proof["mix"],groups,strict=True)):
        quantize(p)
        if i:
            need(min(delta(q[i-1],p))>=0 and (prefix or p==q[0]),"LP price order")
        need(type(weights) is list and len(weights)==len(group)
             and all(type(w) is float and isfinite(w) and w>=-1e-7 for w in weights)
             and abs(fsum(weights)-1)<1e-7,"weights")
        gain=[v for _,v in group]
        charge=[u for u,_ in group]
        use=np.asarray(weights)[:,None]*np.asarray(charge)
        usage.append(use)
        primal.append(fsum(w*v for w,v in zip(weights,gain)))
        shadow=delta(p,q[i+1] if i+1<len(q) else [0]*4)
        def units(u):
            return [*u[:3],u[3]/1000]
        dual.append(max(v-mult(p,units(u)) for u,v in group)+mult(shadow,units(caps[i])))
    need(abs(fsum(primal)-fsum(dual))<1e-6+1e-9*abs(fsum(primal)),"restricted dual gap")
    # Match the locked summation order for the floating nearest-unit targets.
    use=np.add.reduceat(np.concatenate(usage),np.cumsum([0]+list(map(len,groups[:-1]))),axis=0).cumsum(axis=0)
    extra=np.maximum(0,np.array(caps[-1])-use[-1])
    targets=[]
    for i,line in enumerate(use):
        limit=caps[i] if prefix else caps[-1]
        if prefix or i==len(caps)-1:
            need(max((line-limit)/np.array([1,1,1,1000]))<=1e-6,"LP usage")
        rounded=[u*floor(.5+x/u) for x,u in zip(line+extra,(1,1,1,50))]
        targets.append([min(max(x,0),y) for x,y in zip(rounded,limit)])
    targets[-1]=caps[-1]
    return [quantize(p) for p in q],targets


def settings(get,count,caps):
    base=get(1)["raw"]
    first=quantize(base)
    alloc=get(count+1)
    need(set(alloc)=={"settings","proof"} and set(alloc["proof"])=={"P","F"},"allocation keys")
    groups=[get(t)["columns"] for t in range(1,count+1)]
    for group in groups:
        need(type(group) is list and 1<=len(group)<=42,"column count")
        for used,value in group:
            need(len(used)==4 and all(type(x) is int and 0<=x<=10**10 for x in used)
                 and type(value) is float and 0<=value<=1e8,"column range")
    q,p=lp(alloc["proof"]["P"],groups,caps,True)
    u,f=lp(alloc["proof"]["F"],groups,caps,False)
    expected=[dict(prices=dict(v0=first,nested=q[t],shared=u[t]),
                   targets=dict(v0=caps[t],pooled=p[t],free=f[t])) for t in range(count)]
    same(alloc["settings"],expected,"LP price or target")
    return base,expected


def interval(books,upper,prefix):
    options=[k for k in METHODS if not prefix or books[k]["prefix_ok"]]
    k=max(options,key=lambda m:books[m]["ticks"])
    lo=books[k]["lower_vnd"]
    hi=min(upper.values()) if prefix else min(upper["v0"],upper["shared"])
    need(hi>=lo,"interval")
    return dict(winner=k,lower_vnd=lo,upper_vnd=hi,gap_vnd=hi-lo)


def calculate(get,plan,dry):
    width,n=plan["block"],plan["n"]
    count=n//width
    caps=[cap(i*width) for i in range(1,count+1)]
    base,config=settings(get,count,caps)
    books={k:dict(used=[0]*4,contacts=0,ticks=0,prefix_ok=True) for k in METHODS}
    codes={k:[0]*4 for k in METHODS}
    stopped=[]
    dual=dict.fromkeys(PRICES,0)
    shadow=dict.fromkeys(PRICES,0)
    free_max=[0]*4
    violations=edges=0
    for i,setting in enumerate(config):
        start=i*width
        a,b=get(i+1),get(count+2+i)
        need(set(a)==set("start size edges fingerprint picks objective_k used columns solver raw".split())
             and set(b)==set("start size edges picks terms total_ticks schedules old_terms_k solver".split())
             and set(b["solver"])==set(b["picks"])=={"pooled","free"},"block keys")
        d=rebuild(start,width,plan["seed"],published=not dry)
        need(fingerprint(d)==a["fingerprint"],"cohort")
        for row in (a,b):
            same([row[k] for k in ("start","size","edges")],[start,width,len(d["id"])],"range")
        edges+=len(d["id"])
        tbl=Table(d)
        old=tbl.legacy(base)
        need(type(b["old_terms_k"]) is float and abs(old-b["old_terms_k"])<=8*ulp(old),"legacy terms")
        terms={}
        totals={}
        for k,q in setting["prices"].items():
            terms[k]=tbl.residual(q)
            dual[k]+=terms[k]
            if i:
                change=delta(config[i-1]["prices"][k],q)
                need(min(change)>=0 and (k=="nested" or max(change)==0),"price direction")
                shadow[k]+=mult(change,caps[i-1])
            totals[k]=dual[k]+shadow[k]+mult(q,caps[i])
        same([b["terms"],b["total_ticks"]],[terms,totals],"integer bound")
        for k,row in books.items():
            target=setting["targets"][k]
            if i:
                need(min(delta(target,config[i-1]["targets"][k]))>=0,"target order")
            avail=delta(target,row["used"])
            diag=a["solver"] if k=="v0" else b["solver"][k]
            raw=tbl.response(avail,diag)
            if k=="v0":
                picks=a["picks"]
                same([raw,diag["raw_prices"]],[picks,a["raw"]],"v0")
                same(a["objective_k"],fsum(tbl.val[raw]),"objective")
                same(a["columns"],tbl.lattice(base,a["raw"],raw),"all candidate columns")
            else:
                picks=b["picks"][k]
                same(tbl.polish(raw,quantize(diag["raw_prices"]),avail),picks,"polished decisions")
            need(len(set(tbl.person[picks]))==len(picks),"duplicate")
            cost=tbl.usage(picks)
            need(min(delta(avail,cost))>=0,"target exceeded")
            row["used"]=[v+w for v,w in zip(row["used"],cost)]
            row["ticks"]+=sum(map(int,tbl.lo[picks]))
            row["contacts"]+=len(picks)
            row["lower_vnd"]=row["ticks"]//S
            excess=delta(row["used"],caps[i])
            row["prefix_ok"] &= max(excess)<=0
            if k=="free":
                free_max=[max(a,b) for a,b in zip(free_max,excess)]
                violations+=int(max(excess)>0)
            else:
                need(row["prefix_ok"],"over prefix")
            if row["prefix_ok"]:
                need(row["ticks"]<=min(totals.values()),"prefix contradiction")
            if max(excess)<=0:
                need(row["ticks"]<=min(totals["v0"],totals["shared"]),"terminal contradiction")
            code=diag["search_code"]
            codes[k][3 if code is None else code]+=1
            if code in (1,2):
                stopped.append([i+1,k,code,diag["iterations"]])
        same(books["v0"]["used"],a["used"],"v0 ledger")
        same(books,b["schedules"],"schedule ledger")
        del d,tbl
    upper={k:-(-t//S) for k,t in totals.items()}
    lower={k:v["lower_vnd"] for k,v in books.items()}
    P,F=interval(books,upper,True),interval(books,upper,False)
    same(get(2*count+2),dict(schedules=books,bounds=upper,prefix=P,final=F,status="FEASIBLE"),"summary")
    g0=upper["v0"]-lower["v0"]
    g1=upper["nested"]-lower["pooled"]
    return dict(g0=g0,g1=g1,hit=g0>0 and g1<=4*g0//5 and lower["pooled"]>=lower["v0"],
                edges=edges,upper=upper,lower=lower,prefix=P,final=F,search_codes=codes,stopped=stopped,
                relative={k:r["gap_vnd"]/r["lower_vnd"] if r["lower_vnd"] else None
                          for k,r in (("prefix",P),("final",F))},
                tighten=[upper["v0"]-upper[k] for k in ("nested","shared")],
                gain=[lower[k]-lower["v0"] for k in ("pooled","free")],
                free_blocks=violations,free_max=free_max,slack={k:delta(caps[-1],v["used"]) for k,v in books.items()},
                loss=[max(0,F["lower_vnd"]-P["upper_vnd"]),F["upper_vnd"]-P["lower_vnd"]])
