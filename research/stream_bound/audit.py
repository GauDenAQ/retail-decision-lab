"""Check the certificates by an independent scalar scan, without solving or scoring."""
from fractions import Fraction
import json
import math

from projects.P01 import stream
from . import (NOTICE,SCHEMA,VERSION,SCALE,SCHEDULES,PRICES,KEYS,config,require)


def read(text):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj)==len(pairs),"duplicate key")
        return obj
    def reject(s):
        raise ValueError(s)
    return json.loads(text,object_pairs_hook=unique,parse_constant=reject)


def same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def cap(t):
    return [t*k//100 for k in (6,15,22)]+[2500*t]


def array(x):
    return type(x) is list and len(x)==4 and all(type(v) is int and v>=0 for v in x)


def inspect_edges(d,points,old,picks):
    """All offers for every price vector. No top-k or incumbent filtering."""
    size = d["n"]
    high = {k:[0]*size for k in PRICES}
    old_terms = [0.]*size
    selected = {}
    for name in SCHEDULES:
        ix = picks[name]
        require(type(ix) is list and all(type(j) is int and 0<=j<len(d["id"]) for j in ix)
                and ix==sorted(set(ix)),"offer list")
        for j in ix:
            selected[j] = None
    for j,(i,c,v,cost) in enumerate(zip(d["id"],d["channel"],d["value"],d["cost"],strict=True)):
        i,c,v,cost = int(i),int(c),float(v),float(cost)
        require(0<=i<size and 0<=c<3 and d["eligible"][j] and math.isfinite(v)
                and math.isfinite(cost) and cost>=0,"bad offer")
        cash = round(1000*cost)
        require(cash%50==0 and cash/1000==cost,"cost grid")
        # For values near a decimal boundary use the exact received binary64, never its repr.
        num,den = v.as_integer_ratio()
        value = num*(10**9)
        upper = (value+den-1)//den
        for k in PRICES:
            p = points[k]
            high[k][i] = max(high[k][i],upper-p[c]-p[3]*cash)
        old_terms[i] = max(old_terms[i],v-old[c]-old[3]*cost)
        if j in selected:
            prod = int(d["product"][j])
            family = prod%6
            spend = float(d["spend"][i])-(4000. if family==2 else 0.)
            tier = int(spend/(spend+6200)*len(range(family,50,6)))
            require(d["consent"][i] and int(d["recent"][i])<2 and 0<=prod<50
                    and prod//6==tier and int(d["day"][j]) in d["days"],"eligibility")
            selected[j] = (i,c,cash,value//den,v)
    return {k:sum(v) for k,v in high.items()},math.fsum(old_terms),selected


def validate(rec):
    require(set(rec)==set("schema disclaimer seed n block products scale blocks schedules bounds "
                          "prefix final v0_float_k source_sha256".split()),"record fields")
    seed,n,block = rec["seed"],rec["n"],rec["block"]
    config(seed,n,block)
    require(rec["schema"]==SCHEMA and rec["disclaimer"]==NOTICE and same(rec["products"],50)
            and same(rec["scale"],SCALE) and rec["source_sha256"]==VERSION==stream._version(),"header")
    ref = rec["v0_float_k"]
    require(set(ref)=={"objective","bound","prices"},"original fields")
    raw = ref["prices"]
    require(type(raw) is list and len(raw)==4 and all(type(x) is float and math.isfinite(x)
            and x>=0 for x in raw),"v0 prices")
    v0 = [math.ceil(Fraction(x)*k) for x,k in zip(raw,[10**9]*3+[10**6])]
    total = {k:0 for k in PRICES}
    prev = None
    prev_target = dict.fromkeys(SCHEDULES,[0]*4)
    usage = {k:[0]*4 for k in SCHEDULES}
    score = dict.fromkeys(SCHEDULES,0)
    prefix = dict.fromkeys(SCHEDULES,True)
    old_terms = old_score = 0.
    require(type(rec["blocks"]) is list and len(rec["blocks"])==(n+block-1)//block,"block count")
    for start,item in zip(range(0,n,block),rec["blocks"],strict=True):
        end = min(n,start+block)
        require(set(item)==set("start size edges prices terms picks targets".split())
                and same(item["start"],start) and same(item["size"],end-start),"block order")
        pp,targets,picks = item["prices"],item["targets"],item["picks"]
        require(set(pp)==set(PRICES) and set(targets)==set(picks)==set(SCHEDULES)
                and all(array(t) for t in [*pp.values(),*targets.values()]),"plans")
        require(pp["v0"]==v0 and targets["v0"]==cap(end),"v0 identity")
        if prev is not None:
            require(pp["shared"]==prev["shared"] and all(x<=y for x,y in zip(
                pp["nested"],prev["nested"])),"common/nested price")
        prev = pp
        d = stream.build_block(start,end-start,seed,50)[0]
        require(same(item["edges"],len(d["id"])),"edge count")
        terms,old,selected = inspect_edges(d,pp,raw,picks)
        del d
        require(same(terms,item["terms"]),"dual residual")
        old_terms += old
        old_score += math.fsum(selected[j][-1] for j in picks["v0"])
        for k in PRICES:
            total[k] += terms[k]+sum((a-b)*p for a,b,p in zip(cap(end),cap(start),pp[k]))
        for k in SCHEDULES:
            used = usage[k]
            active = set()
            for j in picks[k]:
                i,c,cash,ticks,_ = selected[j]
                require(i not in active,"duplicate customer")
                active.add(i)
                used[c] += 1
                used[3] += cash
                score[k] += ticks
            target = targets[k]
            require(all(max(lo,x)<=a<=hi for lo,x,a,hi in zip(
                    prev_target[k],used,target,cap(n if k=="free" else end)))
                    and target[-1]%50==0 and (end<n or target==cap(n)),"resource ledger")
            prev_target[k] = target
            prefix[k] &= all(x<=y for x,y in zip(used,cap(end)))
    legacy = old_terms+math.fsum(x*y for x,y in zip(raw,cap(n)[:3]+[2.5*n]))
    for name,a in (("objective",old_score),("bound",legacy)):
        require(type(ref[name]) is float and abs(a-ref[name])<=1e-7,"original objective/bound")
    books = {k:dict(used=usage[k],contacts=sum(usage[k][:3]),ticks=score[k],
                    lower_vnd=score[k]//SCALE,prefix_ok=prefix[k]) for k in SCHEDULES}
    bounds = {k:(t+SCALE-1)//SCALE for k,t in total.items()}
    require(same(books,rec["schedules"]) and same(bounds,rec["bounds"]),"computed totals")
    for problem in ("prefix","final"):
        allowed = [k for k in SCHEDULES if problem=="final" or prefix[k]]
        winner = max(allowed,key=score.get)
        lower = score[winner]//SCALE
        keys = PRICES if problem=="prefix" else PRICES[:2]
        upper = min(bounds[k] for k in keys)
        require(all(total[k]>=score[winner] for k in keys),"bound below feasible")
        require(same(rec[problem],dict(winner=winner,lower_vnd=lower,
                                      upper_vnd=upper,gap_vnd=upper-lower)),"wrong gap")
    return True


def audit(record):
    try:
        validate(record)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError) as exc:
        return [str(exc)]
    return []


def verify(path,replay=False):
    with path.open(encoding="utf8") as source:
        for key,line in zip(KEYS,source,strict=True):
            rec = read(line)
            require((rec["seed"],rec["n"],rec["block"])==key,"case order")
            validate(rec)
            if replay:
                from .trial import run
                require(same(rec,run(*key)),"policy replay differs")
            yield rec
