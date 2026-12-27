"""Frozen paired development benchmark. One process, one numerical worker."""

from __future__ import annotations

from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
import io
import json
import os
import platform
import sys
from time import perf_counter, process_time

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy
import psutil
import scipy

from dispatch import audit, market, optimizer
from research.portfolio_components import solver as v3, review

from . import DISCLAIMER, VERSION
from .replay import ARCHIVE, HOME, METHODS, RESULTS, UNIT, check, fingerprint, panel, summarize
from .reduction import need
from .solver import prove
from .verify import canonical, stamp, verify


def sources():
    root = HOME.parents[1]
    files = {root / "lab.py", HOME / "PROTOCOL.md"}
    for folder, modules in {
        "dispatch": ("__init__", "audit", "market", "optimizer", "opt_model", "opt_flow"),
        "src/retail_lab": ("__init__", "engine", "integrated", "world"),
    }.items():
        files.update(root / folder / (m + ".py") for m in modules)
    for folder in ("research/portfolio_components",
                   "research/portfolio_solver", "research/scheduling", "research/certificate_engine",
                   "projects/P01", "projects/P02", "projects/P03", "projects/P04", "projects/P07"):
        files.update(f for f in (root / folder).glob("*.py") if not f.name.startswith("test_"))
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for f in sorted(files)}


def peak():
    if sys.platform == "win32":
        amount = psutil.Process().memory_info().peak_wset / (1024**2)
    else:
        import resource
        amount = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
            1024**2 if sys.platform == "darwin" else 1024)
    return round(amount, 4)


def timed(log, key, fn, *args, **kw):
    wall, cpu = perf_counter(), process_time()
    result = fn(*args, **kw)
    log[key + "_cpu_s"] = round(process_time() - cpu, 8)
    log[key + "_s"] = round(perf_counter() - wall, 8)
    log[key + "_threads_after"] = psutil.Process().num_threads()
    return result


def paired_measure(p, source, index):
    audit.validate(p)
    original = stamp(p)
    order = METHODS if index % 2 == 0 else METHODS[::-1]
    claims, observed = {}, dict(problem_sha256=original, n=p["n"], order=list(order),
                                offers=len(p["offers"]), staff=len(p["staff"]))
    for name in order:
        times, stats = {}, {}
        if name == "v0":
            plan = timed(times, "planner", optimizer.solve, p)
        else:
            counters = {}
            plan, evidence = timed(times, "planner", v3.run, p, strict=True, stats=counters)
            need(not evidence["portfolio"]["errors"], "v3 upstream error")
            need(not any(counters[k] in ("clock", "error", "disagreed")
                         for k in ("search", "repair", "check")), "v3 interruption")
        audit.audit(p, plan)
        need(stamp(p) == original, "Changed planner input")
        plan_stamp = stamp(plan)
        record = timed(times, "proof", prove, p, plan, stats=stats)
        need(stamp(plan) == plan_stamp, "Changed original plan")
        summary = timed(times, "check", verify, p, plan, record)
        need(stamp(p) == original and stamp(plan) == plan_stamp, "Mutable evidence")
        for x in [plan, record["proposal"]]:
            if x is not None:
                market.source_check(p, source, x["rows"])
        need(summary["best_score"] <= summary["upper"], "Upper too low")
        observed[name] = dict(**fingerprint(record), time=times, search=stats)
        claims[name] = record
    originals = {k: c["original"] for k, c in claims.items()}
    checked = review.verify(p, originals["v3"], evidence, reference=originals["v0"])
    low = max(x["summary"]["best_score"] for x in claims.values())
    high = min(x["summary"]["upper"] for x in claims.values())
    need(low <= min(high, checked["upper"]), "Contradictory certified intervals")
    observed["peak_to_date_mib"] = peak()
    return observed, claims


def decisions(row):
    # Only deterministic inputs and mathematical evidence are compared on a rerun.
    return {k: {key: item for key, item in row[k].items() if key not in ("time", "search")}
            for k in METHODS} | {k: row[k] for k in ("problem_sha256", "phase", "profile", "seed")}


def pin():
    """The benchmark process alone may run on at most one logical processor."""
    process = psutil.Process()
    if hasattr(process, "cpu_affinity"):
        process.cpu_affinity([process.cpu_affinity()[-1]])
        need(len(process.cpu_affinity()) == 1, "Unable to pin this benchmark")
        return True
    return False


def execute(saved=None):
    pinned = pin()
    original = sources()
    print(DISCLAIMER, flush=True)
    if saved is not None:
        need(saved["source"] == original, "Different source or protocol")
    warm, display = market.eligible(7401, "smoke")
    paired_measure(warm, display, 0)
    binary, rows = io.BytesIO(), []
    with GzipFile(fileobj=binary, mode="wb", mtime=0, compresslevel=6) as stream:
        for i, (profile, seed, phase) in enumerate(panel()):
            if phase == "initial":
                p, source = market.eligible(seed, profile)
            else:
                p = market.revise(p, before, **market.change_set("combined", p["n"], seed))
            row, pair = paired_measure(p, source, i)
            if phase == "initial":
                before = pair["v0"]["original"]["rows"]
            row.update(profile=profile, phase=phase, seed=seed)
            if saved is not None:
                need(canonical(decisions(saved["rows"][i])) == canonical(decisions(row)),
                     f"Rerun differs at {profile} {seed} {phase}")
            line = canonical(dict(problem=p, certificates=pair)) + b"\n"
            need(len(line) <= 16 << 20, "Oversized case")
            stream.write(line)
            rows.append(row)
            parts = [(k, row[k]["summary"]["gain"], row[k]["summary"]["open_gap"], row[k]["method"])
                     for k in METHODS]
            print(i + 1, profile, seed, phase, *parts, row["peak_to_date_mib"], flush=True)
    need(len(rows) == 30 and sources() == original, "Changed source or incomplete panel")
    packed = binary.getvalue()
    versions = dict(python=platform.python_version(), platform=platform.system(),
                    numpy=numpy.__version__, scipy=scipy.__version__, psutil=psutil.__version__)
    threads = psutil.Process().threads()
    manifest = dict(disclaimer=DISCLAIMER, version=VERSION, unit=UNIT, source=original,
                    pinned_one_cpu=pinned, observed_threads=len(threads),
                    observed_threads_positive_cpu=sum(t.user_time + t.system_time > 0 for t in threads),
                    versions=versions, archive_sha256=sha256(packed).hexdigest(),
                    rows=rows, summary=summarize(rows), peak_process_mib=peak())
    check(manifest, packed)
    print(json.dumps(manifest["summary"]["all"], ensure_ascii=False), flush=True)
    return manifest, packed


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--measure", action="store_true")
    modes.add_argument("--rebuild", action="store_true")
    args = cli.parse_args(argv)
    if args.rebuild:
        saved = json.loads(RESULTS.read_bytes())
        check(saved, ARCHIVE.read_bytes())
        execute(saved)
    else:
        if ARCHIVE.exists() or RESULTS.exists():
            raise FileExistsError("Evidence already exists, use --rebuild")
        result, packed = execute()
        with ARCHIVE.open("xb") as file:
            file.write(packed)
        with RESULTS.open("xb") as file:
            file.write(json.dumps(result, ensure_ascii=False, sort_keys=True, allow_nan=False,
                                  indent=2).encode("utf-8") + b"\n")


if __name__ == "__main__":
    main()
