"""End-to-end confirmation audit. Single numerical thread and no study writes."""
import os

for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
            "NUMEXPR_NUM_THREADS","BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[key] = "1"

import argparse
from collections import Counter
import json
from math import sqrt
from statistics import mean
import time

import psutil
from threadpoolctl import threadpool_info, threadpool_limits

from .inputs import (HERE, LOCK, NOTICE, PLAN, REGIMES, SOURCE, UNIT, decode,
                     need, read, same)
from .statistics_check import T99, describe, differences, errors, summarize
from .verify import examine


def compact(values):
    if type(values) is float:
        return round(values,8)
    if type(values) is dict:
        return {k:compact(v) for k,v in values.items()}
    if type(values) in (tuple,list):
        return [compact(v) for v in values]
    return values


def paired(rows, block, extras, scene):
    series = [x["environments"][scene]["methods"] for x in rows]
    ar = [r["R"] for r in series]
    at = [r["T"] for r in series]
    effect = differences(ar,at,"score_k")
    report = {}
    for key in ("ipw","aipw"):
        sample = differences(ar,at,key+"_k")
        discrepancy = [observed-true for observed,true in zip(sample,effect)]
        sigma = sqrt(sum(e[scene][key] for e in extras))/len(rows)
        report[key] = dict(**describe(sample),error=errors(discrepancy),conditional_sd_mean=sigma,
                           standardized_error=mean(discrepancy)/sigma,
                           opposite_sign=sum(a*b<0 and min(abs(a),abs(b))>1e-8
                                             for a,b in zip(sample,effect)))
    v = block["methods"]
    methods = {k:{j:d["mean"][j] for j in ("score_k","contacts","cost_k","assisted","forecast_k",
                                            "expected_durable","harmed","nonpositive","uncovered")}
               for k,d in v.items()}
    for k in methods:
        methods[k]["negative_batches"] = v[k]["score"]["losses"]
    return dict(methods=methods, latent=describe(effect), pilot_estimates=report,
                realized=describe(differences(ar,at,"realized_k")),
                direct=describe(differences(ar,at,"direct_k")),
                strata=[dict(people=v["T"]["strata"][j]["n"],
                             delta_score_k=v["R"]["strata"][j]["score_k"]-v["T"]["strata"][j]["score_k"],
                             delta_harmed=v["R"]["strata"][j]["harmed"]-v["T"]["strata"][j]["harmed"])
                        for j in range(3)],
                mean_changed=block["moment_check"]["mean_active_rows"],
                calibration={m:block["calibration"][m] for m in ("T","R")})


def report(rows, summary, hashes, progress=False):
    verified = summarize(rows,summary,hashes)
    extras = []
    errors = []
    for i, record in enumerate(rows,1):
        score, diagnosis = examine(record)
        errors.append(score)
        extras.append(diagnosis)
        if progress and i%20==0:
            print(i, "/ 100", flush=True)
    result = {k:paired(rows,verified["environments"][k],extras,k) for k in REGIMES}
    disagreements = Counter((t,r) for row in rows for t,r in
                            zip(row["actions"]["T"],row["actions"]["R"],strict=True))
    first = rows[0]
    return compact(dict(
        notice=NOTICE,unit=UNIT,protocol="future R minus T, score_k",
        cohort=len(rows), unique_test_profiles=sum(row["inputs"]["n"] for row in rows),
        primary=verified["primary"], sign=verified["outcome"],
        outputs_sha256_lf=hashes,source_sha256=SOURCE,freeze_sha256_lf=LOCK,plan_sha256=PLAN,
        estimated_penalties=verified["choices"],overlap=verified["overlap"], critical_99=T99,
        max_gradient_below_1e_7=bool(max(errors)<1e-7),
        policy_counts_T_rows_R_columns=[[disagreements[str(i),str(j)] for j in range(3)]
                                         for i in range(3)],
        first=dict(seed=first["seed"],selected=first["fit"]["selected"],
                   target=first["inputs"]["n"],opt_vnd=first["opt_vnd"],
                   future={m:{s:first["environments"]["future"]["methods"][m][s]
                              for s in ("contacts","online","assisted","cost_k","score_k",
                                        "ipw_k","aipw_k")} for m in ("R","T")}),
        regimes=result))


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",help="Verify the archived result (default)")
    mode.add_argument("--write",action="store_true",help="Write once when the report is absent")
    args = parser.parse_args()
    print(NOTICE)
    start, cpu = time.perf_counter(), time.process_time()
    with threadpool_limits(limits=1):
        threads = [q["num_threads"] for q in threadpool_info()]
        need(threads and all(n==1 for n in threads), "Nested threads")
        rows, summary, hashes = read()
        result = report(rows,summary,hashes,True)
        need(read()[2] == hashes, "The evidence changed during verification")
    path = HERE / "results.json"
    if args.write:
        with path.open("x",encoding="utf8",newline="\n") as file:
            json.dump(result,file,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)
            file.write("\n")
    same(result,decode(path.read_bytes()),"Review",1e-7)
    resources = dict(wall_s=round(time.perf_counter()-start,3),
                     process_s=round(time.process_time()-cpu,3), numerical_threads=threads,
                     peak_wset_mib=round(getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20,2))
    print("100 independent seeds, 300 regimes, 1500 policy scores. Main contrast:")
    print(result["primary"])
    print(resources)


if __name__=="__main__":
    main()

