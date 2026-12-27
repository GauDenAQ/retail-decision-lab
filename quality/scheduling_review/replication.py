"""Replay all paired development schedules without importing benchmark.py."""
from __future__ import annotations

import json
import platform
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from statistics import mean, median
from time import perf_counter, process_time

import numpy
import psutil
import scipy
from threadpoolctl import threadpool_info

from dispatch import audit, market, optimizer
from research.scheduling import certificate, solver

from . import NOTICE
from .proof import require, review

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORKER = ROOT / "research/scheduling"
DATA = "1b174e1de0af9343c24542c065961d2f82743ff1b0e6486a98a77086240abb32"
PROFILES = ("smoke", "small", "standard")
SEEDS = range(7101, 7106)
CASES = ("initial", "combined")


def encode(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(x):
    return sha256(encode(x)).hexdigest()


def manifest():
    paths = [*(WORKER.glob("*.py")), *(ROOT / "dispatch" / (f + ".py")
             for f in ("audit", "market", "optimizer", "opt_model", "opt_flow"))]
    return {file.relative_to(ROOT).as_posix(): sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for file in paths}


def source(raw=None):
    if raw is None:
        raw = (WORKER / "development.json").read_bytes()
    raw = raw.replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == DATA, "Original measurements changed")
    d = json.loads(raw)
    require(d["source"] == manifest() and d["disclaimer"] == NOTICE, "Manifest or notice mismatch")
    keys = [(r["profile"], r["seed"], r["case"]) for r in d["rows"]]
    require(keys == [(p,s,c) for p in PROFILES for s in SEEDS for c in CASES], "Unpaired data")
    return d


def _changed(p, prior, seed):
    # Independent copy of the combined event, keeping even a newly blocked prior row.
    q = deepcopy(p)
    q["budget"] = (4 * p["budget"]) // 5
    q["prior"] = deepcopy(prior)
    n = q["n"]

    def ranking(m, label):
        return sorted(range(m), key=lambda i: sha256(f"redispatch/{label}/{seed}/{i}".encode()).digest())
    missing = ranking(len(q["staff"]), "staff")[0]
    q["staff"][missing]["minutes"] = 0
    q["blocked"] = sorted(ranking(n, "withdraw")[:n*6//100])
    return q


def measure(p, src, seed, worker=None):
    audit.validate(p)
    signature = digest(p)
    wall = {"v0": [], "v1": [], "check_v0": [], "check_v1": []}
    cpu = {k: [] for k in wall}
    stable = {}
    v0 = []
    repeats = 2 if worker is not None else 1
    for k in range(repeats):
        # Reverse the worker's order at each repeat.
        for name in (("v1", "v0") if (seed+k)%2 else ("v0", "v1")):
            tr = {}
            t0, c0 = perf_counter(), process_time()
            result = optimizer.solve(p) if name == "v0" else solver.run(p, stats=tr)
            elapsed, used = perf_counter()-t0, process_time()-c0
            wall[name].append(round(elapsed, 8))
            cpu[name].append(round(used, 8))
            t0, c0 = perf_counter(), process_time()
            if name == "v0":
                audit.audit(p, result)
                tree = validation = None
                v0 = result["rows"]
            else:
                tree = solver.witness(result, tr)
                validation = certificate.verify(p, result, tree)
            elapsed, used = perf_counter()-t0, process_time()-c0
            wall["check_"+name].append(round(elapsed, 8))
            cpu["check_"+name].append(round(used, 8))
            market.source_check(p, src, result["rows"])
            require(signature == digest(p), "Input mutation")
            payload = dict(score=result["score"], strategy=result["strategy"], status=result["status"],
                           ceiling=result["ceiling"], hash=digest(result))
            if name == "v1":
                payload.update(tree_sha256=digest(tree), verification=validation, fallback=tr.get("fallback"),
                               columns=tr["columns"], lp_columns=tr.get("lp_columns", []))
            if k == 0:
                stable[name] = payload
                checked = review(p, result, tree, validation, cap=750_000 if name == "v1" else 1)
                if name == "v1":
                    independent = checked
            else:
                require(encode(payload) == encode(stable[name]), "Unstable result")
    if worker is None:
        return
    v1 = stable["v1"]
    rebuilt = dict(input_sha256=signature, v0=stable["v0"], v1=v1)
    for key in ("verification", "tree_sha256", "fallback", "columns", "lp_columns"):
        rebuilt[key] = v1.pop(key)
    for key in ("profile", "seed", "case"):
        rebuilt[key] = worker[key]
    for name in ("v0", "v1"):
        rebuilt[name]["seconds"] = worker[name]["seconds"]
    rebuilt["verify_s"] = worker["verify_s"]
    require(encode(rebuilt) == encode(worker), "Mismatch with development record")
    best = max(v1["score"], stable["v0"]["score"])
    require(best <= min(independent["upper"], stable["v0"]["ceiling"],
                        rebuilt["verification"]["secondary_ceiling"]), "Contradictory bound")
    return (dict(profile=worker["profile"], seed=seed, case=worker["case"], input_sha256=signature,
                 v0=stable["v0"]["hash"], v1=v1["hash"], dp=independent,
                 difference=v1["score"]-stable["v0"]["score"], wall_s=wall, cpu_s=cpu), v0)


def summarize(rows, reference):
    table = {}
    for profile in PROFILES:
        records = [r for r in rows if r["profile"] == profile]
        old = [r for r in reference["rows"] if r["profile"] == profile]
        before = [mean(r["v0"]["seconds"])/mean(r["v1"]["seconds"]) for r in old]
        after = [mean(r["wall_s"]["v0"])/mean(r["wall_s"]["v1"]) for r in records]
        full = [(mean(t["v0"])+mean(t["check_v0"]))/(mean(t["v1"])+mean(t["check_v1"]))
                for t in (r["wall_s"] for r in records)]
        delta = [r["difference"] for r in records]
        ref = reference["summary"][profile]
        count = lambda values: sum(v < 1 for v in values)
        check = dict(pairs=len(delta), wins=sum(v>0 for v in delta), ties=delta.count(0),
                     losses=sum(v<0 for v in delta), min_delta=min(delta), max_delta=max(delta),
                     proved=sum(r["verification"]["proved"] for r in old),
                     contract_met=sum(r["v1"]["status"] == "BOUND_MET" for r in old),
                     fallback=sum(r["fallback"] is not None for r in old),
                     median_verify_s=round(median(r["verify_s"] for r in old), 6),
                     median_ratio=round(median(before), 4), slower=count(before))
        for name in ("v0", "v1"):
            check[f"median_{name}_s"] = round(median(mean(r[name]["seconds"]) for r in old), 6)
            check[f"median_gap_{name}"] = median(r[name]["ceiling"]-r[name]["score"] for r in old)
        require(ref == check, "Aggregate mismatch")
        table[profile] = dict(
            reported=check,
            repeated=dict(median_ratio=round(median(after), 4), slower=count(after),
                          median_checked_ratio=round(median(full), 4), slower_checked=count(full),
                          dp_proved=sum(r["dp"]["proved"] for r in records),
                          capped_leaves=sum(leaf["dp"] == "cutoff" for r in records for leaf in r["dp"]["leaves"]),
                          median_s={k: round(median(mean(r["wall_s"][k]) for r in records),6)
                                    for k in records[0]["wall_s"]}))
    return table


def benchmark():
    task = psutil.Process()
    threads = threadpool_info()
    require(all(t["num_threads"] == 1 for t in threads), "Multi-threaded numerical libraries")
    report = source()
    data = report["rows"]
    records = []
    t0, c0 = perf_counter(), process_time()
    measure(*market.eligible(7021, "smoke"), 7021)
    for profile in PROFILES:
        for seed in SEEDS:
            p, src = market.eligible(seed, profile)
            prior = []
            for case in CASES:
                q = p if case == "initial" else _changed(p, prior, seed)
                row, prior = measure(q, src, seed, data[len(records)])
                records.append(row)
                print(profile, seed, case, row["difference"], row["dp"], flush=True)
    require(report == source(), "Source changed during execution")
    rss = task.memory_info()
    return dict(disclaimer=NOTICE, unit=report["unit"], development_sha256=DATA,
                summary=summarize(records, report), rows=records,
                machine=dict(python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__,
                             os=platform.system(), blas_threads=[t["num_threads"] for t in threadpool_info()],
                             wall_s=round(perf_counter()-t0, 5), cpu_s=round(process_time()-c0, 5),
                             peak_rss_mib=round(getattr(rss,"peak_wset",rss.rss)/(2**20), 2)))

