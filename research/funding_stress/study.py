"""Development batch and read-only replay. No external seeds or confirmation mode."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
from statistics import mean, median, quantiles, stdev
import time

for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS","BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import psutil
from scipy.stats import t
from threadpoolctl import threadpool_info, threadpool_limits

from . import METHODS, NOTICE, SCENES, SEEDS
from .dates import p, prepare, require, rows, signature
from . import objective, search, oracle, settle, ledger_review

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
PROTOCOL = "25a660df5e9730bd74e8ac2014cfc9b376441385ea887cf00d3c2dff03fc0bbe"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def lf(path):
    return path.read_bytes().replace(b"\r\n",b"\n")


def source():
    files = [HERE / "PROTOCOL.md", *HERE.glob("*.py")]
    files.extend(BASE / k for k in (
        "lab.py","requirements.lock","projects/P03/funding.py","src/retail_lab/world.py",
        "pilots/deposits/cash.py","pilots/deposits/planner.py","pilots/deposits/population.py"))
    paths = {v.relative_to(BASE).as_posix():sha(lf(v)) for v in sorted(files)}
    require(paths["research/funding_stress/PROTOCOL.md"] == PROTOCOL, "Protocol differs")
    return sha(json.dumps(paths,sort_keys=True).encode())


def clean(x):
    if isinstance(x,dict):
        return {k:clean(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):
        return [clean(v) for v in x]
    if isinstance(x,float):
        require(math.isfinite(x),"Nonfinite metric")
        return round(float(x),8)
    return x


def decide(q,due):
    obj = objective.build(q,due)
    count,top = search.solve(obj)
    policies = search.plans(obj,top)
    bounds = oracle.certify(q,obj,count,top)
    residual = oracle.inspect(q,due,obj,policies,top)
    return obj,policies,dict(valid=count,bounds_k=bounds,max_abs_error_k=residual)


def one(seed):
    ids,q,due,truth=prepare(seed)
    key = signature(ids,q,due)
    obj,policies,proof = decide(q,due)
    require(key==signature(ids,q,due),"Modified population")
    decision = {m:dict(masks=v, rows=rows(v), forecast_k=obj.values(v))
                for m,v in policies.items()}
    decision = clean(decision)
    frozen = p.digest(decision)
    future = p.future(truth,ids,q)
    scenarios, reset = settle.evaluate(q,due,future,policies,obj)
    ledger_review.verify_seed(q,due,future,policies,scenarios,reset)
    require(key==signature(ids,q,due) and frozen==p.digest(decision),"Decision changed")
    return dict(seed=seed,n=p.N,eligible=len(ids),total_k=int(q.cents.sum())/p.CENT,
                input_sha256=key,decision_sha256=frozen,certificate=proof,decisions=decision,
                scenarios=scenarios,base_organic_6m=reset,notice=NOTICE)


def describe(x):
    n=len(x)
    require(n==len(SEEDS) and np.isfinite(x).all(),"Sample")
    avg = mean(x)
    sd = stdev(x)
    margin = float(t.ppf(.975,n-1))*sd/math.sqrt(n)
    return dict(n=n,mean=avg,sd=sd,p10=quantiles(x,n=10,method="inclusive")[0],
                median=median(x),minimum=min(x),maximum=max(x),ci95=[avg-margin,avg+margin],
                wins=sum(v>1.e-7 for v in x),ties=sum(abs(v)<=1.e-7 for v in x),
                losses=sum(v< -1.e-7 for v in x))


def aggregate(data):
    require([row["seed"] for row in data]==list(SEEDS), "Missing or repeated cohort")
    scenarios={}
    for scene in SCENES:
        measured=[r["scenarios"][scene] for r in data]
        avg={k:{key:float(mean(x[k][key] for x in measured)) for key in measured[0][k]}
             for k in METHODS}
        effects={k:describe([x["dated"][k]-x["bucket"][k] for x in measured])
                 for k in ("score_k","bucket_score_k","timing_k","gap_k","tail90_k",
                           "breach_rate","days_short","loss_rate")}
        low = min(range(len(SEEDS)),key=lambda i:measured[i]["dated"]["score_k"]-
                  measured[i]["bucket"]["score_k"])
        scenarios[scene]=dict(means=avg,dated_minus_bucket=effects,
                              worst_seed=SEEDS[low],
                              dated_minus_nominal=describe(
                                  [x["dated"]["score_k"]-x["nominal"]["score_k"] for x in measured]))
    alt = {k:{s:float(mean(row["base_organic_6m"][k][s] for row in data))
              for s in data[0]["base_organic_6m"][k]} for k in METHODS}
    return dict(notice=NOTICE,unit="nghìn đồng trên toàn kỳ",phase="development",
                protocol_sha256_lf=PROTOCOL,primary="base dated minus bucket score_k",
                paired=scenarios["base"]["dated_minus_bucket"]["score_k"],scenarios=scenarios,
                avg_principal_k=mean(r["total_k"] for r in data),
                equal_plans=sum(r["decisions"]["bucket"]["masks"]==r["decisions"]["dated"]["masks"]
                                for r in data),
                total_feasible=sum(r["certificate"]["valid"] for r in data),
                max_error_k=max(r["certificate"]["max_abs_error_k"] for r in data),
                base_organic_6m=alt)


def export(data,code):
    report = clean(aggregate(data))
    lines = []
    grid = io.StringIO()
    writer = None
    for row in data:
        lines.append(json.dumps(clean(row),sort_keys=True,ensure_ascii=False,
                                allow_nan=False,separators=(",",":"))+"\n")
        for scene in SCENES:
            for k in METHODS:
                fields = dict(seed=row["seed"],scenario=scene,method=k,
                              **clean(row["scenarios"][scene][k]),notice=NOTICE)
                if writer is None:
                    writer=csv.DictWriter(grid,fieldnames=tuple(fields),lineterminator="\n")
                    writer.writeheader()
                writer.writerow(fields)
    files = {"development.jsonl":"".join(lines).encode(),"development.csv":grid.getvalue().encode()}
    report.update(source_sha256_lf=code,files={k:sha(v) for k,v in files.items()})
    files["summary.json"]=(json.dumps(report,sort_keys=True,ensure_ascii=False,
                                      allow_nan=False,indent=2)+"\n").encode()
    return files,report


def replay(write=False):
    code = source()
    data = []
    for i,seed in enumerate(SEEDS,1):
        data.append(one(seed))
        if i%5==0:
            print(f"Validated {i}/30",flush=True)
    require(code==source(),"Source changed during run")
    files,report = export(data,code)
    if write:
        require(not any((HERE/k).exists() for k in files),"Do not overwrite earlier runs")
        for k,blob in files.items():
            with (HERE/k).open("xb") as out:
                out.write(blob)
    for k,blob in files.items():
        require(blob==lf(HERE/k),f"Replay differs in {k}")
    print("Primary:", report["paired"])
    print("Feasible portfolios:",report["total_feasible"])


def main():
    parser=argparse.ArgumentParser(description=NOTICE)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--example",type=int,choices=SEEDS)
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--write",action="store_true")
    args=parser.parse_args()
    print(NOTICE)
    wall,cpu=time.perf_counter(),time.process_time()
    with threadpool_limits(limits=1):
        counts=[s["num_threads"] for s in threadpool_info()]
        require(counts and all(n==1 for n in counts),"Nested threads")
        if args.example is not None:
            r=one(args.example)
            print("seed",r["seed"],"feasible",r["certificate"]["valid"])
            print("scenario     method      score_k    gap_k      breach")
            for s,entry in r["scenarios"].items():
                for name,d in entry.items():
                    print(f"{s:10} {name:8} {d['score_k']:12.2f} {d['gap_k']:12.2f}"
                          f" {d['breach_rate']:9.2%}")
        else:
            replay(write=args.write)
    print("Time and memory:", dict(wall_s=round(time.perf_counter()-wall,3),
          cpu_s=round(time.process_time()-cpu,3), numerical_threads=counts,
          peak_wset_mib=round(getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20,2)))


if __name__=="__main__":
    main()

