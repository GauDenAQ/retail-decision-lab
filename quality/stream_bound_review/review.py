"""Read-only proof verification with optional replay of upstream P01 v0."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time

from . import HERE, ROOT, AUTHOR, NOTICE, D, S, cap, ceil_div, need
from .cash import cash_lp

sys.path.insert(0,str(ROOT/"src"))
import numpy as np
from threadpoolctl import threadpool_limits
from projects.P01 import stream
from retail_lab.world import make_world

MANIFEST = "ad3baa87ed2a884cafdcc0e1b10a1ed7002ec3034c1a9378229e0c4bf21353d6"
SOURCE = "257bcb90a29ee625648f76ef0ca69aca11032b94abbf869afd21d7179932c65f"
CASES = [(s,n,b) for n,b in ((1000,250),(5000,1000),(10000,1000)) for s in (17,42,59)]
BOOKS = ("v0","pooled","free")
PRICES = ("v0","shared","nested")


def pinned():
    raw = (AUTHOR/"SHA256SUMS").read_bytes().replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==MANIFEST, "reviewed author version changed")
    for line in raw.decode().splitlines():
        h,path = line.split("  ")
        need(sha256((AUTHOR/path).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==h,path)
    need(stream._version()==SOURCE, "P01 version")


def read(line):
    def pairs(xs):
        need(len(dict(xs))==len(xs),"duplicate JSON key")
        return dict(xs)
    def number(x):
        f = float(x)
        need(math.isfinite(f),"nonfinite")
        return f
    return json.loads(line,object_pairs_hook=pairs,parse_constant=number,parse_float=number)


def same(a,b,label):
    def dump(v):
        return json.dumps(v,sort_keys=True,allow_nan=False)
    need(dump(a)==dump(b),label)


def scaled(v):
    # Exact power-of-two lift, then multiply by 1000 in Python integers.
    x = math.ldexp(float(v),100)
    need(math.isfinite(x) and x.is_integer(),"value outside exact reviewer grid")
    return int(x)*1000


def observed(start,size,seed):
    """Regenerate only the public inputs of P01. Reconstruct the expected offer key set."""
    need(0<=start<start+size<=10000 and size<=1000 and seed in (17,42,59),"scope")
    d = stream.build_block(start,size,seed,50)[0]
    a,b = np.random.SeedSequence([seed,start//1000,303]).generate_state(2)
    pop = make_world(1000,int(a)+(int(b)<<32))[0]
    off = start%1000
    need(off+size<=1000 and d["offset"]==start and d["n"]==size and d["products"]==50,"cohort")
    expected = set()
    for i in range(size):
        t = i+off
        if not pop["consent"][t] or pop["recent"][t]>=2:
            continue
        act,digital,spend = (float(pop[k][t]) for k in ("activity","digital","spend"))
        for f,fit in enumerate((digital>.30,act<.68,spend>=4000,pop["balance"][t]>=8000,
                                act>.40,pop["income"][t]>13000)):
            if not fit:
                continue
            effective = spend - 4000*(f==2)
            product = f+6*int(effective/(effective+6200)*(9 if f<2 else 8))
            for ch,ok in enumerate((act>.12,True,digital>=.35)):
                if ok:
                    expected.update((i,product,ch,day) for day in (2,29))
    keys = list(zip(*(d[k].tolist() for k in ("id","product","channel","day")),strict=True))
    need(len(keys)==len(expected) and expected==set(keys),"eligible multiset")
    need(d["eligible"].dtype.kind=="b" and d["eligible"].all(),"prefilter")
    i,c,p = (d[k] for k in ("id","channel","product"))
    need(np.all(d["consent"][i] & (d["recent"][i]<2)),"consent or recent")
    gross = (d["response"]-d["base"])*d["margin"][p]
    fees = np.array([5.,.9,.15])[c]
    gift = d["gift"][p]
    net = gross-fees-d["response"]*gift-np.maximum(gross,0)*(.12+d["risk"][i])
    need(np.array_equal(net,d["value"]),"net prediction")
    need(np.array_equal(np.rint((gift+fees)*1000)/1000,d["cost"]),"commitment")
    return d


def block_rows(d):
    groups = [[] for _ in range(d["n"])]
    indexed = []
    for i,c,raw,value in zip(*(d[k].tolist() for k in ("id","channel","cost","value")),strict=True):
        cash = round(raw*1000)
        need(cash>0 and cash%50==0 and cash/1000==raw,"currency")
        entry = (c,cash,scaled(value))
        groups[i].append(entry)
        indexed.append((i,*entry))
    return groups,indexed


def inspect_prices(rows,name):
    result = [r["prices"][name] for r in rows]
    for p in result:
        need(type(p) is list and len(p)==4 and all(type(x) is int and x>=0 for x in p),"prices")
    for x,y in zip(result,result[1:]):
        need(x==y if name!="nested" else all(a>=b for a,b in zip(x,y)),"price order")
    return result


def surplus(groups,point):
    # Max before directed rounding. Subtracting integer prices commutes with ceiling.
    ticks = 0
    for opts in groups:
        z = max([0]+[v*S-D*(point[ch]+cash*point[3]) for ch,cash,v in opts])
        ticks += ceil_div(z,D)
    return ticks


def quota_value(q,caps):
    # Value of prefix multipliers at cumulative limits, no release arithmetic.
    return sum((p-r)*limit for x,y,c in zip(q,q[1:]+[[0]*4],caps,strict=True)
               for p,r,limit in zip(x,y,c,strict=True))


def subtract(x,y):
    return [a-b for a,b in zip(x,y,strict=True)]


def old_solution(d,available):
    policy = stream.model.solve(dict(d,budget=available[3]/1000,capacities=available[:3]),
                                {"milp_edges":0,"seconds":25.,"dual_steps":25})
    need(policy["status"]=="FEASIBLE" and policy["method"]=="dual_repair","v0 solver status")
    return sorted(item["offer"] for item in policy["rows"]),policy["prices"]


def verify_case(rec,key,*,replay=True,relax=True):
    seed,n,block = key
    need(key in CASES,"not public development")
    header = dict(seed=seed,n=n,block=block,schema="P01-bound-v1",products=50,
                  source_sha256=SOURCE,disclaimer=NOTICE,scale=S)
    payload = {"blocks","bounds","schedules","prefix","final","v0_float_k"}
    need(type(rec) is dict and set(rec)==set(header)|payload,"fields")
    same({k:rec[k] for k in header},header,"identity")
    rows = rec["blocks"]
    need(type(rows) is list and len(rows)==n//block,"blocks")
    for row in rows:
        need(set(row)==set("start size edges prices terms picks targets".split()),"block keys")
        need(set(row["prices"])==set(PRICES) and
             set(row["targets"])==set(row["picks"])==set(BOOKS),"labels")
    qs = {k:inspect_prices(rows,k) for k in PRICES}
    raw = rec["v0_float_k"]["prices"]
    need(len(raw)==4 and all(type(x) is float and math.isfinite(x) and x>=0 for x in raw),"old prices")
    same(qs["v0"][0],[math.ceil(Fraction(v)*u) for v,u in zip(raw,(10**9,)*3+(S,))],"quantization")
    caps = [cap(start+block) for start in range(0,n,block)]
    used = {k:[0]*4 for k in BOOKS}
    floors = Counter()
    exact = Counter()
    residual = Counter()
    failures = {k:[] for k in BOOKS}
    legacy_bound = legacy_value = 0.
    all_groups = []
    edges = 0
    for b,row in enumerate(rows):
        start = b*block
        d = observed(start,block,seed)
        groups,indexed = block_rows(d)
        if relax:
            all_groups.append(groups)
        same([row[k] for k in ("start","size","edges")],[start,block,len(indexed)],"shape")
        edges += len(indexed)
        if replay:
            ix,price = old_solution(d,subtract(caps[b],used["v0"]))
            same(row["picks"]["v0"],ix,"v0 replay actions")
            if b==0:
                same(raw,price,"v0 replay price")
        legacy_value += math.fsum(float(d["value"][j]) for j in row["picks"]["v0"])
        maxima = [0.]*block
        for j,(i,c,cash,_) in enumerate(indexed):
            maxima[i] = max(maxima[i],float(d["value"][j])-raw[c]-raw[3]*(cash/1000))
        legacy_bound += float(np.array(maxima).sum())
        terms = {k:surplus(groups,q[b]) for k,q in qs.items()}
        same(terms,row["terms"],"residual")
        residual.update(terms)
        upto = {k:residual[k]+quota_value(q[:b+1],caps[:b+1]) for k,q in qs.items()}
        for k in BOOKS:
            picks = row["picks"][k]
            need(type(picks) is list and all(type(j) is int and 0<=j<len(indexed) for j in picks)
                 and sorted(set(picks))==picks,"offer index")
            need(len({indexed[j][0] for j in picks})==len(picks),"multiple picks")
            for j in picks:
                _,ch,cash,v = indexed[j]
                used[k][ch]+=1
                used[k][3]+=cash
                floors[k]+=v*S//D
                exact[k]+=v
            target = row["targets"][k]
            last = rows[b-1]["targets"][k] if b else [0]*4
            maxvec = caps[-1] if k=="free" else caps[b]
            need(type(target) is list and len(target)==4 and target[3]%50==0 and
                 all(type(t) is int and max(u,z)<=t<=c for u,z,t,c in zip(used[k],last,target,maxvec)),
                 "target")
            if k=="v0" or b==len(rows)-1:
                same(target,list(caps[b]),"target equality")
            if min(subtract(caps[b],used[k]))<0:
                failures[k].append(start+block)
            if not failures[k]:
                need(exact[k]*S<=D*min(upto.values()),"prefix upper below exact value")
            if min(subtract(caps[b],used[k]))>=0:
                need(exact[k]*S<=D*min(upto["shared"],upto["v0"]),"terminal upper below exact value")
    legacy_bound += math.fsum(x*y for x,y in zip(raw,(*caps[-1][:3],caps[-1][3]/1000)))
    same(rec["v0_float_k"],dict(prices=raw,objective=legacy_value,bound=legacy_bound),"v0 floating totals")
    schedules = {k:dict(used=used[k],ticks=floors[k],lower_vnd=floors[k]//S,
                        prefix_ok=not failures[k],contacts=sum(used[k][:3])) for k in BOOKS}
    same(schedules,rec["schedules"],"schedule totals")
    bounds = {k:ceil_div(t,S) for k,t in upto.items()}
    same(bounds,rec["bounds"],"upper")
    out = dict(n=n,seed=seed,block=block,edges=edges,free_prefix_fail_at=failures["free"],
               gap_v0=bounds["v0"]-floors["v0"]//S,
               channel_positive={k:sum(any(v[:3]) for v in qs[k]) for k in PRICES},
               gain_pooled=floors["pooled"]//S-floors["v0"]//S,
               gain_free=floors["free"]//S-floors["v0"]//S,
               shared_reduction=bounds["v0"]-bounds["shared"],
               nested_reduction=bounds["v0"]-bounds["nested"])
    for mode in ("prefix","final"):
        prefix = mode=="prefix"
        winner = max((k for k in BOOKS if not prefix or not failures[k]),key=floors.get)
        lower = floors[winner]//S
        upper = min(bounds[k] for k in PRICES if prefix or k!="nested")
        summary = dict(winner=winner,lower_vnd=lower,upper_vnd=upper,gap_vnd=upper-lower)
        same(rec[mode],summary,"wrong winner or interval")
        out[mode] = summary.copy()
        if relax:
            optimum,info = cash_lp(all_groups,caps,prefix)
            need(optimum*D>=exact[winner],"relaxation below schedule")
            if info["fits_channels"]:
                need(optimum<=upper,"upper below feasible fractional policy")
            out[mode]["cash_lp"] = info
    lo,hi = rec["prefix"],rec["final"]
    out["loss"] = [max(0,hi["lower_vnd"]-lo["upper_vnd"]),hi["upper_vnd"]-lo["lower_vnd"]]
    return out


def report(replay=True):
    pinned()
    with threadpool_limits(1):
        lines = (AUTHOR/"development.jsonl").read_text(encoding="utf8").splitlines()
        cases = [verify_case(read(line),key,replay=replay) for line,key in zip(lines,CASES,strict=True)]
    pinned()
    blocks = sum(n//b for _,n,b in CASES)
    result = dict(disclaimer=NOTICE,manifest_sha256_lf=MANIFEST,p01=SOURCE,unit="VND",
                  blocks=blocks,
                  edges=sum(x["edges"] for x in cases),cases=cases)
    need(result["edges"]==854716 and blocks==57,"size")
    if replay:
        result["v0_status"]={"FEASIBLE":blocks}
    return result


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--check",action="store_true",help="Compare to independent snapshot")
    ap.add_argument("--proof-only",action="store_true",help="No upstream or candidate solve")
    args = ap.parse_args()
    start = time.perf_counter()
    cpu = time.process_time()
    result = report(replay=not args.proof_only)
    if args.check:
        expected = read((HERE/"results.json").read_text(encoding="utf8"))
        if args.proof_only:
            expected.pop("v0_status")
        same(expected,result,"snapshot mismatch")
        print(NOTICE)
        print("OK",len(result["cases"]),result["blocks"],result["edges"])
    else:
        print(json.dumps(result,indent=2,allow_nan=False,ensure_ascii=False))
    print(f"Wall {time.perf_counter()-start:.3f}s CPU {time.process_time()-cpu:.3f}s", file=sys.stderr)
    try:
        import psutil
        peak = psutil.Process().memory_info().peak_wset
    except (ImportError,AttributeError):
        pass
    else:
        print(f"Peak {peak/2**20:.2f} MiB",file=sys.stderr)


if __name__=="__main__":
    main()
