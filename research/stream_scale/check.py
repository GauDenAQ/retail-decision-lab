"""Read a complete certificate or a prefix. Only regenerate the observed offers."""
import math
from fractions import Fraction

from research.stream_bound import PRICES,SCHEDULES
from research.stream_bound.audit import inspect_edges,cap,array
from .guard import fingerprint
from . import SCALE,require,stream
from .journal import same,validate_plan


def price_shape(pp):
    return (set(pp)==set(PRICES) and all(array(p) and max(p[:3])<=10**15 and p[-1]<=10**10
                                        for p in pp.values()))


def validate_master(j,settings,base):
    require(type(settings) is list and len(settings)==j.count,"LP blocks")
    origin = [math.ceil(Fraction(x)*u) for x,u in zip(base,[10**9]*3+[10**6])]
    previous = None
    for i,r in enumerate(settings,1):
        end = i*j.p["block"]
        require(set(r)=={"prices","targets"},"LP schema")
        pp,targets = r["prices"],r["targets"]
        require(price_shape(pp) and pp["v0"]==origin and set(targets)==set(SCHEDULES)
                and targets["v0"]==cap(end),"LP prices or targets")
        if previous:
            last = previous["prices"]
            require(pp["shared"]==last["shared"] and all(a<=b for a,b in
                    zip(pp["nested"],last["nested"])),"changing or increasing prices")
        for key,target in targets.items():
            limit = cap(j.p["n"] if key=="free" else end)
            prior = previous["targets"][key] if previous else [0]*4
            require(array(target) and all(x<=y<=z for x,y,z in zip(prior,target,limit))
                    and target[-1]%50==0 and (i<j.count or target==limit),"LP allocation")
        previous = r


def check_first(row,start,size):
    require(set(row)==set("start size edges fingerprint used picks raw objective_k columns".split())
            and same(row["start"],start) and same(row["size"],size) and array(row["used"]),
            "first record")
    require(type(row["raw"]) is list and len(row["raw"])==4 and
            all(type(x) is float and 0<=x<=1e6 for x in row["raw"][:3])
            and type(row["raw"][3]) is float and 0<=row["raw"][3]<=1e4,"original prices")
    require(type(row["columns"]) is list and 1<=len(row["columns"])<=42 and
            same(row["columns"][0],[[0]*4,0.]),"LP column count")
    for usage,v in row["columns"]:
        require(array(usage) and sum(usage[:3])<=size and usage[-1]<=size*10**6
                and usage[-1]%50==0 and type(v) is float and 0<=v<=size*10000,"LP column")


def close(a,b):
    require(type(a) is float and math.isfinite(a) and abs(a-b)<=8*math.ulp(b),"v0 float reference")


def charge(book,ix,selected,target,end):
    used = book["used"]
    active = set()
    for j in ix:
        i,c,money,ticks,_ = selected[j]
        require(i not in active,"duplicate recipient")
        active.add(i)
        used[c] += 1
        used[3] += money
        book["ticks"] += ticks
    require(all(a<=b for a,b in zip(used,target)),"target overrun")
    book["prefix_ok"] &= all(a<=b for a,b in zip(used,cap(end)))
    book["contacts"] = sum(used[:3])
    book["lower_vnd"] = book["ticks"]//SCALE


def verify(j,partial=False):
    validate_plan(j.p,j.pin)
    require(partial or j.complete,"incomplete")
    last = len(j.heads)-1
    if last<1:
        return None
    width,n = j.p["block"],j.p["n"]
    base = j.get(1)["raw"]
    settings = j.get(j.count+1) if last>j.count else None
    if settings is not None:
        validate_master(j,settings,base)
    books = {k:dict(used=[0]*4,ticks=0,contacts=0,prefix_ok=True) for k in SCHEDULES}
    sums = dict.fromkeys(PRICES,0)
    edges = 0
    old_obj = old_terms = 0.
    for i in range(1,min(j.count,last)+1):
        j.meter.guard(j.p,j.size)
        start,end = (i-1)*width,i*width
        a = j.get(i)
        check_first(a,start,width)
        t = i+j.count+1
        b = j.get(t) if t<=last else None
        picks = {"v0":a["picks"],"pooled":[],"free":[]}
        if b is not None:
            require(set(b)==set("start size edges picks terms total_ticks schedules old_terms_k".split())
                    and set(b["picks"])=={"pooled","free"} and
                    all(same(a[k],b[k]) for k in ("start","size","edges")),"second record")
            picks.update(b["picks"])
        d = stream.build_block(start,width,j.p["seed"],50)[0]
        require(fingerprint(d)==a["fingerprint"] and same(a["edges"],len(d["id"])),"offers")
        require(all(len(x)<=width for x in picks.values()),"too many picks")
        edges += len(d["id"])
        points = settings[i-1]["prices"] if settings else dict.fromkeys(PRICES,[0]*4)
        residuals,old,selected = inspect_edges(d,points,base,picks)
        del d
        value = math.fsum(selected[idx][-1] for idx in picks["v0"])
        require(same(a["objective_k"],value),"objective")
        old_obj += value
        old_terms += old
        charge(books["v0"],picks["v0"],selected,cap(end),end)
        require(books["v0"]["used"]==a["used"],"v0 resources")
        if b is not None:
            close(b["old_terms_k"],old)
            for k in ("pooled","free"):
                charge(books[k],picks[k],selected,settings[i-1]["targets"][k],end)
            for k,price in points.items():
                sums[k] += residuals[k]+sum(p*(u-l) for p,u,l in zip(price,cap(end),cap(start)))
            require(same(residuals,b["terms"]) and same(sums,b["total_ticks"]),"dual ledger")
            require(same(books,b["schedules"]),"primal ledger")
        del selected
    j.meter.guard(j.p,j.size)
    if not j.complete:
        return None
    bounds = {k:(v+SCALE-1)//SCALE for k,v in sums.items()}
    def result(prefix):
        keys = PRICES if prefix else PRICES[:2]
        best = max((k for k in SCHEDULES if not prefix or books[k]["prefix_ok"]),
                   key=lambda k:books[k]["ticks"])
        require(all(sums[k]>=books[best]["ticks"] for k in keys),"invalid bound")
        lo = books[best]["lower_vnd"]
        hi = min(bounds[k] for k in keys)
        return dict(winner=best,lower_vnd=lo,upper_vnd=hi,gap_vnd=hi-lo)
    answer = j.get(last)
    ref = answer["v0_float_k"]
    require(set(ref)=={"prices","objective","bound"} and same(base,ref["prices"]),"old prices")
    require(same(ref["objective"],old_obj),"v0 objective")
    close(ref["bound"],old_terms+math.fsum(x*y for x,y in zip(base,cap(n)[:3]+[2.5*n])))
    expected = dict(edges=edges,schedules=books,bounds=bounds,prefix=result(True),
                    final=result(False),v0_float_k=ref)
    require(same(answer,expected),"summary")
    return expected
