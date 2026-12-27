"""Exact independent audit for the six RDL-134 certificates on disk; never solve or score."""
import json
import math
from fractions import Fraction
from . import SRC,HERE,DEV,NOTICE,S,D,need,cap,ceil_div,MANIFEST,PLAN
from .records import lock,archived,read,same
from .offers import rebuild,fingerprint
from quality.stream_bound_review.review import BOOKS,PRICES,block_rows,surplus,quota_value
from quality.stream_bound_review.cash import cash_lp,envelope


def criterion(summary):
    b=summary["bounds"]
    lower={k:r["lower_vnd"] for k,r in summary["schedules"].items()}
    g0,g1=b["v0"]-lower["v0"],b["nested"]-lower["pooled"]
    gain=lower["pooled"]-lower["v0"]
    need(min(g0,g1)>=0,"negative interval")
    return dict(g0=g0,g1=g1,gain=gain,meets=(g0>0 and g1*5<=g0*4 and gain>=0))


def vector(row):
    need(type(row) is list and len(row)==4 and all(type(x) is int and x>=0 for x in row),"vector")


def scan(rows,key):
    s,n,w=key
    need(key in DEV,"public cases only")
    count=n//w
    settings=rows[count+1]
    need(len(settings)==count and len(rows)==2*count+3,"coverage")
    caps=[cap(k*w) for k in range(1,count+1)]
    qs={k:[] for k in PRICES}
    used={k:[0]*4 for k in BOOKS}
    total=dict.fromkeys(BOOKS,0)
    exact=dict.fromkeys(BOOKS,0)
    residual=dict.fromkeys(PRICES,0)
    failures={k:[] for k in BOOKS}
    hull=[]
    old_base=rows[1]["raw"]
    old_upper=old_value=0.
    edges=0
    for idx,setting in enumerate(settings):
        a,b=rows[1+idx],rows[2+count+idx]
        need(set(a)==set("start size edges fingerprint used picks raw objective_k columns".split())
             and set(b)==set("start size edges picks terms total_ticks schedules old_terms_k".split()),"schema")
        start=idx*w
        end=start+w
        d=rebuild(start,w,s)
        need(fingerprint(d)==a["fingerprint"],"rebuilt observations")
        groups,indexed=block_rows(d)
        edges+=len(indexed)
        for rec in (a,b):
            same([rec[x] for x in ("start","size","edges")],[start,w,len(indexed)],"dimensions")
        need(set(setting)=={"prices","targets"} and set(setting["prices"])==set(PRICES)
             and set(setting["targets"])==set(BOOKS),"labels")
        terms={}
        for k,prices in qs.items():
            point=setting["prices"][k]
            vector(point)
            need(max(point[:3])<=10**15 and point[3]<=10**10,"price domain")
            if prices:
                need(point==prices[0] if k!="nested" else all(x<=y for x,y in zip(point,prices[-1])),
                     "price order")
            prices.append(point)
            terms[k]=surplus(groups,point)
            residual[k]+=terms[k]
        same(qs["v0"][-1],[math.ceil(Fraction(x)*u) for x,u in zip(old_base,[10**9]*3+[S])],"base price")
        dual={k:residual[k]+quota_value(points,caps[:idx+1]) for k,points in qs.items()}
        same(b["terms"],terms,"block dual")
        same(b["total_ticks"],dual,"cumulative dual")
        # Keeping just hull vertices leaves max(v - q*cost) unchanged for all cash prices q>=0.
        hull.append([[(c,x,y) for x,y,c in envelope(opts)[1:]] for opts in groups])
        maxima=[0.]*w
        for j,(i,c,cash,_) in enumerate(indexed):
            maxima[i]=max(maxima[i],float(d["value"][j])-old_base[c]-old_base[-1]*(cash/1000))
        aux=math.fsum(maxima)
        need(abs(aux-b["old_terms_k"])<=8*math.ulp(aux),"legacy residual")
        old_upper+=aux
        books={}
        need(set(b["picks"])=={"free","pooled"},"picks")
        for k in BOOKS:
            picks=a["picks"] if k=="v0" else b["picks"][k]
            need(type(picks) is list and all(type(j) is int and 0<=j<len(indexed) for j in picks)
                 and picks==sorted(set(picks)),"index")
            need(len({indexed[j][0] for j in picks})==len(picks),"duplicate")
            for j in picks:
                _,c,cash,v=indexed[j]
                used[k][c]+=1
                used[k][3]+=cash
                total[k]+=v*S//D
                exact[k]+=v
            allocation=setting["targets"][k]
            vector(allocation)
            prior=settings[idx-1]["targets"][k] if idx else [0]*4
            limit=caps[-1] if k=="free" else caps[idx]
            need(all(max(u,v)<=q<=z for u,v,q,z in zip(prior,used[k],allocation,limit)) and
                 allocation[-1]%50==0,"capacity")
            if k=="v0" or end==n:
                same(allocation,list(caps[idx]),"release")
            excess=[max(0,x-y) for x,y in zip(used[k],caps[idx])]
            if any(excess):
                failures[k].append([end,*excess])
            if not any(excess):
                upper=min(dual.values()) if not failures[k] else min(dual["shared"],dual["v0"])
                need(upper*D>=exact[k]*S,"upper below exact schedule")
            books[k]=dict(contacts=sum(used[k][:3]),used=used[k],ticks=total[k],
                          prefix_ok=not failures[k],lower_vnd=total[k]//S)
        same(used["v0"],a["used"],"first ledger")
        same(books,b["schedules"],"second ledger")
        v0=math.fsum(float(d["value"][j]) for j in a["picks"])
        same(a["objective_k"],v0,"local v0")
        old_value+=v0
        del groups,indexed,d
    old_upper+=math.fsum(x*y for x,y in zip(old_base,(*caps[-1][:3],n*2.5)))
    ref=rows[-1]["v0_float_k"]
    need(abs(old_upper-ref["bound"])<=8*math.ulp(old_upper),"legacy upper")
    bounds={k:ceil_div(dual[k],S) for k in PRICES}
    expected=dict(edges=edges,bounds=bounds,schedules=books,
                  v0_float_k=dict(prices=old_base,objective=old_value,bound=ref["bound"]))
    result=dict(n=n,seed=s,edges=edges,free_violations=failures["free"],bounds=bounds,
                lower={k:r["lower_vnd"] for k,r in books.items()},
                channel_max={k:max(max(row[:3]) for row in q) for k,q in qs.items()})
    for mode in ("prefix","final"):
        prefix=mode=="prefix"
        k=max((k for k in BOOKS if not prefix or not failures[k]),key=total.get)
        lo=total[k]//S
        hi=min(bounds.values()) if prefix else min(bounds["shared"],bounds["v0"])
        expected[mode]=dict(winner=k,lower_vnd=lo,upper_vnd=hi,gap_vnd=hi-lo)
        optimum,info=cash_lp(hull,caps,prefix)
        need(optimum*D>=exact[k],"cash upper below schedule")
        if info["fits_channels"]:
            need(optimum*S<=min(dual.values() if prefix else [dual["shared"],dual["v0"]]),
                 "dual below feasible LP")
        result[mode]=dict(**expected[mode],cash=info)
    same(rows[-1],expected,"final answer")
    result["criterion"]=criterion(expected)
    for field,tight in [("loss",False),("tight_loss",True)]:
        p,f=result["prefix"],result["final"]
        def top(r):
            return min(r["upper_vnd"],r["cash"]["ceil_vnd"]) if tight else r["upper_vnd"]
        result[field]=[max(0,f["lower_vnd"]-top(p)),top(f)-p["lower_vnd"]]
    return result


def verify_projection(reports):
    ref=read((SRC/"projection.json").read_bytes())
    out=[]
    peak=max(r[t]["peak_mib"] for r in reports for t in ("run","check"))
    lp=sorted(r["run"]["lp_s"] for r in reports[3:])[1]
    def metrics(r):
        a,b=r["run"],r["check"]
        return dict(run=a["wall_s"],check=b["wall_s"],both_s=a["wall_s"]+b["wall_s"],
                    cpu_s=a["cpu_s"]+b["cpu_s"],mib=r["bytes"]/2**20)
    # Arithmetic projection only, no generator or solver at these sizes.
    for n in (100000,1000000,10000000):
        blocks=n//10000
        item=dict(n=n,blocks=blocks,records=2*blocks+3,planning_mib=round(peak+(blocks-5)/4,3))
        for k in metrics(reports[0]):
            rates=[metrics(r)[k]/key[1] for key,r in zip(DEV,reports,strict=True)]
            item[k]=[round(n*x,4) for x in (min(rates),sorted(rates[:3])[1],sorted(rates[3:])[1],max(rates))]
        item["both_if_quadratic_lp_s"]=round(item["both_s"][2]+lp*blocks*(blocks-5)/25,3)
        out.append(item)
    same(dict(disclaimer=NOTICE,plans_sha256=PLAN,projected_only=True,rows=out,
              order=["min_rate","median20k","median50k","max_rate"]),ref,"forecast")


def review():
    lock()
    results=[]
    reports=[]
    for key in DEV:
        rows,r=archived(key)
        results.append(scan(rows,key))
        reports.append(r)
    verify_projection(reports)
    lock()
    return dict(disclaimer=NOTICE,manifest=MANIFEST,plan=PLAN,cases=results,unit="VND",
                edges=sum(r["edges"] for r in results),blocks=sum(n//w for s,n,w in DEV),
                files=sum(r["steps"] for r in reports),bytes=sum(r["bytes"] for r in reports))


if __name__=="__main__":
    print(json.dumps(review(),ensure_ascii=False,indent=2))
