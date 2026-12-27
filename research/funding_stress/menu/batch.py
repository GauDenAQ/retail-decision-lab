"""Offline follow-up limited to the same thirty development profiles."""
import argparse
import json
from pathlib import Path
import time

from .. import NOTICE, SEEDS
from ..study import HERE, clean, describe, lf, sha, source, threadpool_limits, threadpool_info
from ..dates import prepare, p, require, signature
from . import model, proof, review, evaluate
import numpy as np
import psutil


DIR = Path(__file__).resolve().parent
PROTOCOL = "8e51ed9c1d2f7e8ebae8c42fd25bc4c72eac42cc05523b40ab13ef11fda525ac"
NAMES = ("bucket", "dated")


def inputs():
    summary = json.loads(lf(HERE/"summary.json"))
    ledgers = lf(HERE/"development.jsonl")
    require(summary["source_sha256_lf"]==source() and
            summary["files"]["development.jsonl"]==sha(ledgers), "Check main study first")
    require(sha(lf(DIR/"SCOPE.md"))==PROTOCOL, "Follow-up protocol")
    rows = [json.loads(line) for line in ledgers.splitlines()]
    require([r["seed"] for r in rows]==list(SEEDS), "Development panel")
    return rows


def original(row):
    return {k:dict(rows=row["decisions"][k]["rows"],
                   objective=row["decisions"][k]["forecast_k"][k]) for k in NAMES}


def fit(m, old_plan):
    incumbent = m.columns(old_plan["rows"])
    review.near(m.score(incumbent), old_plan["objective"], "Main forecast")
    cert, upper = model.relaxation(m)
    result = proof.solve(m,cert,incumbent)
    review.near(result["upper"],upper,"LP dual and primal")
    return dict(rows=m.rows(result["columns"]),objective=result["objective"],price=cert)


def audit_plan(m, plans, old_plan):
    forecast = plans["objective"]
    start = m.score(m.columns(old_plan["rows"]))
    review.near(start,old_plan["objective"],"Fixed-grid anchor")
    require(forecast >= start-1e-6,"Full grid must contain restricted grid")
    rows,cert = plans["rows"],plans["price"]
    witness = proof.verify(m,rows,forecast,cert)
    count,upper = review.split_check(m,rows,forecast,cert)
    review.near(witness["upper"],upper,"LP envelope")
    return dict(examined=witness["leaves"],split_examined=count,
                envelope_k=upper,grid_gain_k=forecast-start)


def measure(row, supplied=None):
    seed = row["seed"]
    ids,q,due,truth = prepare(seed)
    key = signature(ids,q,due)
    require(key==row["input_sha256"],"Different profile")
    prior = original(row)
    models = model.build(q,due)
    review.coefficients(q,due,*models)
    plans = (supplied if supplied is not None else
             {k:fit(m,prior[k]) for k,m in zip(NAMES,models)})
    require(set(plans)==set(NAMES),"Menu methods")
    before = p.digest(plans)
    audits = {k:audit_plan(m,plans[k],prior[k]) for k,m in zip(NAMES,models)}
    require(key==signature(ids,q,due) and before==p.digest(plans),"Plan changed")
    f = p.future(truth,ids,q)
    values = evaluate.evaluate(q,due,f,{**plans,**{k+"20":prior[k] for k in NAMES}})
    require(key==signature(ids,q,due) and before==p.digest(plans),"Settlement mutation")
    for k in NAMES:
        for field,v in values[k+"20"].items():
            review.near(v,row["scenarios"]["base"][k][field],"Base path disagreement "+field)
    return dict(seed=seed, input_sha256=key, plans=plans, verification=clean(audits),
                base=clean(values), notice=NOTICE)


def report(rows):
    require([r["seed"] for r in rows]==list(SEEDS),"Different panel")
    pairs = [("dated","bucket"), ("dated","dated20"), ("bucket","bucket20"),
             ("dated20","bucket")]
    averages = {k:{field:float(np.mean([r["base"][k][field] for r in rows]))
                   for field in vals} for k,vals in rows[0]["base"].items()}
    effects = {a+"_minus_"+b:describe([r["base"][a]["score_k"]-r["base"][b]["score_k"]
                                      for r in rows]) for a,b in pairs}
    total = {k:sum(r["verification"][k]["split_examined"] for r in rows) for k in NAMES}
    return clean(dict(phase="exploratory development, base only", notice=NOTICE,
                      unit="nghìn đồng trên toàn kỳ", scope_sha256_lf=PROTOCOL,
                      means=averages, score_k=effects, split_examined=total))


def run(mode):
    rows = inputs()
    code = {f.name:sha(lf(f)) for f in sorted(DIR.glob("*.py"))}
    submitted = None
    if mode=="audit":
        submitted = [json.loads(line) for line in lf(DIR/"development.jsonl").splitlines()]
        require([r["seed"] for r in submitted]==list(SEEDS),"Audit panel")
    output = []
    for i,row in enumerate(rows):
        result = measure(row,submitted[i]["plans"] if submitted else None)
        output.append(result)
        if (i+1)%5 == 0:
            print(f"Checked {i+1}/30",flush=True)
    summary = report(output)
    summary.update(source_sha256_lf=p.digest(code),main_sha256_lf=source())
    lines = "".join(json.dumps(r,ensure_ascii=False,allow_nan=False,sort_keys=True,
                               separators=(",",":"))+"\n" for r in output).encode()
    summary["development_sha256_lf"] = sha(lines)
    data = {"development.jsonl":lines, "summary.json":(json.dumps(
        summary,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()}
    if mode=="write":
        require(not any((DIR/k).exists() for k in data),"Existing evidence")
        for k,raw in data.items():
            with (DIR/k).open("xb") as out:
                out.write(raw)
    for k,raw in data.items():
        require(lf(DIR/k)==raw,"Reproduction differs in "+k)
    print(summary["score_k"]["dated_minus_bucket"])


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("mode",choices=["audit","write","check"])
    args = parser.parse_args()
    print(NOTICE)
    wall, cpu = time.perf_counter(),time.process_time()
    with threadpool_limits(limits=1):
        counts = [v["num_threads"] for v in threadpool_info()]
        require(counts and all(n==1 for n in counts),"Nested threads")
        run(args.mode)
    print(dict(wall_s=round(time.perf_counter()-wall,3),cpu_s=round(time.process_time()-cpu,3),
               numerical_threads=counts,
               peak_wset_mib=round(getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20,2)))


if __name__=="__main__":
    main()

