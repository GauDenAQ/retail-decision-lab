"""Recreate development pairs or evaluate one record. Run as a module."""

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import statistics as st
import sys
import time

import lab
import numpy
import psutil
import scipy
from threadpoolctl import threadpool_info

from retail_lab import DISCLAIMER
from studies.coordination.audit import audit as old_audit, fingerprint
from .api import compare, audit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIXTURE = ROOT / "quality/reproduction/limit"
EXCEPTION = 313893907
ALGORITHMS = ("original", "candidate")
EPS = 1e-7


def encode(record):
    return json.dumps(record, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


def source_hashes():
    files = [HERE / name for name in (
        "__init__.py", "api.py", "audit.py", "solver.py", "study.py", "PROTOCOL.md")]
    files += [ROOT / name for name in ("requirements.lock", "lab.py", "src/retail_lab/world.py",
              "src/retail_lab/engine.py", "src/retail_lab/integrated.py",
              "studies/coordination/solver.py", "studies/coordination/audit.py")]
    files += [ROOT / "projects" / pid / name for pid in ("P01", "P02", "P03", "P04", "P07")
              for name in ("model.py", "audit.py")]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(
        p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}


def saved_limit():
    meta = json.loads((FIXTURE / "run_manifest.json").read_bytes())
    data = (FIXTURE / "record.json.gz").read_bytes()
    raw = gzip.decompress(data)
    if hashlib.sha256(data).hexdigest() != meta["file_hash"]:
        raise ValueError("Changed fixture file")
    record = json.loads(raw)["record"]
    if (record["seed"] != EXCEPTION or record["scenario"] != "base"
            or record["certificate"]["reason"] != "limit" or old_audit(record)):
        raise ValueError("Invalid saved run")
    return record


def row(r, times, rep):
    out = dict(seed=r["seed"], scenario=r["scenario"], rep=rep,
               input_hash=r["input_hash"], reference_hash=r["decision_hashes"]["reference"],
               record_hash=fingerprint(r), reference_forecast=r["methods"]["reference"]["forecast"],
               reference_score=r["methods"]["reference"]["score"])
    for k in ALGORITHMS:
        proof = r["proofs"][k]
        values = r["methods"][k]
        attempts = (proof["passes"] if k == "original" else
                    [a for leaf in proof["branches"] for a in leaf["passes"]])
        count = proof["nodes"] if k == "original" else sum(a["nodes"] or 0 for a in attempts)
        out[k] = dict(seconds=times[k], decision_hash=fingerprint(r["decisions"][k]),
                      offers_hash=fingerprint(sorted(j for j, _ in r["decisions"][k])),
                      status=proof["reason"], nodes_reported=count, passes=len(attempts),
                      **{f: values[f] for f in ("forecast", "score", "reserve", "spend", "calls",
                                               "ceiling", "absolute_gap", "violations")})
    out["candidate"]["packed"] = sum(a["packed"] for a in attempts)
    out["candidate"]["branches"] = len(proof["branches"])
    return out


def diffs(values):
    return dict(mean=st.mean(values), median=st.median(values), minimum=min(values),
                maximum=max(values), wins=sum(x > EPS for x in values),
                ties=sum(abs(x) <= EPS for x in values), losses=sum(x < -EPS for x in values))


def summary(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["seed"], r["scenario"]), []).append(r)
    first = [a[0] for a in groups.values()]
    out = dict(pairs=len(first), calls=len(rows))
    for k in ALGORITHMS:
        vals = [r[k] for r in rows]
        times = [v["seconds"] for v in vals]
        out[k] = dict(
            median_s=st.median(times), p95_s=float(numpy.quantile(times, .95)), max_s=max(times),
            statuses={s: sum(v["status"] == s for v in vals) for s in sorted({v["status"] for v in vals})},
            max_abs_gap=max(v["absolute_gap"] for v in vals),
            avg_abs_gap=st.mean(r[k]["absolute_gap"] for r in first),
            avg_forecast=st.mean(r[k]["forecast"] for r in first),
            avg_score=st.mean(r[k]["score"] for r in first),
            violations=sum(v["violations"] for v in vals),
            stable={f: sum(len({v[k][f] for v in group}) == 1 for group in groups.values())
                    for f in ("decision_hash", "offers_hash", "forecast", "score", "status")})
    out["candidate_minus_original"] = {f: diffs([r["candidate"][f] - r["original"][f] for r in first])
                                       for f in ("forecast", "score", "ceiling")}
    out["candidate_minus_reference"] = {f: diffs(
        [r["candidate"][f] - r["reference_"+f] for r in first]) for f in ("forecast", "score")}
    return out


def experiment(folder):
    folder.mkdir(exist_ok=False)
    files = source_hashes()
    old = saved_limit()
    threads = [pool["num_threads"] for pool in threadpool_info()]
    if any(n != 1 for n in threads):
        raise ValueError("More than one numeric thread")
    info = dict(disclaimer=DISCLAIMER, source=files, threads=threads,
                python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__,
                start_utc=datetime.now(timezone.utc).isoformat())
    (folder / "setup.json").write_bytes((encode(info)+"\n").encode())
    begin, cpu = time.perf_counter(), time.process_time()
    rows = []
    ok = True
    sets = [(i, s, 2) for i in range(3701, 3731) for s in ("base", "shift")]
    sets.append((EXCEPTION, "base", 3))
    print(DISCLAIMER, flush=True)
    with (folder / "pairs.jsonl").open("xb") as f:
        for seed, scenario, repeat in sets:
            anchor = old["input_hash"] if seed == EXCEPTION else None
            hashes = set()
            for rep in range(repeat):
                r, times = compare(seed, scenario, reverse=bool((seed + rep) % 2))
                payload = encode(r).encode()
                rec = json.loads(payload)
                errors = audit(rec, expected_input=anchor)
                if errors:
                    (folder / "failed.json").write_bytes(payload)
                    raise ValueError((seed, scenario, rep, errors))
                anchor = rec["input_hash"]
                item = row(rec, times, rep)
                hashes.add((item["reference_hash"], item["candidate"]["decision_hash"],
                            item["candidate"]["status"]))
                ok &= item["candidate"]["status"] != "safety_stop"
                rows.append(item)
                f.write((encode(dict(disclaimer=DISCLAIMER, **item))+"\n").encode())
                f.flush()
                if seed == EXCEPTION and rep == 0:
                    (folder / "exception.json.gz").write_bytes(gzip.compress(payload, mtime=0))
            ok &= len(hashes) == 1
            if scenario == "shift" and seed % 5 == 0:
                print(seed, len(rows), "verified", flush=True)
    if source_hashes() != files:
        raise RuntimeError("Source drift during comparison")
    report = dict(disclaimer=DISCLAIMER, unit=old["unit"], stable=ok,
                  wall_s=time.perf_counter()-begin, cpu_s=time.process_time()-cpu,
                  peak_mib=getattr(psutil.Process().memory_info(), "peak_wset", None),
                  archive=old["methods"]["candidate"])
    if report["peak_mib"] is not None:
        report["peak_mib"] /= 2**20
    for case in ("base", "shift", "exception"):
        group = [v for v in rows if ("exception" if v["seed"] == EXCEPTION else v["scenario"]) == case]
        report[case] = summary(group)
    report["hashes"] = {p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")
                        if p.suffix != ".gz" else p.read_bytes()).hexdigest()
                        for p in sorted(folder.iterdir()) if p.is_file()}
    (folder / "report.json").write_bytes((json.dumps(
        report, ensure_ascii=False, allow_nan=False, indent=2)+"\n").encode())
    print("stable", ok, "seconds", report["wall_s"], flush=True)
    return 0 if ok else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    one = cmds.add_parser("run")
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--scenario", choices=("base", "shift"), required=True)
    group = cmds.add_parser("compare")
    group.add_argument("--folder", required=True)
    args = parser.parse_args()
    try:
        if args.action == "run":
            record, _ = compare(args.seed, args.scenario)
            errors = audit(record)
            if errors:
                raise ValueError(errors)
            print(encode(record))
            return 2 if record["proofs"]["candidate"]["reason"] == "safety_stop" else 0
        if not args.folder.isidentifier():
            raise ValueError("Expected a new child directory name")
        return experiment(HERE / args.folder)
    except (ValueError, ArithmeticError, OSError, RuntimeError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

