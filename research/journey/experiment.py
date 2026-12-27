"""Development, source seal and one independent synthetic confirmation. No network."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import platform
from statistics import mean, stdev, median, quantiles
from time import perf_counter, process_time

import numpy as np
import psutil
from scipy.stats import t
from threadpoolctl import threadpool_info

from . import api
from .policy import NAMES
from .world import CAP, CONDITIONS, N, NOTICE, digest, wire

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE/"evidence"
DEV = tuple(range(6101, 6113))
PAIRS = (("candidate","rolling"), ("candidate","fifo"), ("candidate","rate"),
         ("candidate","booked"), ("timing_wait","timing_now"), ("candidate","none"))


def confirmation():
    values = tuple(int.from_bytes(sha256(f"RDL61-confirm-v1-{i}".encode()).digest()[:16], "big")
                   for i in range(100))
    demand(len(set(values)) == 100 and set(values).isdisjoint(DEV), "sample overlap")
    return values


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def source_files():
    items = [*HERE.glob("*.py"), HERE/"PROTOCOL.md", ROOT/"projects/P05/model.py",
             ROOT/"src/retail_lab/world.py", ROOT/"lab.py", ROOT/"requirements.lock"]
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in sorted(items)}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def write(path, data):
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(data if type(data) is str else json.dumps(data, ensure_ascii=False,
                sort_keys=True, allow_nan=False, indent=2)+"\n")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def seal_body():
    return dict(disclaimer=NOTICE, source_sha256_lf=source_files(), development=list(DEV),
                confirmation=[str(v) for v in confirmation()], scenarios=list(CONDITIONS),
                n=N, caps=list(CAP), primary="base candidate - rolling, realized net completions")


def lock():
    dep = read(OUT/"develop"/"manifest.json")
    demand(dep["exit"] == 0 and dep["source"] == digest(source_files()), "development changed")
    demand(not (OUT/"confirm").exists(), "confirmation already opened")
    body = seal_body()
    write(OUT/"lock.json", dict(created_utc=timestamp(), body=body, sha256=digest(body)))
    return dict(disclaimer=NOTICE, status="SEALED", sha256=digest(body))


def check_lock():
    seal = read(OUT/"lock.json")
    require = seal_body()
    demand(seal["body"] == require and digest(require) == seal["sha256"], "seal differs")
    return seal["sha256"]


def paired(values):
    n = len(values)
    avg, sd = mean(values), stdev(values)
    error = float(t.ppf(.975, n-1)*sd/np.sqrt(n))
    return dict(n=n, mean=round(avg,6), sd=round(sd,6), median=median(values),
                p10=round(quantiles(values, n=10, method="inclusive")[0],6),
                low=min(values), high=max(values), wins=sum(x > 0 for x in values),
                ties=values.count(0), losses=sum(x < 0 for x in values),
                ci95=[round(avg-error,6),round(avg+error,6)] if sd else None)


def summarize(measures):
    avgs = {}
    for k in NAMES:
        table = [m[k] for m in measures]
        avgs[k] = {}
        for field in table[0]:
            xs = [m[field] for m in table]
            if type(xs[0]) is list:
                avgs[k][field] = [round(mean(row),6) for row in zip(*xs, strict=True)]
            else:
                avgs[k][field] = round(mean(xs),6)
        total = sum(m["score"] for m in table)
        avgs[k]["kvnd_per_net"] = round(sum(m["cost_kvnd"] for m in table)/total,6) if total > 0 else None
    diff = {a+"-"+b: paired([m[a]["score"]-m[b]["score"] for m in measures]) for a,b in PAIRS}
    return dict(means=avgs, differences=diff)


def csv_text(rows):
    f = StringIO(newline="")
    output = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    output.writeheader()
    output.writerows(rows)
    return f.getvalue()


def measure_once(seed, scenario, n=N, caps=CAP):
    before = perf_counter()
    record = api.run(seed, scenario, n, caps)
    solved = perf_counter()
    serialized = wire(record)
    restored = json.loads(serialized)
    valid_start = perf_counter()
    errors = api.audit(restored)
    checked = perf_counter()
    demand(not errors, str(errors))
    return restored, dict(run_s=solved-before, audit_s=checked-valid_start, size_bytes=len(serialized))


def scale():
    output = []
    for n in (80, 180, 500):
        caps = [round(n*75/180)]*2
        r, timing = measure_once(DEV[0], "base", n, caps)
        output.append(dict(n=n, caps=caps, score=r["methods"]["candidate"]["score"],
                           record_hash=digest(r), **timing))
    return output


def batch(phase, verify=False):
    demand(phase in ("develop","confirm"), "phase")
    target = OUT/phase
    seal = check_lock() if phase == "confirm" else None
    seeds = DEV if phase == "develop" else confirmation()
    fingerprint = digest(source_files())
    if verify:
        manifest = read(target/"manifest.json")
        demand(manifest["exit"] == 0 and manifest["source"] == fingerprint and
               manifest["seal"] == seal, "manifest")
    else:
        target.mkdir(parents=True, exist_ok=False)
    started, wall, cpu = timestamp(), perf_counter(), process_time()
    results = {s:[] for s in CONDITIONS}
    days, metrics, runs, audits, sizes = [], [], [], [], []
    index, scenario = 0, ""
    try:
        for index, seed in enumerate(seeds):
            paired_worlds = set()
            plan0, late0 = None, None
            for scenario in CONDITIONS:
                r, timing = measure_once(seed, scenario)
                runs.append(timing["run_s"])
                audits.append(timing["audit_s"])
                sizes.append(timing["size_bytes"])
                paired_worlds.add(r["world_hash"])
                before = digest([[d["now"], d["reserved"]] for d in r["decisions"].values()])
                after = digest([[d["observed"], d["later"]] for d in r["decisions"].values()])
                if scenario == "base":
                    plan0, late0 = before, after
                demand(before == plan0, "early leakage")
                if scenario == "late_harm":
                    demand(after == late0, "late leakage")
                if scenario == "null":
                    demand(all(m["score"] == m["conditional_gain"] == 0 for m in r["methods"].values()),
                           "nonzero placebo")
                results[scenario].append(r["methods"])
                days.append(dict(index=index, seed=str(seed), scenario=scenario,
                                 **{k:r[k] for k in ("public_hash","world_hash","input_hash")},
                                 record_hash=digest(r), **{k:r["methods"][k]["score"] for k in NAMES},
                                 disclaimer=NOTICE))
                for name in NAMES:
                    data = r["methods"][name]
                    metrics.append(dict(index=index, scenario=scenario, method=name,
                                        **{key:json.dumps(v) if type(v) is list else v
                                           for key,v in data.items()}, disclaimer=NOTICE))
            demand(len(paired_worlds) == 1, "different worlds")
        summary = dict(disclaimer=NOTICE, n=N, caps=list(CAP), sample=phase,
                       scenarios={key:summarize(values) for key,values in results.items()})
        # Text outputs are stable across runs and operating-system line endings.
        output = {"summary.json":json.dumps(summary, ensure_ascii=False, sort_keys=True,
                  allow_nan=False, indent=2)+"\n", "days.csv":csv_text(days),
                  "metrics.csv":csv_text(metrics)}
        hashes = {key:sha256(text.encode()).hexdigest() for key,text in output.items()}
        sizes_trial = scale() if phase == "develop" else []
        demand(digest(source_files()) == fingerprint, "code drift")
        if seal:
            demand(check_lock() == seal, "lock drift")
        pools = [r["num_threads"] for r in threadpool_info()]
        demand(all(p == 1 for p in pools), "multiple BLAS threads")
        timing = dict(wall_s=perf_counter()-wall, cpu_s=process_time()-cpu,
                      run_max_s=max(runs), run_mean_s=mean(runs),
                      audit_max_s=max(audits), audit_mean_s=mean(audits),
                      max_record_bytes=max(sizes), pool_threads=pools,
                      peak_wset_bytes=getattr(psutil.Process().memory_info(),"peak_wset",None))
        if verify:
            demand(manifest["sha256_lf"] == hashes, "artifact digest mismatch")
            for key,text in output.items():
                demand((target/key).read_text(encoding="utf8") == text, "artifact drift: "+key)
            demand([v["record_hash"] for v in sizes_trial] ==
                   [v["record_hash"] for v in manifest["scale"]], "size trial changed")
        else:
            for key,text in output.items():
                write(target/key, text)
            write(target/"manifest.json", dict(disclaimer=NOTICE, sample=phase, source=fingerprint,
                  seal=seal, started_utc=started, ended_utc=timestamp(), python=platform.python_version(),
                  system=platform.system(), records=len(days), policies=len(metrics), errors=0,
                  command="python -B -m research.journey.cli "+phase, exit=0, scale=sizes_trial,
                  sha256_lf=hashes, **timing))
        return dict(disclaimer=NOTICE, phase=phase, status="VERIFIED" if verify else "RECORDED",
                    records=len(days), primary=summary["scenarios"]["base"]["differences"]["candidate-rolling"],
                    **timing)
    except Exception as exc:
        if not verify:
            write(target/"failure.json", dict(disclaimer=NOTICE, index=index, scenario=scenario,
                  source=fingerprint, seal=seal, reason=str(exc), exit=1))
        raise
