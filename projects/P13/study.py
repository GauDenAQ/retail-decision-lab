"""Development-only, reproducible sensitivity and computational profile."""

from __future__ import annotations

import csv
import statistics
import time

from extensions.runner import execute
from retail_lab.engine import DISCLAIMER, ROOT, new_run, read, write
from . import model

SEEDS = (42, 43, 44, 45, 46)
CASES = {
    "default": {},
    "half_trips": {"visits_pct": 12},
    "idle_cost": {"holding": 3},
    "low_demand": {"stress_pct": 60},
    "surge": {"stress_pct": 160},
    "expensive_visit": {"trip_cost": 100},
    "high_penalty": {"penalty": 40},
}


def _plain_convolution(cost, budget):
    """Scalar reference with the same tie rule and reconstruction as _allocate."""
    n, width = cost.shape
    costs = cost.tolist()
    b = min(budget, n * (width - 1))
    frontier = [0] + [model.INF] * b
    trace = []
    for i, row in enumerate(costs):
        after = [model.INF] * (b + 1)
        record = [0] * (b + 1)
        for j in range(min((i + 1) * (width - 1), b) + 1):
            for used in range(min(width - 1, j) + 1):
                alt = frontier[j - used] + row[used]
                if alt < after[j]:
                    after[j] = alt
                    record[j] = used
        trace.append(record)
        frontier = after
    best = min(frontier)
    j = frontier.index(best)
    counts = [0] * n
    for i in range(n - 1, -1, -1):
        counts[i] = trace[i][j]
        j -= counts[i]
    return best, counts


def _profile(data):
    prices, _, _ = model._policies(data, len(data["forecast"][0]))
    kernels = {"scalar": _plain_convolution, "numpy": model._allocate}
    trials = {k: [] for k in kernels}
    # Warm-up once. Then alternate order for the six pairs.
    for iteration in range(7):
        answers = []
        for key in list(kernels)[:: (-1 if iteration % 2 else 1)]:
            t0 = time.perf_counter()
            value, allocation = kernels[key](prices, data["visits"])
            duration = time.perf_counter() - t0
            answers.append((value, list(allocation)))
            if iteration:
                trials[key].append(duration)
        if answers[0] != answers[1]:
            raise ArithmeticError("Cost or allocation changed")
    return {
        "notice": DISCLAIMER,
        "kernel": "network visit budget allocation",
        "profile": "standard",
        "seed": 42,
        "objective": -int(answers[0][0]),
        "samples_s": trials,
        "median_ms": {name: statistics.median(values) * 1000 for name, values in trials.items()},
    }


def main():
    root = new_run("P13_development")
    print(DISCLAIMER, root.relative_to(ROOT), flush=True)
    rows = []
    for label, params in CASES.items():
        for seed in SEEDS:
            result = execute(
                "P13", "standard", seed, params, root / label / str(seed), "development"
            )
            for method, metrics in result["methods"].items():
                keys = [
                    "objective",
                    "kpi",
                    "trips",
                    "empty_trips",
                    "transport_k",
                    "holding_k",
                    "shortage_bundles",
                    "shortage_cost_k",
                    "terminal_shortfall_bundles",
                    "terminal_cost_k",
                    "average_idle_k",
                    "fill_rate",
                    "forecast_mae",
                    "constant_mae",
                    "runtime_s",
                ]
                rows.append(
                    dict(
                        case=label,
                        seed=seed,
                        method=method,
                        **{k: metrics[k] for k in keys},
                        violations=result["violations"],
                        notice=DISCLAIMER,
                    )
                )
        print(label, "complete", flush=True)
    with (root / "development.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = _profile(read(root / "default" / "42" / "P13" / "input.json"))
    write(root / "timing.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
