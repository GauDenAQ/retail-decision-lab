"""Decompose why the same fixed safety stock wins or loses on new populations."""

from pathlib import Path
import csv
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import lab  # noqa: E402, F401
from extensions.runner import execute, new_run, read, write, DISCLAIMER, version  # noqa: E402

HERE = Path(__file__).resolve().parent
SEEDS = range(2501, 2521)
LEVELS = (60, 100, 160)


def contrast(methods):
    base, extra = methods["solve"], methods["buffered"]
    if any(base[k] != extra[k] for k in ("trips", "transport_k", "demand_bundles")):
        raise ValueError("Different schedule costs or demand")
    for plan in [base, extra]:
        if -plan["kpi"] != plan["transport_k"] + plan["idle_bundle_days"] + 12 * (
            plan["shortage_bundles"] + plan["terminal_shortfall_bundles"]
        ):
            raise ValueError("Cost reconciliation")
    carry = extra["holding_k"] - base["holding_k"]
    lost = base["shortage_bundles"] - extra["shortage_bundles"]
    residual = base["terminal_shortfall_bundles"] - extra["terminal_shortfall_bundles"]
    benefit = extra["kpi"] - base["kpi"]
    if min(carry, lost, residual) < 0 or benefit != 12 * (lost + residual) - carry:
        raise ValueError("Inconsistent incremental costs")
    return dict(
        additional_holding=carry,
        avoided_unmet=lost,
        avoided_terminal=residual,
        benefit=benefit,
        original_cost=-base["kpi"],
        buffered_cost=-extra["kpi"],
        periodic_cost=-methods["baseline"]["kpi"],
    )


def summarize(rows):
    count = sum(r["avoided_unmet"] + r["avoided_terminal"] for r in rows)
    delta = [r["benefit"] for r in rows]
    return dict(
        n=len(rows),
        mean=statistics.mean(delta),
        sd=statistics.stdev(delta),
        worst=min(delta),
        best=max(delta),
        wins=sum(x > 0 for x in delta),
        ties=delta.count(0),
        losses=sum(x < 0 for x in delta),
        mean_hold=statistics.mean(r["additional_holding"] for r in rows),
        mean_avoided=count / len(rows),
        break_even=sum(r["additional_holding"] for r in rows) / count if count else None,
    )


def main():
    output = new_run("p13_followup")
    print(output.name, flush=True)
    pairs = []
    for seed in SEEDS:
        locked = None
        for level in LEVELS:
            base = output / f"s{seed}-d{level}"
            scores = execute("P13", "standard", seed, {"stress_pct": level}, base, mode="followup")
            folder = base / "P13"
            meta = read(folder / "run_manifest.json")
            if meta["state"] != "VERIFIED" or scores["violations"]:
                raise ValueError((seed, level))
            snapshot = (meta["data_hash"], meta["decisions"])
            if locked is not None and locked != snapshot:
                raise ValueError("An outcome setting changed a decision")
            locked = snapshot
            data = read(folder / "input.json")
            caps = dict(zip(data["ids"], data["capacities"], strict=True))
            a, b = [read(folder / (m + ".json"))["rows"] for m in ("solve", "buffered")]
            if [{**r, "target": min(caps[r["id"]], r["target"] + 2)} for r in a] != b:
                raise ValueError("Visits or target levels differ")
            pairs.append(
                dict(
                    seed=seed,
                    demand_pct=level,
                    **contrast(scores["methods"]),
                    input_hash=meta["data_hash"],
                    **meta["decisions"],
                )
            )
    with (HERE / "pairs.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=pairs[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(pairs)
    summary = {
        str(level): summarize([r for r in pairs if r["demand_pct"] == level]) for level in LEVELS
    }
    write(
        HERE / "summary.json",
        dict(
            disclaimer=DISCLAIMER,
            run=output.name,
            code_hash=version("P13"),
            unit="nghìn đồng / 14 ngày",
            groups=summary,
        ),
    )
    print(summary)


if __name__ == "__main__":
    main()
