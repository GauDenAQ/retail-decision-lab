"""Replay the exploratory protocol and a separate break-even calibration exercise."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import time

import lab  # noqa: F401 - sets project imports and one numerical thread
import numpy as np
from scipy.stats import t

from studies.retention.audit import compare

from . import api, gates
from .population import NOTICE, POLICIES, SCENARIOS, SEEDS, UNIT

HERE = Path(__file__).resolve().parent
SUMMARY = HERE / "summary.json"
TRIALS = HERE / "by_seed.csv"
REPETITIONS = 64


def fingerprint():
    root = HERE.parents[1]
    files = [
        HERE / f
        for f in (
            "__init__.py",
            "api.py",
            "population.py",
            "gates.py",
            "experiment.py",
            "validator.py",
            "development.py",
            "PROTOCOL.md",
        )
    ]
    files += [root / "studies" / "retention" / f for f in ("cohort.py", "learner.py", "audit.py")]
    files += [root / "projects" / "P10" / f for f in ("learning.py", "model.py")]
    files.append(root / "src" / "retail_lab" / "world.py")
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(root).as_posix().encode())
        h.update(f.read_text(encoding="utf8").encode())
    return h.hexdigest()


def differences(values):
    x = np.asarray(values, float)
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    width = float(t.ppf(0.975, len(x) - 1) * sd / np.sqrt(len(x)))
    return dict(
        mean=mean,
        sd=sd,
        median=float(np.median(x)),
        p10=float(np.quantile(x, 0.1)),
        lo=float(x.min()),
        hi=float(x.max()),
        wins=int((x > 1e-8).sum()),
        ties=int((np.abs(x) <= 1e-8).sum()),
        losses=int((x < -1e-8).sum()),
        ci95=None if np.ptp(x) == 0 else [mean - width, mean + width],
    )


def null_check(record):
    """Post hoc calibration. Exact break-even on every planned action before fixed overhead."""
    rng = np.random.default_rng(np.random.SeedSequence([record["seed"], 29]))
    base = record["scenarios"]["stable"]["ledger"]
    width = max((r["block"] for r in base), default=-1) + 1
    first = {}
    for row in base:
        first.setdefault(row["block"], row["id"])
    count = {k: 0 for k in ("point", "lower95", "bounded95", "group")}
    for _ in range(REPETITIONS):
        coin = rng.integers(0, 2, width)
        u = rng.random(len(base))
        ledger = []
        for i, row in enumerate(base):
            b = row["block"]
            take = int(coin[b]) ^ int(row["id"] != first[b])
            # Control response probability 0.4. Incremental margin is exactly five.
            prob = 0.4 + take * 5 / row["margin"]
            ledger.append({**row, "treated": take, "response": int(u[i] < prob)})
        gate = gates.stop_rules(ledger)
        for key in count:
            count[key] += int(any(gate["open"][key]))
    return count


def mean(data, field):
    return float(np.mean([row[field] for row in data]))


def avg_stage(rows, key):
    data = [row[key] for row in rows]
    results = {k: mean(data, k) for k in data[0] if k != "groups"}
    results["groups"] = []
    for g in (0, 1):
        group = [r["groups"][g] for r in data]
        totals = {k: sum(r[k] for r in group) for k in group[0]}
        results["groups"].append(totals)
    return results


def gates_by_group(rows, masks):
    result = []
    for g in (0, 1):
        potential = [row["later"]["groups"][g]["target_net"] for row in rows]
        opened = [mask[g] for mask in masks]
        result.append(
            dict(
                opened=sum(opened),
                opened_negative=sum(v < 0 and flag for v, flag in zip(potential, opened)),
                closed_positive=sum(v > 0 and not flag for v, flag in zip(potential, opened)),
            )
        )
    return result


def summarize(cases):
    diag = [case["diagnostics"] for case in cases]
    evidence = [c["gate"]["evidence"]["all"] for c in cases]
    actual_net = [r["true_net_per_target"] for r in diag]
    obs = np.array([r["true_activity"] for r in diag])
    naive = np.array([r["naive_vs_rejected"] for r in diag])
    random = np.array([r["activity"]["mean"] for r in evidence])
    diagnostics = dict(
        target_net=float(np.mean(actual_net)),
        pilot_estimated_net=mean([r["net"] for r in evidence], "mean"),
        true_activity=float(obs.mean()),
        naive_vs_rejected=float(naive.mean()),
        randomized_estimate=float(random.mean()),
        naive_bias=float((naive - obs).mean()),
        randomized_bias=float((random - obs).mean()),
        naive_rmse=float(np.sqrt(np.mean((naive - obs) ** 2))),
        randomized_rmse=float(np.sqrt(np.mean((random - obs) ** 2))),
        normal_coverage=sum(e["net"]["normal_lower"] <= d for e, d in zip(evidence, actual_net)),
        bounded_coverage=sum(e["net"]["bounded_lower"] <= d for e, d in zip(evidence, actual_net)),
    )
    methods = {}
    for method in POLICIES:
        rows = [case["methods"][method] for case in cases]
        masks = [case["gate"]["open"][method] for case in cases]
        gap = [
            sum(max(0, g["target_net"]) for g in r["later"]["groups"]) - r["later"]["score"]
            for r in rows
        ]
        methods[method] = dict(
            total=mean(rows, "score"),
            realized=mean(rows, "realized"),
            harmful=mean(rows, "harmful"),
            realized_backfire=mean(rows, "realized_backfire"),
            negative_total=sum(r["score"] < 0 for r in rows),
            pilot=avg_stage(rows, "pilot"),
            later=avg_stage(rows, "later"),
            any_open=sum(any(flag) for flag in masks),
            both_open=sum(all(flag) for flag in masks),
            opened_negative=sum(r["later"]["score"] < 0 for r in rows),
            closed_positive=sum(
                not any(f) and c["methods"]["immediate"]["later"]["score"] > 0
                for c, f in zip(cases, masks)
            ),
            group_decisions=gates_by_group(rows, masks),
            later_gap_if_group_effects_known=float(np.mean(gap)),
            vs_immediate=differences(
                [r["score"] - c["methods"]["immediate"]["score"] for r, c in zip(rows, cases)]
            ),
            vs_none=differences([r["score"] for r in rows]),
        )
    return dict(diagnostics=diagnostics, methods=methods)


def run_development():
    per_seed = []
    cases = {name: [] for name in SCENARIOS}
    null = []
    for seed in SEEDS:
        record = json.loads(json.dumps(api.run(seed), allow_nan=False))
        errors = api.audit(record)
        if errors:
            raise ValueError((seed, errors))
        null.append(null_check(record))
        for name, case in record["scenarios"].items():
            cases[name].append({k: v for k, v in case.items() if k != "ledger"})
            for method, v in case["methods"].items():
                gate = case["gate"]["open"][method]
                per_seed.append(
                    dict(
                        notice=NOTICE,
                        seed=seed,
                        scenario=name,
                        policy=method,
                        input_hash=record["input_hash"],
                        low_open=int(gate[0]),
                        high_open=int(gate[1]),
                        score=v["score"],
                        realized=v["realized"],
                        harmful=v["harmful"],
                        observed_backfire=v["realized_backfire"],
                        **{
                            f"{part}_{field}": v[part][field]
                            for part in ("pilot", "later")
                            for field in (
                                "score",
                                "contacts",
                                "overhead",
                                "total_cost",
                                "harmful",
                                "realized_backfire",
                                "unprofitable",
                            )
                        },
                    )
                )
    checks = {}
    for policy in null[0]:
        rates = [counts[policy] / REPETITIONS for counts in null]
        intervals = differences(rates)
        checks[policy] = dict(
            opened=sum(counts[policy] for counts in null),
            proportion=intervals["mean"],
            by_seed_ci95=intervals["ci95"],
            by_seed=[r[policy] for r in null],
        )
    summary = dict(
        notice=NOTICE,
        unit=UNIT,
        code=fingerprint(),
        seeds=list(SEEDS),
        posthoc_break_even=dict(repeats_per_seed=REPETITIONS, results=checks),
        scenarios={k: summarize(rows) for k, rows in cases.items()},
    )
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=per_seed[0], lineterminator="\n")
    writer.writeheader()
    for row in per_seed:
        writer.writerow({k: (f"{v:.6f}" if type(v) is float else v) for k, v in row.items()})
    return summary, stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="First write only")
    args = parser.parse_args()
    if args.record and (SUMMARY.exists() or TRIALS.exists()):
        raise FileExistsError("Pilot evidence already exists")
    start = time.perf_counter()
    result, rows = run_development()
    if args.record:
        with SUMMARY.open("x", encoding="utf8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        with TRIALS.open("x", encoding="utf8", newline="") as f:
            f.write(rows)
    compare(json.loads(SUMMARY.read_text(encoding="utf8")), result)
    if TRIALS.read_text(encoding="utf8") != rows:
        raise ValueError("Per-seed decisions or scores differ")
    print(NOTICE)
    print(
        f"Verified {len(SEEDS)} seeds, {len(SCENARIOS)} regimes, "
        f"{len(POLICIES)} policies in {time.perf_counter() - start:.3f}s."
    )
    for key, case in result["scenarios"].items():
        print(key, case["methods"]["lower95"]["vs_immediate"])


if __name__ == "__main__":
    main()
