"""Read public development APIs only. Regenerate all 32 paired development cohorts."""

from hashlib import sha256
import json
from math import fsum,sqrt
from pathlib import Path
from statistics import mean,median,stdev
import sys

from .oracle import (DEV,NOTICE,CASES,METHODS,batch,check,check_models,check_log,close,
                     replay,selection,np)
from research.uplift import analysis,api
from .versions import evidence

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def version():
    paths=[ROOT/"research"/"uplift"/p for p in (
        "__init__.py","PROTOCOL.md","allocate.py","api.py","analysis.py","schema.py",
        "simulate.py","learn.py","off_policy.py","moments.py","score.py","verify.py")]
    paths+=[ROOT/"projects/P10/learning.py",ROOT/"src/retail_lab/world.py"]
    return {p.relative_to(ROOT).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for p in paths}


def describe(d):
    avg,sd=mean(d),stdev(d)
    radius=2.039513446396408*sd/sqrt(32)
    ordered=sorted(d)
    return dict(n=32,mean=avg,sd=sd,low=avg-radius,high=avg+radius,median=median(d),
                p10=.9*ordered[3]+.1*ordered[4],minimum=min(d),maximum=max(d),
                wins=sum(x>1e-8 for x in d),losses=sum(x< -1e-8 for x in d),
                ties=sum(abs(x)<=1e-8 for x in d))


def review():
    before=version()
    logs=[]
    pairs=[]
    failure=0.
    for seed in DEV:
        r=api.run(seed)
        train,val,x=(batch(seed,day) for day in (-240,-120,0))
        check(max(train.observed)<val.day<min(val.observed)<=max(val.observed)<x.day,"lookahead")
        check(max(train.uid)<min(val.uid)<=max(val.uid)<min(x.uid),"identity")
        failure+=check_log(train,r["inputs"]["train_log"])+check_log(val,r["inputs"]["validation_log"])
        failure+=check_log(x,r["environments"]["future"]["log"])
        check_models(train,r["fit"])
        selection(val,r["fit"])
        pairs.append(dict(seed=seed,n=len(x.uid),cases=replay(x,r)))
        logs.append(r)
    summary=analysis.summarize(logs,"development",DEV)
    check(summary["outcome"]=="exploration","inference")
    results={}
    for case in CASES:
        d=[p["cases"][case] for p in pairs]
        panel=summary["environments"][case]
        series={}
        for field in ("score_k","ipw_k","aipw_k","realized_k","cost_k"):
            stats=describe([p[field] for p in d])
            for key,v in stats.items():
                close(panel["contrasts"]["R_minus_T"][field][key],v,case+"."+field+"."+key)
            series[field]=stats
        avg_error=mean(p["aipw_k"]-p["score_k"] for p in d)
        sd=sqrt(fsum(p["variance_k2"] for p in d))/32
        close(panel["moment_check"]["mean_aipw_error_k"],avg_error,"AIPW error")
        close(panel["moment_check"]["conditional_sd_of_mean_k"],sd,"AIPW SD")
        all_scores={k:mean(r["environments"][case]["methods"][k]["score_k"] for r in logs)
                    for k in METHODS}
        results[case]=dict(contrast=series,mean_k=all_scores,aipw_error_k=avg_error,
                           conditional_sd_k=sd,error_over_sd=avg_error/sd if sd else None)
    check(before==version(),"upstream source changed during review")
    return dict(disclaimer=NOTICE,source_sha256_lf=before,phase="development",results=results,
                smallest_cells={k:v["smallest_cell"] for k,v in summary["overlap"].items()},
                any_missing_arm_bound=failure,paired=pairs)


def match(actual,expected):
    if type(expected) is dict:
        check(type(actual) is dict and expected.keys()==actual.keys(),"keys")
        for k,v in expected.items():
            match(actual[k],v)
    elif type(expected) is list:
        for a,b in zip(actual,expected,strict=True):
            match(a,b)
    elif type(expected) is float:
        close(actual,expected,"development value",min(1e-6,1e-8*abs(expected)+1e-40))
    else:
        check(type(actual) is type(expected) and actual==expected,"evidence field")


def main():
    current=review()
    saved=evidence()
    check(current["source_sha256_lf"]==saved["source_sha256_lf"],"different source version")
    match(current,saved)
    print(json.dumps({k:v for k,v in current.items() if k not in ("paired","source_sha256_lf")},
                     ensure_ascii=False,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
