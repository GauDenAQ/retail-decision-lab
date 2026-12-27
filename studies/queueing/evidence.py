"""Replay only the paired development days. Public outputs are compared, never overwritten."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import platform
from statistics import fmean, stdev
import sys
from time import perf_counter, process_time

if __name__ == "__main__":
    for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[variable] = "1"

import numpy as np
import psutil
import scipy
from scipy.stats import t
from threadpoolctl import threadpool_limits

from . import api, check
from .events import simulate
from .inputs import NOTICE, day, fingerprint, model
from .policy import METHODS
from projects.P09.queueing import simulate as p09_simulate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEEDS = range(3401, 3431)
EXTRAS = {
    "guard60": ("adaptive", "rescue", 60),
    "guard120": ("adaptive", "rescue", 120),
    "threshold24": ("trigger24", "edf", None),
    "threshold24_guard": ("trigger24", "rescue", 90),
}
NAMES = [*METHODS, *EXTRAS]
CRITICAL = float(t.ppf(.975, len(SEEDS) - 1))


def source_hashes() -> dict:
    files = [*HERE.glob("*.py"), HERE / "PROTOCOL.md", ROOT / "src/retail_lab/world.py",
             ROOT / "requirements.lock", *[ROOT / "projects/P09" / file
                                           for file in ("model.py", "audit.py", "queueing.py")]]
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in sorted(files)}


def require(ok: bool, msg: str):
    if not ok:
        raise ValueError(msg)


def verify_p09(data: dict, repeat: tuple, decisions: dict):
    for name, rule in (("baseline", "edf"), ("reference", "edf"), ("p09", "slack"), ("fifo", "fifo")):
        d = decisions[name]
        actual = p09_simulate(data, [s // 240 for s in d["starts"]], rule, repeat.__getitem__)
        require(actual["queue"] == d["queue"] and actual["rework"] == d["rework"], "P09 outcome")
        require([[r["start"], r["staff"], r["id"]] for r in actual["rows"]] == d["actions"],
                "P09 event order")


def describe(values: list[float]) -> dict:
    mean = fmean(values)
    sd = stdev(values)
    radius = sd * CRITICAL / len(values)**.5
    return dict(mean=round(mean, 5), sd=round(sd, 5), low=min(values), high=max(values),
                ci95=[round(mean - radius, 5), round(mean + radius, 5)],
                positive=sum(x > 0 for x in values), zero=values.count(0),
                negative=sum(x < 0 for x in values))


def summarize(rows: list[dict]) -> dict:
    report = {}
    for scenario in ("base", "shift"):
        group = [r for r in rows if r["scenario"] == scenario]
        require([r["seed"] for r in group] == list(SEEDS), "Missing pair")
        means, contrasts, sensitivity = {}, {}, {}
        for name in NAMES:
            m = [r["methods"][name] for r in group]
            means[name] = {key: round(fmean(v[key] for v in m), 5)
                           for key in m[0] if key not in {"status", "violations", "score"}}
            sensitivity[name] = {str(w): round(fmean(v["on_time"] - w * v["long_wait_count"]
                                                      for v in m), 5) for w in (0, .5, 1, 2)}
            if name == "candidate":
                continue
            contrasts[name] = {
                k: describe([round(r["methods"]["candidate"][k] - r["methods"][name][k], 6)
                             for r in group])
                for k in ("on_time", "long_wait_count", "p95_wait_min", "backlog")
            }
        report[scenario] = dict(means=means, candidate_minus=contrasts, penalized=sensitivity)
    return report


def csv_days(rows: list[dict]) -> str:
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["scenario", "seed", "input_hash", "record_hash", "seen", "moved", *NAMES,
                     "candidate_late", "candidate_pending", "candidate_p95", "candidate_long",
                     "candidate_max", "candidate_long_jobs_ok", "notice"])
    for r in rows:
        m = r["methods"]
        a = m["candidate"]
        writer.writerow([r["scenario"], r["seed"], r["input_hash"], r["digest"], r["seen"],
                         a["moved_staff"], *(m[k]["on_time"] for k in NAMES), a["late_completed"],
                         a["backlog"], a["p95_wait_min"], a["long_wait_count"], a["max_wait_min"],
                         a["long_jobs_on_time"], NOTICE])
    return stream.getvalue()


def wire(obj, indent=None) -> str:
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=indent,
                      sort_keys=True, separators=(",", ":") if indent is None else None) + "\n"


def save(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    with path.open("x", encoding="utf8", newline="") as f:
        f.write(text)
    return path


def peak_mib() -> float:
    if sys.platform == "win32":
        return psutil.Process().memory_info().peak_wset / (2**20)
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**(20 if sys.platform == "darwin" else 10))


def collect(folder: Path) -> tuple[dict, dict]:
    start, cpu = perf_counter(), process_time()
    runtime, audit_time, sizes, rows = [], [], [], []
    for seed in SEEDS:
        for scenario in ("base", "shift"):
            tic = perf_counter()
            record = api.run(seed, scenario)
            runtime.append(perf_counter() - tic)
            data, repeat, input_hash = day(seed, scenario)
            require(record["input_hash"] == input_hash, "Input changed")
            if seed == SEEDS.start and scenario == "base":
                plan, status, value = model.optimize_shifts(data["staff"], data["history"], 1)
                require(status == "OPTIMAL" and abs(value - 18188.64) < 1e-6 and
                        [s * 240 for s in plan] == record["decisions"]["reference"]["starts"],
                        "P09 optimum or tie choice changed")
            extra = {k: simulate(data, repeat.__getitem__, spec) for k, spec in EXTRAS.items()}
            path = save(folder, f"{scenario}_{seed}.json", wire(dict(record=record, extra=extra)))
            persisted = json.loads(path.read_bytes())
            record = persisted["record"]
            sizes.append(len(wire(record).encode("utf8")))
            tic = perf_counter()
            errors = api.audit(record)
            audit_time.append(perf_counter() - tic)
            require(not errors, f"{scenario} {seed} {errors}")
            verify_p09(data, repeat, record["decisions"])
            m = record["methods"].copy()
            for name, (decision, metrics) in persisted["extra"].items():
                check.replay(name, data, repeat, decision, metrics)
                m[name] = metrics
            if seed == SEEDS.start:
                ledger = []
                check.replay("candidate", data, repeat, record["decisions"]["candidate"],
                             m["candidate"], ledger=ledger)
                save(folder, f"ledger_{scenario}_{seed}.json",
                     wire(dict(disclaimer=NOTICE, scenario=scenario, seed=seed, minutes=ledger)))
            rows.append(dict(scenario=scenario, seed=seed, input_hash=input_hash, methods=m,
                             digest=fingerprint(persisted), seen=record["decisions"]["candidate"]["review"]["seen"]))
            require(peak_mib() < 1400, "Memory budget")
    outputs = {"summary.json": wire(dict(disclaimer=NOTICE, pairs=len(SEEDS),
                                        traces=len(rows) * len(NAMES), violations=0,
                                        results=summarize(rows)), indent=2),
               "days.csv": csv_days(rows)}
    stats = dict(disclaimer=NOTICE, os=platform.system(), python=platform.python_version(),
                 numpy=np.__version__, scipy=scipy.__version__, threads=1,
                 peak_MiB=round(peak_mib(), 3), wall_s=round(perf_counter() - start, 4),
                 cpu_s=round(process_time() - cpu, 4), max_bytes=max(sizes),
                 mean_run_s=round(fmean(runtime), 5), max_run_s=round(max(runtime), 5),
                 mean_audit_s=round(fmean(audit_time), 5), max_audit_s=round(max(audit_time), 5))
    return outputs, stats


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = ROOT / ".cache" / "queueing" / stamp
    folder.mkdir(parents=True, exist_ok=False)
    print(NOTICE, flush=True)
    print(folder.relative_to(ROOT), flush=True)
    hashes = source_hashes()
    with threadpool_limits(limits=1):
        outputs, stats = collect(folder)
    require(hashes == source_hashes(), "Source changed during collection")
    manifest = dict(disclaimer=NOTICE, version="RDL-22.1", source=hashes,
                    evidence={k: sha256(v.encode("utf8")).hexdigest() for k, v in outputs.items()})
    outputs["lock.json"] = wire(manifest, indent=2)
    save(folder, "measurement.json", wire(stats, indent=2))
    print(wire(stats))
    for name, body in outputs.items():
        save(folder, name, body)
    if (HERE / "lock.json").exists():
        for name, body in outputs.items():
            require((HERE / name).read_text(encoding="utf8") == body, f"Mismatch in {name}")
        print("Replay matches all locked files.")
    else:
        print("Development output only. No public lock found.")


if __name__ == "__main__":
    main()
