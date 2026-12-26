"""Separate exploratory study of the frozen P09 policies. Run as a module."""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from statistics import fmean
import sys
import time

if __name__ == "__main__":
    for env in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[env] = "1"

from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retail_lab.benchmark import summarize
from retail_lab.engine import DISCLAIMER, code_hash, config, digest, dump, read, resources
from retail_lab.world import make_world
from projects.P09 import audit, model, queueing

from .trace import verified

SEEDS = tuple(range(2201, 2221))
SCENARIOS = {"normal": 0, "early": -2}
STRATEGIES = ("fifo", "edf", "slack")
POLICIES = [f"{s}_{p}" for s in ("fixed", "roster") for p in STRATEGIES]
METRICS = ("on_time", "late_completed", "backlog", "p95_wait_min", "long_wait_count")
PAIRS = {
    "schedule_fifo": ("roster_fifo", "fixed_fifo"),
    "schedule_edf": ("roster_edf", "fixed_edf"),
    "schedule_slack": ("roster_slack", "fixed_slack"),
    "edf_fixed": ("fixed_edf", "fixed_fifo"),
    "edf_roster": ("roster_edf", "roster_fifo"),
    "slack_vs_edf_fixed": ("fixed_slack", "fixed_edf"),
    "slack_vs_edf_roster": ("roster_slack", "roster_edf"),
    "roster_edf_vs_start": ("roster_edf", "fixed_fifo"),
    "roster_slack_vs_start": ("roster_slack", "fixed_fifo"),
}


def decomposition(y: dict[str, int]) -> dict:
    """Contrast same-day outcomes; allocate interactions equally for attribution."""
    if set(y) != set(POLICIES):
        raise ValueError("Incomplete policy set")
    e = {label: y[left] - y[right] for label, (left, right) in PAIRS.items()}
    e["interaction_edf"] = e["schedule_edf"] - e["schedule_fifo"]
    e["interaction_slack_edf"] = e["schedule_slack"] - e["schedule_edf"]
    e["roster_share_edf"] = (e["schedule_fifo"] + e["schedule_edf"]) / 2
    e["dispatch_share_edf"] = (e["edf_fixed"] + e["edf_roster"]) / 2
    if e["roster_share_edf"] + e["dispatch_share_edf"] != e["roster_edf_vs_start"]:
        raise ValueError("Attribution does not reconcile")
    return e


def evaluate(data, shifts, rule, truth):
    """Save a digest for each full trace, checking time, eligibility, and choices."""
    def reveal(i):
        return bool(truth["u"][i] < data["rework_pct"] / 100)

    outcome = queueing.simulate(data, shifts, rule, reveal)
    ontime = verified(data, shifts, rule, reveal, outcome)
    errors, stats = audit.replay(data, shifts, outcome["rows"], outcome["queue"], outcome["rework"])
    if errors or stats["kpi"] != len(ontime):
        raise ValueError(str(errors) or "inconsistent counts")
    return {**{k: stats[k] for k in METRICS}, "trace_sha256": digest(dump(outcome))}, ontime


def run_day(seed: int, scenario: str) -> tuple:
    cfg = config(model, "standard", {"peak_shift": SCENARIOS[scenario]})
    world, truth = make_world(cfg["n"], seed)
    d = model.generate(world, cfg)
    # The roster builder has no access to today's arrivals, deadlines, or rework.
    fixed = model.fixed_shifts(d["staff"])
    roster, status, _ = model.optimize_shifts(d["staff"], d["history"], cfg["seconds"])
    if status != "OPTIMAL":
        raise RuntimeError(f"Unexpected roster solver status {status}")
    if len(roster) != len(fixed) or len(roster) != len(d["staff"]):
        raise ValueError("Inconsistent headcounts")
    identity = digest(dump([d, truth["u"]]))
    rows, served, scores = [], {}, {}
    for block, shifts in (("fixed", fixed), ("roster", roster)):
        for policy in STRATEGIES:
            label = f"{block}_{policy}"
            metrics, ids = evaluate(d, shifts, policy, truth)
            scores[label] = metrics["on_time"]
            served[label] = ids
            rows.append(dict(
                scenario=scenario, seed=seed, policy=label, early=shifts.count(0),
                late=shifts.count(1), **metrics, input_sha256=identity,
            ))
    if digest(dump([d, truth["u"]])) != identity:
        raise ValueError("Data mutation")
    effects = dict(scenario=scenario, seed=seed, **decomposition(scores))
    edf_only = served["roster_edf"] - served["roster_slack"]
    slack_only = served["roster_slack"] - served["roster_edf"]
    for name, cases in (("edf_only", edf_only), ("slack_only", slack_only)):
        jobs = [row for row in d["jobs"] if row["id"] in cases]
        effects[name] = len(jobs)
        effects[name + "_short"] = sum(j["minutes"] <= 20 for j in jobs)
        effects[name + "_long"] = sum(j["minutes"] > 30 for j in jobs)
        effects[name + "_medium"] = sum(20 < j["minutes"] <= 30 for j in jobs)
    if len(slack_only) - len(edf_only) != effects["slack_vs_edf_roster"]:
        raise ValueError("Case-level difference mismatch")
    return rows, effects


def summary(rows: list[dict], effects: list[dict]) -> dict:
    """The sampling unit is one simulated day, not one service request."""
    report = {}
    for scenario in SCENARIOS:
        contrasts = [e for e in effects if e["scenario"] == scenario]
        if sorted(e["seed"] for e in contrasts) != list(SEEDS):
            raise ValueError("Missing or duplicate day")
        info = {}
        for policy in POLICIES:
            group = [r for r in rows if r["policy"] == policy and r["scenario"] == scenario]
            if sorted(r["seed"] for r in group) != list(SEEDS):
                raise ValueError("Missing paired observation")
            info[policy] = {
                key: round(fmean(r[key] for r in group), 4) for key in ("early", "late", *METRICS)
            }
        means, totals = {}, {}
        for key in contrasts[0]:
            if key in {"scenario", "seed"}:
                continue
            if key.startswith(("edf_only", "slack_only")):
                totals[key] = sum(e[key] for e in contrasts)
            else:
                values = summarize([e[key] for e in contrasts])
                means[key] = {
                    k: [round(x, 6) for x in v] if isinstance(v, list) else round(v, 6)
                    for k, v in values.items()
                }
        report[scenario] = dict(metrics=info, contrasts=means, case_totals=totals)
    return report


def csv_text(rows: list[dict]) -> str:
    from io import StringIO

    buf = StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=[*rows[0], "notice"], lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow(dict(**r, notice=DISCLAIMER))
    return buf.getvalue()


def study() -> dict:
    prior = read(ROOT / "reports/evaluation.json")["projects"]["P09"]
    current_hash = code_hash("P09")
    if current_hash != prior["code_hash"] or set(prior["seeds"]) & set(SEEDS):
        raise ValueError("Changed P09 source or reused holdout seed")
    started, cpu = time.perf_counter(), time.process_time()
    rows, effects = [], []
    with threadpool_limits(limits=1):
        for scenario in SCENARIOS:
            for seed in SEEDS:
                outcomes, comparisons = run_day(seed, scenario)
                rows.extend(outcomes)
                effects.append(comparisons)
                if (resources()["process_peak_MiB"] or 0) >= 1024:
                    raise RuntimeError("Memory budget reached")
    report = dict(
        disclaimer=DISCLAIMER, source_hash=current_hash,
        scripts={p.name: digest(p.read_text(encoding="utf-8").encode()) for p in sorted(HERE.glob("*.py"))},
        seeds=SEEDS, base_config=config(model, "standard"), peak_shift=SCENARIOS,
        traces_checked=len(rows), comparisons=summary(rows, effects),
    )
    results = {
        "summary.json": json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        "days.csv": csv_text(rows), "effects.csv": csv_text(effects),
    }
    print(DISCLAIMER)
    print(f"Checked {len(rows)} traces. Wall {time.perf_counter()-started:.3f}s, CPU {time.process_time()-cpu:.3f}s")
    print(resources())
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true", help="Write results only when no files exist")
    args = parser.parse_args()
    results = study()
    if args.record:
        if any((HERE / name).exists() for name in results):
            raise FileExistsError("Refusing to replace the original comparison")
        for name, text in results.items():
            with (HERE / name).open("x", encoding="utf-8", newline="") as f:
                f.write(text)
    for name, text in results.items():
        if (HERE / name).read_text(encoding="utf-8") != text:
            raise ValueError(f"Replay differs for {name}. Inspect solver versions and tie choices.")
    print("All three records agree.")


if __name__ == "__main__":
    main()
