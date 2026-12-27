"""Fixed development panel. No seed discovery, no account access, no raw outcome files."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
from math import expm1, fsum, log, sqrt
from pathlib import Path
import platform
from statistics import fmean, stdev
from time import perf_counter

import lab  # noqa: F401
import numpy as np
import psutil
import scipy
from threadpoolctl import threadpool_limits
from retail_lab.world import make_world

from . import checks
from .design import BUDGET, NAMES, NOTICE, OLD, legacy, plans, variance
from .trial import WORLDS, execute, observed, settle

SEEDS = range(5201, 5231)
REPS = 10_000
PAIRS = (("peek", "adjacent"), ("adjacent", "fixed"), ("adjacent", "bonf"),
         ("fixed", "v1_neyman"), ("adjacent", "v1_opt"), ("guard", "adjacent"))
HERE = Path(__file__).resolve().parent
SAVE = HERE / "development.json"
ROOT = HERE.parents[1]
COLUMNS = ("fwer", "wrong", "power", "harm", "missed", "early", "pairs", "unused", "days",
           "spent_k", "profit_k", "regret_k", "trial_loss_k", "selection_loss_k", "during_k",
           "release_0", "release_1", "release_2")


def sources():
    files = ("requirements.lock", "src/retail_lab/world.py", "projects/P12/design.py",
             "projects/P12/model.py", "research/sequential/PROTOCOL.md",
             "research/sequential/design.py", "research/sequential/trial.py",
             "research/sequential/checks.py", "research/sequential/experiment.py")
    return {k: sha256((ROOT/k).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for k in files}


def table(seed):
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("development only")
    return legacy.generate(make_world(1000, seed)[0], {})


def draws(seed, size=REPS):
    if type(seed) is not int or seed not in SEEDS or type(size) is not int or not 1 <= size <= REPS:
        raise ValueError("development only")
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(57, 0)))
    return rng.standard_normal((size, 3, 12))


def v1_match(data, plan, world, innovations, path, stats):
    rows = [dict(segment=g, pairs=a.pairs, days=a.days, looks=len(a.looks))
            for g, a in enumerate(plan.arms)]
    old = legacy.simulate(data, rows, {}, np.asarray(world.effect), innovations)
    for lhs, rhs in (("release", "release"), ("stopped", "early"), ("days", "day")):
        checks.require(np.array_equal(old[lhs], path[rhs]), "legacy decision "+lhs)
    for lhs, rhs in (("cost", "spent_k"), ("profit", "profit_k"), ("during", "during_k")):
        checks.require(np.allclose(old[lhs], stats[rhs], atol=1e-7, rtol=0), "legacy cash "+lhs)


def add(bucket, sample, exact):
    for k, arr in sample.items():
        bucket[k].append((float(arr.mean()), float(arr.var(ddof=1)), exact.get(k)))


def compare(bucket, first, second, exact_first, exact_second):
    for k, arr in first.items():
        diff = arr.astype(float)-second[k]
        exact = exact_first[k]-exact_second[k] if k in exact_first else None
        bucket[k].append((float(diff.mean()), float(diff.var(ddof=1)), exact))


def summary(bucket, *, paired=False):
    result = {}
    for key, rows in bucket.items():
        checks.require(len(rows) == len(SEEDS), "missing seed")
        means, variances, prediction = zip(*rows)
        m = fmean(means)
        se = sqrt(fsum(variances)/REPS)/len(SEEDS)
        row = dict(mean=m, se=se, ci95=[m-1.96*se, m+1.96*se] if se else None,
                   sd_seed=stdev(means), lo_seed=min(means), hi_seed=max(means))
        if (not paired and m == 0 and not se and
                key in ("fwer", "harm", "missed", "wrong", "early", "release_0", "release_1", "release_2")):
            # Independent, possibly unequal Bernoulli probabilities: AM-GM bounds P(no event).
            row["zero_upper95"] = -expm1(log(.05)/(REPS*len(SEEDS)))
        if prediction[0] is not None:
            row["integral"] = fmean(prediction)
        result[key] = row
    return result


def check_plan_panel(data, methods):
    best = checks.fixed_oracle(data, BUDGET)
    metadata = {}
    for name, plan in methods.items():
        checks.check_plan(data, name, plan)
        counts = tuple(a.pairs for a in plan.arms)
        if name not in OLD:
            checks.require(best == counts, "allocation")
        metadata[name] = dict(pairs=counts, days=[a.days for a in plan.arms],
                              looks=[len(a.looks) for a in plan.arms],
                              committed_k=plan.committed, variance=variance(data, plan))
    return metadata


def study():
    start = perf_counter()
    pinned = sources()
    buckets = defaultdict(lambda: defaultdict(list))
    effects = defaultdict(lambda: defaultdict(list))
    trace = []
    max_error = 0.
    upper_count = 0
    for seed in SEEDS:
        data = table(seed)
        options = plans(data)
        design = check_plan_panel(data, options)
        noise = draws(seed)
        details = dict(seed=seed, traffic=data["traffic"], plans=design,
                       noise_hash=sha256(noise.astype("<f8").tobytes()).hexdigest(), trials={})
        hold = None
        for mode, world in WORLDS.items():
            obs = observed(data, world, noise)
            values, exact = {}, {}
            for name, plan in options.items():
                path = execute(data, plan, obs, world.lag)
                stats = settle(data, world, path)
                checks.require(set(stats) == set(COLUMNS)-({"power"} if max(world.effect) <= 0 else set()),
                               "metric coverage")
                if name in OLD and not world.lag and world.multiplier == 1.:
                    v1_match(data, plan, world, noise, path, stats)
                    upper_count += REPS
                for rep in (0, REPS//2, REPS-1):
                    checks.check_sample(data, plan, world, obs, path, stats, rep)
                model = checks.expectation(data, plan, world, 48)
                fine = checks.expectation(data, plan, world, 80)
                error = max(abs(model[k]-fine[k]) for k in fine)
                max_error = max(max_error, error)
                checks.require(error < 1e-7, "integration did not converge")
                add(buckets[mode, name], stats, fine)
                values[name], exact[name] = stats, fine
            for a, b in PAIRS:
                compare(effects[mode, a+"-"+b], values[a], values[b], exact[a], exact[b])
            if mode == "mixed":
                hold = values, exact
            if mode == "delayed":
                for name in NAMES:
                    for key in ("release_0", "release_1", "release_2", "wrong", "early"):
                        checks.require(np.array_equal(values[name][key], hold[0][name][key]), "lag leakage")
                    compare(effects["delayed-mixed", name], values[name], hold[0][name],
                            exact[name], hold[1][name])
            details["trials"][mode] = {name: [
                round(float(values[name][k].mean()), 10) if k in values[name] else None for k in COLUMNS]
                for name in NAMES}
        trace.append(details)
    cells = {s: {k: summary(buckets[s, k]) for k in NAMES} for s in WORLDS}
    matched = {s: {k: summary(v, paired=True) for (case, k), v in effects.items() if s == case}
               for s in [*WORLDS, "delayed-mixed"]}
    checks.require(sources() == pinned, "source changed")
    runtime = dict(seconds=perf_counter()-start, python=platform.python_version(),
                   numpy=np.__version__, scipy=scipy.__version__,
                   peak_bytes=getattr(psutil.Process().memory_info(), "peak_wset", None))
    res = dict(disclaimer=NOTICE, sources=pinned, trials_per_seed=REPS, seeds=list(SEEDS),
               worlds={k: asdict(v) for k, v in WORLDS.items()}, fields=COLUMNS, traces=trace,
               methods=cells, differences=matched, max_quad_diff=max_error,
               fwer_hoeffding_radius=sqrt(log(40)/(2*len(SEEDS)*REPS)),
               v1_trials_checked=upper_count, runtime=runtime)
    return json.loads(json.dumps(res, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False, description=NOTICE)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--save", action="store_true")
    group.add_argument("--verify", action="store_true")
    opts = parser.parse_args()
    if opts.save and SAVE.exists():
        parser.error("development.json exists")
    if opts.verify:
        saved = json.loads(SAVE.read_text(encoding="utf-8"))
        checks.require(saved["sources"] == sources(), "source mismatch")
    with threadpool_limits(limits=1):
        result = study()
    if opts.save:
        with SAVE.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            f.write("\n")
    if opts.verify:
        checks.require({**result, "runtime": saved["runtime"]} == saved, "panel mismatch")
    print(json.dumps(dict(disclaimer=NOTICE, trials=len(SEEDS)*REPS, verified=opts.verify,
                          null={name: r["fwer"]["mean"] for name, r in result["methods"]["null"].items()},
                          runtime=result["runtime"]), ensure_ascii=False))


if __name__ == "__main__":
    main()

