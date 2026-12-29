"""Run from the repository root. Results are written to a new directory only."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import time

from . import HERE, ROOT, DISCLAIMER

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from threadpoolctl import threadpool_limits
from retail_lab.engine import digest, resources
from .bound import diagnostic
from .experiment import seeds, trial
from .summary import summarize


def lock():
    files = ["requirements.lock", "configs/profiles.json", "configs/evaluation.json",
             "src/retail_lab/__init__.py", "src/retail_lab/engine.py", "src/retail_lab/world.py",
             "projects/P08/model.py", "projects/P08/audit.py", "research/p08_followup/run.py"]
    files += ["improvements/allocation/" + name for name in (
        "PROTOCOL.md", "design.json", "__init__.py", "__main__.py", "experiment.py",
        "summary.py", "policy.py", "bound.py")]
    return dict(notice=DISCLAIMER, sha256_lf={
        f: digest((ROOT/f).read_bytes().replace(b"\r\n", b"\n")) for f in files})


def dump(path, value):
    text = json.dumps(value, allow_nan=False, sort_keys=True, ensure_ascii=False, indent=2)
    path.write_text(text+"\n", encoding="utf8", newline="\n")


def archive(rows, receipts, out):
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    plans = json.dumps(dict(notice=DISCLAIMER, receipts=receipts), allow_nan=False, ensure_ascii=False)
    files = {"scores.csv": text.getvalue().encode(), "decisions.json": plans.encode()}
    for key, value in files.items():
        (out/(key+".gz")).write_bytes(gzip.compress(value, mtime=0))
    return {k: digest(v) for k, v in files.items()}


def main():
    parser = argparse.ArgumentParser(description=DISCLAIMER)
    parser.add_argument("phase", choices=("smoke", "development", "confirmation", "diagnostic"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(DISCLAIMER, flush=True)
    raw = (HERE/"lock.json").read_bytes().replace(b"\r\n", b"\n")
    if json.loads(raw) != lock():
        raise ValueError("Source differs from protocol lock")
    args.out.mkdir(parents=True, exist_ok=False)
    start, cpu = time.perf_counter(), time.process_time()
    times = []
    with threadpool_limits(limits=1):
        if args.phase == "diagnostic":
            report = diagnostic()
        else:
            rows, receipts = [], []
            for i, seed in enumerate(seeds(args.phase), 1):
                results, receipt, timing = trial(seed)
                rows.extend(results)
                receipts.append(receipt)
                if timing is not None:
                    times.append(timing)
                if i % 32 == 0:
                    print(args.phase, i, flush=True)
            report = summarize(args.phase, rows, receipts)
            report["uncompressed_sha256"] = archive(rows, receipts, args.out)
    if json.loads(raw) != lock():
        raise ValueError("Source changed during evaluation")
    report["lock_sha256_lf"] = digest(raw)
    dump(args.out/"summary.json", report)
    runtime = dict(notice=DISCLAIMER, wall_s=time.perf_counter()-start, cpu_s=time.process_time()-cpu,
                   **resources())
    if times:
        runtime["paired_totals_s"] = dict(zip(("generate", "plan", "audit", "score"),
                                              np.sum(times, axis=0).tolist(), strict=True))
    dump(args.out/"runtime.json", runtime)
    print(args.phase, runtime["wall_s"], runtime["process_peak_MiB"])


if __name__ == "__main__":
    main()
