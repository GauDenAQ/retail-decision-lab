"""Reprice observed shortages after the experiment, without changing offers."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean
import time

from .. import NOTICE, SEEDS
from ..study import HERE, describe, clean, lf, sha, source, threadpool_info, threadpool_limits
from ..dates import levels, p, prepare, require, signature, target
from ..menu.review import near
import numpy as np
from scipy.special import ndtr, ndtri
import psutil


DIR = Path(__file__).resolve().parent
BP = (0,25,100,250,500)
METHODS = ("bucket","dated","bucket20","dated20")
SCOPE = "3514f91fbe11308f8cb4920c54380ad7b25a60fa491e06d90425d3624a6d388c"


def panel():
    require(sha(lf(DIR/"SCOPE.md"))==SCOPE, "Bridge scope")
    anchor = json.loads(lf(HERE/"summary.json"))
    fixed = lf(HERE/"development.jsonl")
    loose = lf(HERE/"menu/development.jsonl")
    menu = json.loads(lf(HERE/"menu/summary.json"))
    require(source()==anchor["source_sha256_lf"]==menu["main_sha256_lf"]
            and sha(fixed)==anchor["files"]["development.jsonl"]
            and sha(loose)==menu["development_sha256_lf"], "Recheck previous evidence")
    old = [json.loads(x) for x in fixed.splitlines()]
    new = [json.loads(x) for x in loose.splitlines()]
    for series in (old,new):
        require([x["seed"] for x in series]==list(SEEDS), "Development cohort")
    return old,new,dict(fixed=sha(fixed),full=sha(loose))


def exposures(q,due,f,rows):
    """Amount-days, using separate normal quantile and CDF implementations."""
    total = int(q.cents.sum())/100
    need = target(total,(1,12,24)).sum(axis=0)
    t = np.arange(len(need))
    demand = total*(.018*((1<=t)&(t<92))+.030*((12<=t)&(t<194))+.022*((24<=t)&(t<389)))
    near(need,demand,"Principal obligations")
    # Event scan, one row per selected group.
    normal = np.sqrt(.08)*f.common[:,None] + np.sqrt(.92)*f.individual
    normal = np.concatenate((normal,-normal))
    u = ndtr(normal)
    supply = np.zeros((len(u),len(need)))
    b = np.zeros(len(q.group))
    elapsed = np.zeros_like(q.group)
    slope = np.zeros(len(b))
    for row in rows:
        group = row["group"]
        tenure = (3,6,12).index(row["months"])
        pick = q.group==group
        require(pick.any() and not b[pick].any() and row["bp"] in (10,20,30), "Offer")
        b[pick] = row["bp"]
        slope[pick] = row["bp"]*(1.12,1.,.82)[tenure]
        elapsed[pick] = q.days[pick,tenure]
        base = f.base[pick]
        adjusted = base-(1-base)*np.expm1(-slope[pick]*f.slope[pick])
        old = (u[:,pick]<base) | (base==1)
        new = (u[:,pick]<adjusted) | (adjusted==1)
        net = (q.cents[pick]-np.minimum(q.balance[pick],.21*q.cents[pick]))/100
        supply += levels((new & ~old)*net, due[pick], due[pick]+elapsed[pick])
    gap = np.maximum(need-supply-.02*total, 0.)
    # Individual contributions summed on a dense calendar, with independent CDF inversion.
    cut = ndtri(1-(1-f.base)*np.exp(-slope*f.slope))
    induced = ((ndtri(f.base)<=normal) & (normal<cut) & (b>0))
    outside = q.cents/100 - np.minimum(q.balance/100,.21*(q.cents/100))
    present = (due[:,None] <= t) & (t < (due+elapsed)[:,None])
    live = (induced*outside) @ present
    dense = np.maximum(demand-live-.02*total,0.)
    near(dense,gap,"Disagreement on daily shortage")
    peak = gap.max(axis=1)
    days = (gap>1e-6).sum(axis=1)
    area = gap.sum(axis=1)
    require(np.all(area <= days*peak+1e-3) and np.all(peak<=area+1e-6), "Shortage units")
    return dict(shortage_k_days=float(area.mean()),gap_k=float(peak.mean()),
                days_short=float(days.mean()),breach_rate=float((peak>1e-6).mean()))


def one(old,new):
    ids,q,due,truth = prepare(old["seed"])
    require(signature(ids,q,due)==old["input_sha256"]==new["input_sha256"], "Different profiles")
    offers = {k:new["plans"][k]["rows"] for k in METHODS[:2]}
    offers.update({k+"20":old["decisions"][k]["rows"] for k in METHODS[:2]})
    f = p.future(truth,ids,q)
    keep = exposures(q,due,f,[])
    near(keep["gap_k"],old["scenarios"]["base"]["keep"]["gap_k"],"Keep")
    estimates = {}
    for method in METHODS:
        fields = exposures(q,due,f,offers[method])
        for key in ("gap_k","days_short","breach_rate"):
            near(fields[key],new["base"][method][key],"Base "+method+" "+key)
        estimates[method] = dict(score_k=new["base"][method]["score_k"], **fields)
    return dict(seed=old["seed"], methods=estimates, keep_k_days=keep["shortage_k_days"],
                notice=NOTICE)


def crossing(value,shortage):
    require(math.isfinite(value) and math.isfinite(shortage), "Finite inputs")
    if shortage==0:
        return None
    answer = value*3650000/shortage
    return answer if answer>=0 else None


def analyze(data,first,second):
    values, excess = [], []
    levels_bp = {str(b):[] for b in BP}
    for k in data:
        a,b = k["methods"][first],k["methods"][second]
        v = a["score_k"]-b["score_k"]
        s = a["shortage_k_days"]-b["shortage_k_days"]
        values.append(v)
        excess.append(s)
        for r in BP:
            def against_keep(result):
                return result["score_k"]+(k["keep_k_days"]-result["shortage_k_days"])*r/3650000

            gain = against_keep(a)-against_keep(b)
            near(gain,v-s*r/3650000,"Common comparator")
            levels_bp[str(r)].append(gain)

    cutoff = crossing(mean(values),mean(excess))
    if cutoff is not None:
        near(mean(values)-cutoff*mean(excess)/3650000,0.,"Root")
    sensitivity = [crossing(sum(values)-v,sum(excess)-s) for v,s in zip(values,excess)]
    finite = [x for x in sensitivity if x is not None]
    return dict(marginal_k_per_bp=-mean(excess)/3650000, short_k_days=describe(excess),
                break_even_bp=cutoff, omitted_one_no_root=len(data)-len(finite),
                omitted_one_range_bp=[min(finite),max(finite)] if finite else None,
                effect_k={k:describe(v) for k,v in levels_bp.items()})


def run(write=False):
    fixed,full,origin = panel()
    data = [one(a,b) for a,b in zip(fixed,full)]
    pair = {label:analyze(data,"dated"+suffix,"bucket"+suffix)
            for label,suffix in (("full",""),("fixed","20"))}
    report = clean(dict(notice=NOTICE, phase="exploratory development base", paired=pair,
                        source_sha256_lf=p.digest({k.name:sha(lf(k)) for k in DIR.glob("*.py")}),
                        inputs_sha256_lf=origin,scope_sha256_lf=SCOPE,
                        mean_shortage_k_days={k:mean(v["methods"][k]["shortage_k_days"]
                                              for v in data) for k in METHODS},
                        rows=data))
    output = DIR/"development.json"
    raw = (json.dumps(report,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()
    if write:
        with output.open("xb") as file:
            file.write(raw)
    require(raw==lf(output),"Bridge replay differs")
    for k,v in pair.items():
        print(k,"marginal k per bp",v["marginal_k_per_bp"],"crossing bp",v["break_even_bp"])


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("action",choices=("write","check"))
    args = parser.parse_args()
    wall,cpu = time.perf_counter(),time.process_time()
    print(NOTICE)
    with threadpool_limits(limits=1):
        counts = [x["num_threads"] for x in threadpool_info()]
        require(counts and all(t==1 for t in counts),"Nested threads")
        run(args.action=="write")
    print(dict(wall_s=round(time.perf_counter()-wall,3),cpu_s=round(time.process_time()-cpu,3),
               numerical_threads=counts,
               peak_wset_mib=round(getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20,2)))


if __name__=="__main__":
    main()

