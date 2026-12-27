"""Read-only diagnostics for the v1.1.0 component validators, not the final checksum gate."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from importlib import import_module
import json
from math import isclose
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[k] = "1"
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import lab  # noqa: F401

from retail_lab import integrated
from retail_lab.engine import DISCLAIMER, config, dump
from retail_lab.world import make_world

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 3601


def _input(pid, seed=SEED, overrides=None):
    model = import_module(f"projects.{pid}.model")
    cfg = config(model, "smoke", overrides or {})
    world, truth = make_world(cfg["n"], seed)
    data = model.generate(world, cfg)
    return model, data, cfg, truth


def _plain(x):
    return json.loads(dump(x))


def certificates():
    result = {}
    for index in range(1, 17):
        pid = f"P{index:02}"
        model, data, cfg, _ = _input(pid)
        check = import_module(f"projects.{pid}.audit").check
        base = _plain(model.baseline(data, cfg))
        better = _plain(model.solve(data, cfg))
        raw = _plain(data)
        if check(raw, base, cfg) or check(raw, better, cfg):
            raise ValueError(f"unmodified record rejected: {pid}")
        gap = better["objective"] - base["objective"]
        sham = dict(base, status="OPTIMAL", bound=base["objective"], gap=0)
        impossible = dict(sham, bound=base["objective"] - 1_000, gap=-999)
        result[pid] = {
            "unit": model.UNIT,
            "higher_feasible_forecast_by": round(gap, 8),
            "accepts_refuted_optimal_claim": gap > 1e-7 and not check(raw, sham, cfg),
            "accepts_impossible_bound_and_gap": not check(raw, impossible, cfg),
            "rejects_wrong_objective": bool(
                check(raw, dict(base, objective=base["objective"] + 1), cfg)
            ),
        }
    return result


def coordination():
    data = integrated.build("smoke", SEED, {})
    plans = integrated.coordinate(data)
    _, truth = make_world(data["n"], SEED)
    out = {}
    for method in ("joint", "repaired"):
        plan = _plain(plans[method])
        plan.update(integrated.settle(data, plan, truth))
        if integrated.check(data, plan):
            raise ValueError("original integrated decision invalid")
        altered = dict(
            simulated_net=plan["simulated_net"] + 1_000_000,
            simulated_spend=100_000_000,
            remaining_conflicts=99,
            peak_load=99,
            net=plan["net"] + 1,
        )
        out[method] = {
            "simulated_net": round(plan["simulated_net"], 8),
            "budget": data["budget"],
            "altered_fields_accepted_separately": [
                k for k, v in altered.items() if not integrated.check(data, {**plan, k: v})
            ],
        }
    return out


def reused_seed():
    # Compare the retained small sensitivity appendix to the later buffer experiment.
    item = json.loads((ROOT / "research/p04_audit/evidence.json").read_bytes())
    by_seed = {(a["seed"], a["capital_each"]): a for a in item["extra_seed_excluded_from_totals"]}
    matches = []
    with (ROOT / "research/p04_buffer/pairs.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            method = row["method"]
            seed = int(row["seed"])
            capital = float(row["planning_cap"]) / int(row["n"])
            trial = by_seed.get((seed, capital))
            if not trial or float(row["usage_multiplier"]) != 1:
                continue
            if row["decision_sha256"] == trial["decision_hashes"][method] and isclose(
                float(row["kpi"]), trial["methods"][method]["kpi"], abs_tol=1e-7
            ):
                matches.append(
                    {
                        "seed": seed,
                        "method": method,
                        "decision_hash": row["decision_sha256"],
                        "same_input_bytes": row["data_sha256"] == trial["input_hash"],
                    }
                )
    return matches


def scenario_changes():
    # Alter an evaluation-only setting, rerun from identical public randomness and compare decisions.
    changes = {
        "P04": {"util_shock": 1.1},
        "P08": {"correlation": 0.85},
        "P10": {"shock": -0.25},
        "P13": {"stress_pct": 60},
    }
    out = {}
    for pid, edits in changes.items():
        pairs = []
        for seed in (3601, 3602, 3603):
            stage = []
            for cfg_change in ({}, edits):
                model, data, cfg, truth = _input(pid, seed, cfg_change)
                plan = model.solve(data, cfg)
                score = model.evaluate(data, plan, truth, cfg)["kpi"]
                stage.append((sha256(dump(plan)).hexdigest(), score))
            pairs.append(
                (stage[0][0] == stage[1][0], not isclose(stage[0][1], stage[1][1], abs_tol=1e-7))
            )
        out[pid] = {
            "edits": edits,
            "n": len(pairs),
            "same_plan": sum(a for a, _ in pairs),
            "different_score": sum(b for _, b in pairs),
        }
    return out


def queue_checks():
    from projects.P09 import audit as validator
    from projects.P09.queueing import simulate
    from studies.verification.minute_ref import dispatch

    counts = dict(
        replayed=0,
        forecast_consistent=0,
        rework_consistent=0,
        input_order_invariant=0,
        no_anticipation=0,
        fixed_roster=0,
    )
    for seed in (3601, 3602, 3603):
        for delay in (0, 12):
            model, data, cfg, truth = _input("P09", seed, {"rework_delay": delay})
            _, shifted, shifted_cfg, _ = _input(
                "P09", seed, {"rework_delay": delay, "peak_shift": 2}
            )
            require = {i for i, v in enumerate(truth["u"]) if v < data["rework_pct"] / 100}
            for method in (model.baseline, model.solve, *model.EXTRA.values()):
                decision = method(data, cfg)
                shifts, rule = decision["shifts"], decision["strategy"]
                forecast = dispatch(data, shifts, rule, set())
                reference = dispatch(data, shifts, rule, require)
                observed = simulate(data, shifts, rule, require.__contains__)
                shuffled = dict(data, jobs=data["jobs"][::-1])
                reordered = simulate(shuffled, shifts, rule, require.__contains__)
                history = dict(data, jobs=[q for q in data["jobs"] if q["release"] < 325])
                prefix = simulate(history, shifts, rule, require.__contains__)

                def before(trace):
                    return [row for row in trace["rows"] if row["start"] < 325]

                counts["replayed"] += 1
                counts["forecast_consistent"] += (
                    decision["rows"] == forecast["rows"]
                    and decision["queue"] == forecast["queue"]
                    and decision["objective"] == forecast["on_time"]
                )
                counts["rework_consistent"] += observed == reference
                counts["input_order_invariant"] += reordered == reference
                counts["no_anticipation"] += before(prefix) == before(reference)
                counts["fixed_roster"] += shifts == method(shifted, shifted_cfg)["shifts"]
    # A feasibility-only replay has neither the declared strategy nor the hidden rework draw.
    toy = dict(
        staff=[3],
        rework_delay=0,
        long_wait=30,
        jobs=[
            dict(id=0, skill=0, minutes=20, release=0, due=60),
            dict(id=1, skill=0, minutes=10, release=0, due=14),
        ],
    )
    real = dispatch(toy, [0], "edf", {1})
    altered = dispatch(toy, [0], "edf", set())
    issues, _ = validator.replay(toy, [0], altered["rows"], altered["queue"], altered["rework"])
    return dict(
        counts=counts,
        toy={
            "on_time_required_rework": real["on_time"],
            "on_time_omitted_rework": altered["on_time"],
            "feasibility_replay_accepts_alternative": not issues,
            "note": "Feasibility-only replay has no external assertion of required rework.",
        },
    )


def collect():
    return dict(
        disclaimer=DISCLAIMER,
        scope="v1.1.0, smoke, component-level in-memory probes",
        seed=SEED,
        claims=certificates(),
        integrated=coordination(),
        p04_reuse=reused_seed(),
        altered_scoring=scenario_changes(),
        p09=queue_checks(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="write v1_findings.json in this folder"
    )
    args = parser.parse_args()
    output = json.dumps(collect(), ensure_ascii=False, allow_nan=False, indent=2)
    if args.write:
        (HERE / "v1_findings.json").write_text(output + "\n", encoding="utf-8")
    print(output)
