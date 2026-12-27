"""Replay archived mathematical claims without a simulator or numerical solver."""

import argparse
import json
from pathlib import Path
from time import process_time, perf_counter

from .audit import inspect
from .contract import same


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--followup", action="store_true", help="Also check 240 timed claims and 4 open rows")
    parser.add_argument("--progress", action="store_true")
    parser.add_argument("--measure", action="store_true", help="Use psutil to measure and pin this process")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--create", action="store_true", help="Create review.json once without overwriting")
    args = parser.parse_args()
    if args.create and not args.followup:
        parser.error("--create requires --followup")
    if args.measure:
        import psutil
        proc = psutil.Process()
        if hasattr(proc, "cpu_affinity"):
            proc.cpu_affinity(proc.cpu_affinity()[:1])
    begin, cpu = perf_counter(), process_time()
    path = Path(__file__).with_name("review.json")
    data = inspect(followup=args.followup, progress=args.progress)
    if args.create:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
    else:
        saved = json.loads(path.read_bytes())
        if not args.followup:
            saved.pop("followup")
        same(data, saved, "review result")
    report = {k: data[k] for k in ("disclaimer", "unit", "scenarios", "schedules", "methods", "max_dimensions")}
    report.update(followup=data.get("followup", {}).get("timings_count", "skipped"),
                  wall_s=perf_counter()-begin, cpu_s=process_time()-cpu)
    if args.measure:
        peak = getattr(proc.memory_info(), "peak_wset", None)
        report["peak_mib"] = peak / 2**20 if peak else None
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

