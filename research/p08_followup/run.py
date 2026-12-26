"""Nested-history study. Run from the repository root with python -m research.p08_followup.run."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path
from statistics import fmean

if __name__ == "__main__":
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from projects.P08 import audit, model
from retail_lab.benchmark import summarize
from retail_lab.engine import DISCLAIMER, code_hash, config, digest, dump, resources
from retail_lab.world import make_world

SEEDS = tuple(range(2401, 2421))
SIZES = (220, 800)
TEST_N = 1200
METHODS = {"baseline": model.baseline, "mean_only": model.mean_only, "solve": model.solve}
METRICS = ("profit", "fee", "cvar", "penalty", "kpi", "breaches")


def tail(values, alpha):
    """Descending empirical average, including a fractional observation at the boundary."""
    v = np.asarray(values, dtype=float)
    if not 0 < alpha < 1 or v.ndim != 1 or not len(v) or not np.isfinite(v).all():
        raise ValueError("bad loss sample")
    v = np.sort(v)[::-1]
    mass = (1 - alpha) * len(v)
    weights = np.clip(mass - np.arange(len(v)), 0, 1)
    return float(weights @ v / mass)


def checked_score(data, decision, shocks, *, training=False):
    """Recompute the unpenalized and risk-adjusted scores separately from model.performance."""
    c = data["settings"]
    w = np.array([row["weight"] for row in decision["rows"]])
    # A different reduction order from the model's matrix-vector product.
    losses = np.sum(shocks * w, axis=1)
    amount = c["fund"]
    fee = amount * c["fee"] / 100 * np.maximum(w - data["old"], 0).sum()
    profit = amount * math.fsum(np.sum((data["pre"] - shocks) * w, axis=1)) / len(shocks) - fee
    risk = tail(losses, c["alpha"]) * amount
    penalty = c["penalty"] * risk
    breaches = int((losses > c["loss_limit"]).sum())
    compare = model.performance(data, w, shocks)
    expected_metrics = dict(profit=profit, fee=fee, cvar=risk, kpi=profit - penalty)
    if training:
        # At a binding LP constraint, a different summation order may differ by one ULP.
        # Training feasibility uses the original P08 auditor's tolerance. No tolerance
        # is applied when counting out-of-sample breaches.
        if max(losses) > c["loss_limit"] + 1e-8:
            raise ValueError("infeasible training losses")
    else:
        expected_metrics["exceedance"] = breaches / len(losses)
    for k, expected in expected_metrics.items():
        if not math.isclose(compare[k], expected, abs_tol=1e-8, rel_tol=1e-10):
            raise ValueError(f"score mismatch for {k}")
    return dict(
        profit=float(profit),
        fee=float(fee),
        cvar=risk,
        penalty=penalty,
        kpi=float(profit - penalty),
        breaches=breaches,
    )


def plan(world):
    """Fit and audit all decisions. No access to the hidden random stream."""
    full = model.generate(world, config(model, "standard"))
    plans = []
    for size, profile in zip(SIZES, ("small", "standard"), strict=True):
        c = config(model, profile)
        if (c["n"], c["alpha"], c["train_corr"], c["correlation"], c["penalty"]) != (
            size,
            0.95,
            0.38,
            0.60,
            0.45,
        ):
            raise ValueError("P08 defaults changed")
        data = {**full, "loss": full["loss"][:size], "settings": c}
        plain = json.loads(dump(data))
        for name, solver in METHODS.items():
            decision = json.loads(dump(solver(data, c)))
            issues = audit.check(plain, decision, c)
            if issues or decision["method"] not in ("fixed", "mean_lp", "cvar_lp"):
                raise ValueError(
                    f"{size} {name} failed training audit {issues} {decision['status']}"
                )
            plans.append((name, data, decision))
    return plans


def trial(seed):
    world, truth = make_world(SIZES[1], seed)
    plans = plan(world)
    full = plans[-1][1]
    c = full["settings"]
    test = model.shocks(truth["rng"], TEST_N, c["correlation"], full["keys"])
    test_id = digest(dump(test))
    rows = []
    for name, data, decision in plans:
        fit = checked_score(data, decision, data["loss"], training=True)
        outcome = checked_score(data, decision, test)
        rows.append(
            dict(
                seed=seed,
                history=len(data["loss"]),
                method=name,
                train_cvar=fit["cvar"],
                train_kpi=fit["kpi"],
                **outcome,
                test_id=test_id,
            )
        )
    # Separate diagnostic for a fixed portfolio. The reference is not a third training sample.
    reference = np.concatenate(
        [
            model.shocks(truth["rng"], TEST_N, c["train_corr"], full["keys"]) @ full["old"]
            for _ in range(10)
        ]
    )
    ref = tail(reference, c["alpha"]) * c["fund"]
    for r in rows:
        r["fixed_reference"] = ref if r["method"] == "baseline" else None
    return rows


def summary(rows):
    by = {(r["seed"], r["history"], r["method"]): r for r in rows}
    required = {(s, n, m) for s in SEEDS for n in SIZES for m in METHODS}
    if len(rows) != len(required) or set(by) != required:
        raise ValueError("missing or duplicate pair")
    report = dict(
        disclaimer=DISCLAIMER,
        seeds=SEEDS,
        unit=model.UNIT,
        test_n=TEST_N,
        reference_n=10 * TEST_N,
        settings=config(model, "standard"),
        code_hash=code_hash("P08"),
        means={},
        versus={},
        ranks={},
    )
    small, large = SIZES
    for n in SIZES:
        report["means"][str(n)] = {
            m: {k: fmean(by[s, n, m][k] for s in SEEDS) for k in METRICS} for m in METHODS
        }
        report["ranks"][str(n)] = sorted(METHODS, key=lambda m: -report["means"][str(n)][m]["kpi"])
        report["versus"][str(n)] = {
            m: summarize([by[s, n, "solve"]["kpi"] - by[s, n, m]["kpi"] for s in SEEDS])
            for m in ("baseline", "mean_only")
        }
    changes = []
    for seed in SEEDS:
        a, b = [by[seed, n, "baseline"] for n in SIZES]
        if (
            a["fixed_reference"] != b["fixed_reference"]
            or any(a[k] != b[k] for k in METRICS)
            or len({by[seed, n, m]["test_id"] for m in METHODS for n in SIZES}) != 1
        ):
            raise ValueError("non-paired trial")
        delta = dict(seed=seed)
        for n in SIZES:
            fixed = by[seed, n, "baseline"]
            delta[f"mae_{n}"] = abs(fixed["train_cvar"] - fixed["fixed_reference"])
            delta[f"vs_fixed_{n}"] = by[seed, n, "solve"]["kpi"] - fixed["kpi"]
        for k in METRICS:
            delta[k] = by[seed, large, "solve"][k] - by[seed, small, "solve"][k]
        delta["error_reduction"] = delta["mae_220"] - delta["mae_800"]
        changes.append(delta)
    report["mean_absolute_error"] = {str(n): fmean(x[f"mae_{n}"] for x in changes) for n in SIZES}
    report["changes"] = {
        k: summarize([x[k] for x in changes]) for k in (*METRICS, "error_reduction")
    }
    report["overtake_fixed"] = [
        x["seed"] for x in changes if x["vs_fixed_220"] < -1e-8 and x["vs_fixed_800"] > 1e-8
    ]
    report["fall_behind_fixed"] = [
        x["seed"] for x in changes if x["vs_fixed_800"] < -1e-8 and x["vs_fixed_220"] > 1e-8
    ]
    report["worst"] = min(changes, key=lambda x: x["kpi"])
    return report


def run(out):
    start = time.perf_counter()
    original = code_hash("P08")
    with threadpool_limits(limits=1):
        rows = [row for seed in SEEDS for row in trial(seed)]
        report = summary(rows)
    if report["code_hash"] != original:
        raise ValueError("P08 changed while running")
    report.update(
        wall_s=round(time.perf_counter() - start, 4),
        peak_MiB=resources()["process_peak_MiB"],
        threads_requested=1,
    )
    out.mkdir(parents=True, exist_ok=False)
    with (out / "results.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8"
    )
    print(DISCLAIMER)
    print(report["changes"]["kpi"], report["wall_s"], report["peak_MiB"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True, help="new directory for both outputs")
    run(parser.parse_args().out)
