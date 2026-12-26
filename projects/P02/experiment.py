"""Development-only cached enumeration, ablations and sensitivity study."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter

from threadpoolctl import threadpool_limits

from retail_lab import DISCLAIMER
from retail_lab.engine import code_hash, digest, dump, read, resources, write
from retail_lab.world import make_world

from . import audit, model


def main() -> None:
    run_id = "research_P02_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = Path("runs") / run_id / "P02"
    folder.mkdir(parents=True)
    # The first configuration determines the menu, the second evaluates it.
    # No hidden outcomes are opened while choosing or tuning.
    comparisons = {
        "fixed": (model.baseline, {}, {}),
        "isolated": (model.separate, {}, {}),
        "coordinate": (model.coordinate, {}, {}),
        "uncached": (model.uncached, {}, {}),
        "joint": (model.solve, {}, {}),
        "no_fee_sensitivity": (model.solve, {"elasticity": 0.0}, {}),
        "ignore_benefits": (model.solve, {"usage": 0.0}, {}),
        "ignore_rollout": (model.solve, {"overhead": 0.0}, {}),
        "two_tiers": (model.solve, {"max_tiers": 2}, {}),
    }
    for name, param in [
        ("high_usage", {"usage": 1.7}),
        ("broad_waiver", {"waiver_scale": 0.5}),
        ("high_elasticity", {"elasticity": 1.8}),
        ("higher_prices", {"fee_scale": 1.25}),
    ]:
        comparisons[name] = (model.solve, param, param)
        comparisons[name + "_fixed"] = (model.baseline, param, param)
    seeds = [8, 17, 42]
    manifest = dict(
        disclaimer=DISCLAIMER,
        seeds=seeds,
        n=250,
        run_id=run_id,
        code_hash=code_hash("P02"),
        startup="warm, median of 3 in same process",
        command="python -m projects.P02.experiment",
        state="RUNNING",
        inputs={},
        versions={},
        exit_code=None,
    )
    write(folder / "run_manifest.json", manifest)
    stats, checks = [], []
    for seed in seeds:
        world, truth = make_world(manifest["n"], seed)
        data = model.generate(world, {})
        write(folder / f"{seed}_input.json", data)
        disk = read(folder / f"{seed}_input.json")
        manifest["inputs"][seed] = digest(dump(data))
        plans = {}
        for name, (fn, choose, score) in comparisons.items():
            spans = []
            for _ in range(3):
                start = perf_counter()
                result = fn(data, choose)
                spans.append(perf_counter() - start)
            manifest["versions"][name] = dict(choose=choose, score=score, method=fn.__name__)
            path = folder / f"{seed}_{name}.json"
            write(path, result)
            result = read(path)
            failures = audit.check(disk, result, choose)
            checks.append(dict(file=path.name, errors=failures))
            if failures:
                raise RuntimeError(failures)
            plans[name] = result, median(spans), score
        assert plans["joint"][0]["rows"] == plans["uncached"][0]["rows"]
        for name, (d, elapsed, cfg) in plans.items():
            test = model.evaluate(data, d, truth, cfg)
            ref = audit.recompute(disk, d["rows"], cfg, truth)
            if abs(test["kpi"] - ref) > 1.0e-6:
                raise ArithmeticError("Out-of-sample ledger mismatch")
            stats.append(
                dict(
                    seed=seed,
                    variant=name,
                    tiers=len(d["rows"]),
                    estimated=d["objective"],
                    actual=test["kpi"],
                    uptake=test["new_customers"],
                    waived=test["waived_ratio"],
                    solve_ms=1000 * elapsed,
                    examined=d["examined"],
                    disclaimer=DISCLAIMER,
                )
            )
    manifest.update(exit_code=0, state="VERIFIED", resources=resources())
    for key, obj in [("validator", checks), ("metrics", stats), ("run_manifest", manifest)]:
        write(folder / f"{key}.json", obj)
    with (folder / "study.csv").open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=stats[0])
        out.writeheader()
        out.writerows(stats)
    print(DISCLAIMER)
    print(folder, len(stats), "ledger comparisons")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
