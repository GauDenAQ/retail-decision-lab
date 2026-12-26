"""Development only. Compare policies under the SAME actual cash-flow convention."""

import csv
import math
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from retail_lab import DISCLAIMER
from retail_lab.engine import code_hash, config, digest, dump, execute, read, write
from retail_lab.world import make_world

from . import audit, model
from .funding import selected_clients


def run():
    base = Path("runs") / ("solver_P03_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    base.mkdir(parents=True)
    rows = []
    scenarios = {
        "default": {},
        "tight": {"budget_bp": 2.5},
        "wide": {"budget_bp": 10.0},
        "inversion": {"curve_bp": -80.0},
        "market_up": {"market_bp": 120.0},
        "low_spread": {"spread_bp": 65.0},
        "less_sensitive": {"sensitivity": 0.55},
    }
    for seed in (17, 42, 59):
        for name, overrides in scenarios.items():
            folder = base / f"{seed}_{name}"
            s = execute("P03", "small", seed, folder, overrides, mode="sensitivity")
            a = s["methods"]["solve"]
            if name == "default":
                reference = s["methods"]["baseline"]["kpi"]
            rows.append(
                dict(
                    seed=seed,
                    scenario=name,
                    status=a["status"],
                    forecast=a["objective"],
                    kpi=a["kpi"],
                    time_s=a["runtime_s"],
                    reserved_k=a["reserved_k"],
                    baseline=s["methods"]["baseline"]["kpi"],
                    violations=s["violations"],
                )
            )
        cfg = config(model, "small")
        w, truth = make_world(cfg["n"], seed)
        actual = model.generate(w, cfg)
        for name in ("ignore_shift", "ignore_natural_cost", "flat_curve"):
            if name == "ignore_shift":
                assumption = model.generate(w, dict(cfg, shift=0.0))
            elif name == "flat_curve":
                assumption = model.generate(w, dict(cfg, curve_bp=0.0))
            else:
                assumption = deepcopy(actual)
                for q in assumption["choices"]:
                    estimates = selected_clients(actual, {"rows": [q]})
                    q["value"] += math.fsum(f["p0"] * f["reserve"] for _, _, f in estimates)
            # Hold budget, principal limits, dates, and latent effects fixed. Only predictions differ.
            start = time.perf_counter()
            decision = model.solve(assumption, cfg)
            elapsed = time.perf_counter() - start
            f = [x for _, _, x in selected_clients(actual, decision)]
            checkable = dict(
                decision,
                objective=math.fsum(x["value"] for x in f),
                status="FEASIBLE",
                bound=None,
                gap=None,
            )
            folder = base / f"{seed}_{name}" / "P03"
            folder.mkdir(parents=True)
            write(folder / "config.json", cfg)
            write(folder / "input.json", actual)
            write(folder / "forecast.json", assumption)
            write(folder / "predicted.json", decision)
            write(folder / "repriced.json", checkable)
            errors = audit.check(read(folder / "input.json"), read(folder / "repriced.json"), cfg)
            if errors:
                raise RuntimeError(errors)
            a = model.evaluate(actual, checkable, truth, cfg)
            write(folder / "metrics.json", a)
            write(folder / "validator.json", {"issues": errors, "violations": len(errors)})
            write(
                folder / "run_manifest.json",
                dict(
                    disclaimer=DISCLAIMER,
                    project="P03",
                    profile="small",
                    seed=seed,
                    code_hash=code_hash("P03"),
                    data_hash=digest(dump(actual)),
                    mode=name,
                    command="python -m projects.P03.experiment",
                    exit_code=0,
                ),
            )
            rows.append(
                dict(
                    seed=seed,
                    scenario=name,
                    status=checkable["status"],
                    forecast=checkable["objective"],
                    kpi=a["kpi"],
                    time_s=elapsed,
                    reserved_k=a["reserved_k"],
                    baseline=reference,
                    violations=len(errors),
                )
            )
    with (base / "study.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(DISCLAIMER)
    print(base)
    for row in rows:
        print(
            row["seed"],
            row["scenario"],
            *(round(row[k], 3) for k in ("forecast", "kpi", "baseline", "reserved_k")),
        )


if __name__ == "__main__":
    run()
