"""Predeclared paired contrasts and deterministic artifacts. Run from repository root."""

from __future__ import annotations

import csv
from hashlib import sha256
from io import StringIO
import json
from math import fsum
from pathlib import Path
import platform
import time

import numpy as np
import psutil
import scipy
from scipy.stats import t

from . import BUDGET, METHODS, N, NOTICE, SCENES, UNIT, UNIT_K
from .trial import ROOT, canonical, run, seeds

ORIGIN = ROOT.parents[1]
LOCK = ROOT/"LOCK.json"
FILES = ("PROTOCOL.md", "cohort.json", "__init__.py", "__main__.py", "trial.py", "allocator.py",
         "books.py", "world.py", "audit.py", "experiment.py", "test_merchant.py")
MODELS = (*METHODS, "perfect")
THRESHOLD = 1e-8


def sha(path):
    return sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def freeze(write=False):
    """Lock the study plus the only imported file implementing the common synthetic generator."""
    targets = [ROOT/f for f in FILES] + [ORIGIN/"src"/"retail_lab"/"world.py"]
    manifest = dict(notice=NOTICE, sha256_lf={p.relative_to(ORIGIN).as_posix(): sha(p) for p in targets})
    if write:
        if not (ROOT/"development.json").is_file():
            raise ValueError("Run the development cohort first")
        with LOCK.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
    if manifest != json.loads(LOCK.read_text(encoding="utf-8")):
        raise ValueError("Study code or protocol differs from the locked version")
    return sha(LOCK)


def paired(ids, differences):
    x = np.asarray(differences, dtype=float)
    n = len(ids)
    if len(set(ids)) != n or n < 2 or x.shape != (n,) or not np.isfinite(x).all():
        raise ValueError("Require one finite contrast per distinct seed")
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    se = sd/np.sqrt(n)
    radius = float(t.ppf(.975, n-1)*se)
    p = float(2*t.sf(abs(mean)/se, n-1)) if se > 0 else None
    return dict(n=n, mean=mean, sd=sd, ci95=[mean-radius, mean+radius], p_two_sided=p,
                median=float(np.median(x)), p10=float(np.quantile(x, .10)), min=float(x.min()),
                max=float(x.max()), weakest_seed=ids[int(x.argmin())], strongest_seed=ids[int(x.argmax())],
                wins=int((x > THRESHOLD).sum()), losses=int((x < -THRESHOLD).sum()),
                ties=int((abs(x) <= THRESHOLD).sum()))


def average(rows):
    totals = {k: fsum(r[k] for r in rows) for k in rows[0]}
    ratios = dict(misdirected_fraction=("misdirected", "selected"),
                  active_fraction=("active", "selected"), retained_fraction=("retained", "active"),
                  cost_per_active=("spend", "active"), cost_per_retained=("spend", "retained"),
                  cost_per_new_activation=("spend", "newly_active"))
    return dict(means={k: v/len(rows) for k,v in totals.items()},
                totals=totals, pooled={k:totals[a]/totals[b] if totals[b] else None
                                      for k,(a,b) in ratios.items()})


def as_csv(rows):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=[*rows[0], "notice"], lineterminator="\n")
    writer.writeheader()
    for r in rows:
        value = {k: round(float(v), 9) if isinstance(v, (float, np.floating)) else v for k,v in r.items()}
        writer.writerow(dict(value, notice=NOTICE))
    return buf.getvalue()


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+"\n"


def data(phase, log):
    ids = seeds(phase)
    metrics = {name: {m: [] for m in MODELS} for name in SCENES}
    flows, clusters, returns = {}, [], []
    for seed in ids:
        row = run(seed, log)
        cluster = dict(seed=seed, input_hash=row["input_hash"], actions_hash=row["actions_hash"],
                       record_hash=sha256(canonical(row)).hexdigest())
        for name, out in row["worlds"].items():
            for m, item in out["methods"].items():
                choices = out["perfect"] if m=="perfect" else row["choices"][m]
                allocation = {f"offer_{a}":choices.count(a) for a in range(7)}
                metrics[name][m].append({**item, **allocation})
                returns.append(dict(seed=seed, scene=name, method=m,
                                    plan_hash=sha256(bytes(choices)).hexdigest(), **allocation, **item))
                pair = (name, m)
                if pair not in flows:
                    flows[pair] = {k:np.zeros(90) for k in out["daily"][m]}
                for k, path in out["daily"][m].items():
                    flows[pair][k] += np.asarray(path)/len(ids)
            cluster[name] = out["methods"]["candidate"]["score"] - out["methods"]["reference"]["score"]
        cluster["contrast"] = fsum(cluster[k] for k in SCENES)/len(SCENES)
        clusters.append(cluster)
    days = [dict(scene=name, method=m, day=i+1, **{k:v[i] for k,v in item.items()})
            for (name,m), item in flows.items() for i in range(90)]
    contrasts, means = {}, {}
    for name in (*SCENES, "equal"):
        chosen = SCENES if name=="equal" else [name]
        means[name] = {m: average([v for a in chosen for v in metrics[a][m]]) for m in MODELS}
        contrasts[name] = {}
        for comp in MODELS:
            if comp == "candidate":
                continue
            delta = [fsum(metrics[k]["candidate"][i]["score"]-metrics[k][comp][i]["score"]
                          for k in chosen)/len(chosen) for i in range(len(ids))]
            contrasts[name][comp] = paired(ids, delta)
    primary = paired(ids, [r["contrast"] for r in clusters])
    if primary != contrasts["equal"]["reference"]:
        raise ArithmeticError("Paired contrast disagreement")
    report = dict(notice=NOTICE, phase=phase, unit=UNIT, households=N, budget_k=BUDGET*UNIT_K,
                  n_seeds=len(ids), records_checked=len(ids), scenes_checked=len(ids)*len(SCENES),
                  primary=primary, primary_positive=(primary["ci95"][0] > 0), results=means,
                  descriptive_candidate_minus=contrasts)
    return report, {f"{phase}.json":json_text(report), f"{phase}.csv":as_csv(returns),
                    f"{phase}_days.csv":as_csv(days), f"{phase}_clusters.csv":as_csv(clusters)}


def elapsed(start, cpu, log, report):
    n = report["n_seeds"]
    peak = getattr(psutil.Process().memory_info(), "peak_wset", None)
    return dict(notice=NOTICE, phase=report["phase"], n_seeds=n,
                region="Synthetic only", threads_numeric=1, platform=platform.system(),
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                wall_s=time.perf_counter()-start, cpu_s=time.process_time()-cpu,
                peak_wset_mib=None if peak is None else peak/(1024**2),
                stage_wall_s=log, mean_stage_wall_s={k:v/n for k,v in log.items()})


def study(phase, write):
    if phase == "evaluation" or LOCK.exists():
        freeze()
    wall, cpu = time.perf_counter(), time.process_time()
    log = {}
    report, results = data(phase, log)
    timing = elapsed(wall, cpu, log, report)
    for name,text in results.items():
        p = ROOT/name
        if write and not p.exists():
            continue
        if p.read_text(encoding="utf-8") != text:
            raise ValueError(f"Replay mismatch. Preserving original {name}")
    if write:
        results[phase+"_resources.json"] = json_text(timing)
        for name,text in results.items():
            p = ROOT/name
            if not p.exists():
                p.write_text(text, encoding="utf-8", newline="\n")
    return dict(verified=list(results), primary=report["primary"], measured=timing)

