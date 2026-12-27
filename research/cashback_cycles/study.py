"""Development only. Reproduce 30 paired markets, four scenarios each and V1 diagnostics."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
from itertools import product
import json
from math import sqrt
from pathlib import Path
import platform
from statistics import mean, median, stdev
import sys
from time import perf_counter, process_time

import lab
import numpy as np
import psutil
from threadpoolctl import threadpool_info

from .api import audit, run, score
from .audit import _observations, ticket
from .legacy import compare_v1
from .policy import design, forecast
from .spec import (CASES, DISCLAIMER, EMIT, H, HISTORIES, METHODS, N, PRIOR, TRANS,
                   UNIT, digest, instance, observed)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEEDS = range(5101,5131)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False)+"\n").encode("utf8")


def file_hashes():
    files = [HERE / name for name in (
        "__init__.py", "api.py", "spec.py", "ledger.py", "policy.py", "legacy.py",
        "audit.py", "study.py", "PROTOCOL.md", "SUPPLEMENT.md")]
    files += [ROOT / name for name in (
        "lab.py", "requirements.lock", "projects/P06/model.py",
        "projects/P06/audit.py", "src/retail_lab/world.py", "src/retail_lab/__init__.py")]
    return {str(p.relative_to(ROOT).as_posix()): sha256(
        p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}


def price_trees(table, trees):
    """Integrate every fixed tree by explicit paths, without a Bellman recursion."""
    results = dict.fromkeys(trees, 0.)
    for signals in product(range(3), repeat=3):
        prefix = "".join(map(str, signals))
        acts = {k: [tr[prefix[:t]] for t in range(H)] for k,tr in trees.items()}
        for z, y, x, w in product(range(3), repeat=4):
            mass = (PRIOR[z]*EMIT[z,signals[0]]*TRANS[z,y]*EMIT[y,signals[1]]
                    * TRANS[y,x]*EMIT[x,signals[2]]*TRANS[x,w])
            for k, (a,b,c,d) in acts.items():
                results[k] += float(mass * (table.odd[z,a]+table.even[z,a,y,b]
                                          +table.odd[x,c]+table.even[x,c,w,d]))
    return results


def effect(values):
    sd = stdev(values)
    avg = mean(values)
    radius = 2.045229642132703 * sd/sqrt(len(values))
    return dict(mean=avg, sd=sd, median=median(values), p10=float(np.quantile(values, .1)),
                minimum=min(values), maximum=max(values),
                worst_seed=SEEDS[values.index(min(values))],
                best_seed=SEEDS[values.index(max(values))],
                ci95=[avg-radius, avg+radius] if sd else None,
                wins=sum(x>0 for x in values), ties=values.count(0), losses=sum(x<0 for x in values))


def no_timing(d, shocks, rules, chosen):
    total = 0
    profiles = list(zip(d["base"], d["wallet"], d["interest"]))
    for t, idx in enumerate(chosen):
        z, _, tape = shocks[t]
        for params, noise in zip(profiles, tape):
            fields, moved = ticket(*params, noise, z, rules[idx], False, False)
            check(not moved, "unexpected movement")
            total += fields["profit_vnd"]
    return total


def summarize(entries):
    check([e["seed"] for e in entries] == list(SEEDS), "incomplete groups")
    v1 = [e["legacy"] for e in entries]
    old = dict(matches=sum(x["v1"] == x["reference"] for x in v1),
               rules=dict(Counter(str(x["v1"]["rule"]) for x in v1)))
    for key in ("baseline", "reference", "v1"):
        old[key] = {f: mean(e[key][f] for e in v1) for f in ("forecast_vnd", "score_vnd")}
    for key in ("best_positive", "same"):
        values = [e[key] for e in v1 if e[key] is not None]
        old[key] = dict(n=len(values), rules=dict(Counter(str(e["rule"]) for e in values)),
                        **{f: mean(e[f] for e in values) for f in (
                            "delta_vnd","saved_reward_vnd","margin_change_vnd","switched_change_vnd")})
    out = dict(disclaimer=DISCLAIMER, unit=UNIT, n=N, seeds=len(SEEDS), v1_single=old,
               predicted={k: mean(e["predicted"][k] for e in entries) for k in METHODS})
    for case in CASES:
        rows = [e["cases"][case] for e in entries]
        means, versus = {}, {}
        for k in METHODS:
            methods = [r["methods"][k] for r in rows]
            means[k] = {f: mean(v[f] for v in methods) for f in methods[0]}
            means[k].update(losses=sum(v["score"] < 0 for v in methods),
                            loss_after_positive=sum(v["score"] < 0 < v["interim_profit_vnd"]
                                                   for v in methods),
                            skip_count=sum(H-v["active_cycles"] for v in methods))
            if k != "candidate":
                versus[k] = effect([r["methods"]["candidate"]["score"] - r["methods"][k]["score"]
                                    for r in rows])
        out[case] = dict(mean_metrics=means, candidate_minus=versus,
                         state_repeat=sum(r["state_repeat"] for r in rows),
                         signal_errors=sum(r["signal_errors"] for r in rows),
                         with_minus_without_pull={k: effect([
                            r["methods"][k]["score"]-r["no_pull"][k] for r in rows])
                            for k in ("candidate","threshold")},
                         chosen_rules=dict(Counter(str(a) for r in rows for a in r["selected"])))
    return out


def batch(folder):
    folder.mkdir(exist_ok=False)
    threads = [v["num_threads"] for v in threadpool_info()]
    check(all(x == 1 for x in threads), "multiple threads")
    meta = dict(disclaimer=DISCLAIMER, sources=file_hashes(), threads=threads,
                python=platform.python_version(), numpy=np.__version__)
    (folder/"setup.json").write_bytes(wire(meta))
    print(DISCLAIMER, flush=True)
    entries, timing, lengths = [], [], []
    start, cpu = perf_counter(), process_time()
    with (folder/"records.jsonl.gz").open("xb") as raw, gzip.GzipFile(
            fileobj=raw, mode="wb", filename="", mtime=0) as records:
        for seed in SEEDS:
            d, _ = instance(seed)
            begin = perf_counter()
            plan = design(d)
            plan_time = perf_counter()-begin
            anchors, rules, trees = plan
            predicted = price_trees(forecast(d, rules), trees)
            check(predicted["candidate"] + 1e-4 >= max(predicted.values()), "model domination")
            legacy = compare_v1(seed)
            check(all(legacy[k]["rule"] == list(v) for k, v in anchors.items()), "wrong legacy")
            entry = dict(seed=seed, legacy=legacy, predicted=predicted, cases={})
            for case in CASES:
                d, truth = instance(seed)
                begin = perf_counter()
                payload = wire(score(seed, case, d, truth, plan))
                elapsed = perf_counter()-begin
                records.write(payload)
                record = json.loads(payload)
                begin = perf_counter()
                errors = audit(record)
                check(not errors, (seed, case, errors))
                timing.append([plan_time, elapsed, perf_counter()-begin])
                lengths.append(len(payload))
                check(record["input_hash"] == digest(observed(d)), "data drift")
                _, truth2 = instance(seed)
                track = _observations(truth2, case)
                states = [z for z,_,_ in track]
                errors = sum(z != s for z,s,_ in track)
                scores = record["methods"]
                no_pull = {}
                for key in ("candidate","threshold"):
                    no_pull[key] = no_timing(observed(d), track, rules, record["decisions"][key])
                    if scores[key]["moved_out_count"] == 0:
                        check(no_pull[key] == scores[key]["score"], "spurious timing effect")
                entry["cases"][case] = dict(input_hash=record["input_hash"],
                    record_sha256=sha256(payload).hexdigest(), states=states, signals=record["signals"],
                    signal_errors=errors, state_repeat=sum(a == b for a,b in zip(states,states[1:])),
                    selected=[list(rules[j]) for j in record["decisions"]["candidate"]],
                    methods=scores, no_pull=no_pull)
            entries.append(entry)
            if len(entries) % 5 == 0:
                print(len(entries), "full groups verified", flush=True)
    check(file_hashes() == meta["sources"], "source drift")
    stats = summarize(entries)
    (folder/"pairs.json").write_bytes(wire(dict(disclaimer=DISCLAIMER, entries=entries)))
    (folder/"summary.json").write_bytes((json.dumps(
        stats,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf8"))
    alloc = psutil.Process().memory_info()
    times = np.asarray(timing)
    stats = dict(disclaimer=DISCLAIMER, wall_s=perf_counter()-start, cpu_s=process_time()-cpu,
                 peak_mib=getattr(alloc,"peak_wset",alloc.rss)/2**20,
                 plan_s=float(times[:,0].mean()), score_json_s=float(times[:,1].mean()),
                 audit_cached_s=float(times[:,2].mean()), max_record_bytes=max(lengths))
    stats["files"] = {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(folder.iterdir())}
    (folder/"manifest.json").write_bytes(wire(stats))
    print(wire(stats).decode().strip())
    return 0


def main():
    parser = argparse.ArgumentParser()
    cmds = parser.add_subparsers(dest="cmd", required=True)
    one = cmds.add_parser("run")
    one.add_argument("--seed", type=int, choices=SEEDS, required=True)
    one.add_argument("--scenario", choices=CASES, required=True)
    exp = cmds.add_parser("batch")
    exp.add_argument("--folder", required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "batch":
            check(args.folder.isidentifier(), "new child folder required")
            return batch(HERE / args.folder)
        r = run(args.seed, args.scenario)
        errors = audit(r)
        check(not errors, errors)
        print(wire(r).decode().strip())
        return 0
    except (OSError, ValueError, ArithmeticError, RuntimeError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

