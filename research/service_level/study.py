"""Batch registration, measurement and byte-stable exports. All files stay in this module."""

from __future__ import annotations

import csv
from hashlib import sha256
from io import StringIO
import json
import platform
import time

import numpy as np
import psutil
import scipy
from threadpoolctl import threadpool_info

from . import METHODS, NOTICE, SCENES, STAGES
from .analysis import select, summarize
from .api import ROOT, paired, seeds

REPO = ROOT.parents[1]
LOCK = ROOT/"LOCK.json"
CODE = ("PROTOCOL.md","cohort.json","__init__.py","__main__.py","analysis.py","api.py","bound.py",
        "planner.py","review.py","scoring.py","study.py","test_service.py")
DEPENDENCIES = ("src/retail_lab/world.py","src/retail_lab/__init__.py","projects/P13/model.py",
                "pilots/refill/policy.py","pilots/refill/engine.py","pilots/refill/spec.py",
                "pilots/refill/audit.py","studies/inventory/forecast.py","studies/inventory/policy.py",
                "studies/inventory/spec.py","adaptive/pilot-plan.json","requirements.lock")


def dump(obj):
    return json.dumps(obj,allow_nan=False,ensure_ascii=False,indent=2)+"\n"


def signature(obj):
    value = json.dumps(obj,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return sha256(value.encode()).hexdigest()


def sha(path):
    return sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def register(write=False):
    # Register all source inputs and selection evidence before running any confirmation seed.
    targets = [ROOT/f for f in CODE]+[REPO/f for f in DEPENDENCIES]
    targets += [ROOT/q for q in ("development.json","development.csv","development_prefix.csv",
                                 "development_days.csv")]
    fitted = json.loads((ROOT/"development.json").read_text(encoding="utf-8"))
    current = dict(notice=NOTICE,selected=fitted["selected"],source_sha256_lf={
        p.relative_to(REPO).as_posix():sha(p) for p in targets})
    if write:
        with LOCK.open("x",encoding="utf-8",newline="\n") as f:
            f.write(dump(current))
    if json.loads(LOCK.read_text(encoding="utf-8"))!=current:
        raise ValueError("Code or selection evidence no longer matches LOCK.json")
    return current["selected"]


def tabular(rows):
    text = StringIO()
    wr = csv.DictWriter(text,fieldnames=[*rows[0],"notice"],lineterminator="\n")
    wr.writeheader()
    for r in rows:
        wr.writerow(dict(r,notice=NOTICE))
    return text.getvalue()


def checked_data(phase,stats):
    items = {s:{k:[] for k in METHODS} for s in SCENES}
    upper = {s:[] for s in SCENES}
    timelines = {(s,m):np.zeros((3,14),dtype=np.int64) for s in SCENES for m in METHODS}
    lines = []
    prefixes = []
    ids = seeds(phase)
    for j,seed in enumerate(ids,1):
        batch = paired(seed,stats)
        for scenario,row in batch.items():
            upper[scenario].append(row["bounds"])
            prefix = dict(seed=seed,scene=scenario,input_hash=row["input_hash"],
                          record_hash=signature(row),**row["bounds"])
            prefixes.append(prefix)
            for method,metrics in row["methods"].items():
                narrow = {key:v for key,v in metrics.items()
                          if key not in ("initial_hash","status","violations","short_by_day","lost_by_day")}
                series = dict(seed=seed,scene=scenario,method=method,**narrow)
                for epoch in row["updates"][method][1:]:
                    series[f"factor{epoch['day']}"] = epoch["factor"]
                items[scenario][method].append(series)
                lines.append(series)
                timeline = timelines[scenario,method]
                timeline[0] += metrics["short_by_day"]
                timeline[1] += metrics["lost_by_day"]
                for _,day,_ in row["decisions"][method]:
                    timeline[2,day] += 1
        if j%10==0 or j==len(ids):
            print(f"{phase} {j}/{len(ids)}",signature(prefixes),flush=True)
    days = [dict(scene=s,method=m,day=t,trials=len(ids),total_short_machines=int(v[0,t]),
                 total_lost_bundles=int(v[1,t]),total_visits=int(v[2,t]))
            for (s,m),v in timelines.items() for t in range(14)]
    return items,upper,{phase+".csv":tabular(lines),phase+"_prefix.csv":tabular(prefixes),
                        phase+"_days.csv":tabular(days)}


def batch(phase,write):
    if phase=="evaluation" or LOCK.exists():
        chosen = register()
    active = [x["num_threads"] for x in threadpool_info()]
    if any(t!=1 for t in active):
        raise ValueError("Set all numerical libraries to a single thread")
    stats = {}
    start,cpu = time.perf_counter(),time.process_time()
    items,upper,files = checked_data(phase,stats)
    if phase=="development":
        chosen = select(items)
    report = summarize(phase,items,upper,chosen)
    files[phase+".json"] = dump(report)
    peak = getattr(psutil.Process().memory_info(),"peak_wset",None)
    clock = dict(notice=NOTICE,phase=phase,n=len(seeds(phase)),selected=chosen,
                 python=platform.python_version(),os=platform.system(),numpy=np.__version__,
                 scipy=scipy.__version__,threads=active,
                 wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,
                 peak_wset_mib=peak/2**20 if peak else None,step_seconds=stats)
    for name,value in files.items():
        out = ROOT/name
        if out.is_file():
            if out.read_text(encoding="utf-8")!=value:
                raise ValueError(f"File mismatch. Original preserved: {name}")
        elif not write:
            raise FileNotFoundError(name)
    if write:
        extra = {phase+"_resources.json":dump(clock)}
        for name,value in {**files,**extra}.items():
            out = ROOT/name
            if not out.exists():
                with out.open("x",encoding="utf-8",newline="\n") as f:
                    f.write(value)
    return dict(verified=list(files),outcome=report["outcome"],run=clock)

