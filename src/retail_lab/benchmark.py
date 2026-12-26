"""Paired comparisons. Validation of persisted decisions is compulsory for each seed."""

import math
import statistics

import psutil
from scipy.stats import t as student_t

from .engine import (
    DISCLAIMER,
    IDS,
    PLAN,
    ROOT,
    code_hash,
    config,
    execute,
    load,
    new_run,
    write,
)


def summarize(values):
    n = len(values)
    sd = statistics.stdev(values) if n > 1 else None
    mean = statistics.fmean(values)
    half = student_t.ppf(0.975, n - 1) * sd / math.sqrt(n) if n > 1 else None
    return dict(
        n=n,
        mean=mean,
        sd=sd,
        worst=min(values),
        best=max(values),
        ci95=[mean - half, mean + half] if half is not None else None,
        wins=sum(v > 1e-8 for v in values),
        ties=sum(abs(v) <= 1e-8 for v in values),
        losses=sum(v < -1e-8 for v in values),
    )


def series(pid, profile, seeds, params, kind="benchmark"):
    if not 1 <= len(seeds) <= 100 or len(set(seeds)) != len(seeds):
        raise ValueError("Use 1..100 distinct seeds")
    m, _ = load(pid)
    cfg = config(m, profile, params)
    if cfg["n"] > 10000 and psutil.virtual_memory().available < 4 * 2**30:
        raise MemoryError("Need at least 4 GiB available before large runs")
    folder = new_run(kind + "_" + pid)
    frozen = code_hash(pid)
    record = dict(
        disclaimer=DISCLAIMER,
        project=pid,
        profile=profile,
        n=cfg["n"],
        seeds=seeds,
        params=params,
        code_hash=frozen,
        state="RUNNING",
        runs=[],
        mode=kind,
    )
    write(folder / "series.json", record)
    observations = []
    for seed in seeds:
        if code_hash(pid) != frozen:
            raise ValueError("Code changed during benchmark")
        trial = folder / str(seed)
        out = execute(pid, profile, seed, trial, params, mode=kind)
        meta = out["meta"]
        scores = {k: v["kpi"] for k, v in out["methods"].items()}
        observations.append(scores)
        record["runs"].append(
            dict(
                seed=seed,
                wall_s=meta["wall_s"],
                peak_MiB=meta["resources"]["process_peak_MiB"],
                input_hash=meta["data_hash"],
                violations=out["violations"],
                timing=meta["timing_s"],
                scores=scores,
                status=out["methods"]["solve"]["status"],
                gap=out["methods"]["solve"]["gap"],
            )
        )
        write(folder / "series.json", record)
        print(pid, profile, seed, round(out["delta"], 4), round(meta["wall_s"], 3), "s", flush=True)
    if code_hash(pid) != frozen:
        raise ValueError("Code changed during benchmark")
    competitors = [k for k in observations[0] if k != "solve"]
    record.update(
        state="VERIFIED",
        unit=m.UNIT,
        kpi=m.KPI,
        title=m.TITLE,
        mean={k: statistics.fmean(o[k] for o in observations) for k in observations[0]},
        paired={k: summarize([o["solve"] - o[k] for o in observations]) for k in competitors},
    )
    write(folder / "series.json", record)
    print(folder.relative_to(ROOT), record["paired"]["baseline"], flush=True)
    return folder


def benchmark(pid, profile, seed, params, count):
    if count is None:
        count = PLAN["core" if pid in IDS[:4] else "ordinary"]
    series(pid, profile, list(range(seed, seed + count)), params)
    return 0
