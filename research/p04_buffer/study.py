"""Explore reserved headroom on fresh simulated populations. No model selection."""

from pathlib import Path
import argparse
import csv
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import lab  # noqa: E402, F401
from retail_lab.engine import DISCLAIMER, execute, new_run, read, write, code_hash, digest, dump  # noqa: E402

HERE = Path(__file__).resolve().parent
SEEDS = range(2301, 2321)
RESERVES = (0, 1, 5, 10)
SHOCKS = (1.0, 1.1)
METHODS = ("baseline", "density", "solve")


def grid():
    for seed in SEEDS:
        for reserve in RESERVES:
            for shock in SHOCKS:
                yield seed, reserve, shock, f"s{seed}-b{reserve}-u{round(shock * 100)}"


def generate():
    path = new_run("p04_buffer")
    print(path.name, flush=True)
    for seed, reserve, shock, label in grid():
        params = {"capital_each": 55 * (100 - reserve) / 100, "util_shock": shock}
        execute("P04", "standard", seed, path / label, params, mode="followup")
        if reserve == 10 and shock == 1.1:
            print("Completed", seed, flush=True)
    return path


def combine(path):
    from research.p04_audit.audit import audit

    rows, best, people, decisions = [], {}, {}, {}
    for seed, reserve, shock, label in grid():
        folder = path / label / "P04"
        check = audit(folder)
        meta = read(folder / "run_manifest.json")
        report = read(folder / "metrics.json")
        cfg = read(folder / "config.json")
        expected = 55 * (100 - reserve) / 100
        if (
            meta["profile"] != "standard"
            or check["seed"] != seed
            or check["capital_each"] != expected
            or cfg["util_shock"] != shock
            or meta["state"] != "VERIFIED"
            or report["violations"]
            or meta["code_hash"] != code_hash("P04")
        ):
            raise ValueError(label)
        data = read(folder / "input.json")
        for field in ("region_cap", "capital_cap"):
            del data[field]
        population = digest(dump(data))
        if people.setdefault(seed, population) != population:
            raise ValueError("Different customers or offers")
        for method in METHODS:
            key = (seed, method, reserve)
            fingerprint = meta["decisions"][method]
            if decisions.setdefault(key, fingerprint) != fingerprint:
                raise ValueError("A scoring-only shock changed a decision")
            result = check["methods"][method]
            base_key = (seed, method, shock)
            if reserve == 0:
                best[base_key] = result["kpi"]
            rows.append(
                dict(
                    seed=seed,
                    reserve_pct=reserve,
                    usage_multiplier=shock,
                    method=method,
                    n=check["n"],
                    original_cap=check["original_cap"],
                    planning_cap=check["capital_cap"],
                    original_excess=result["excess_original"],
                    kpi_change=result["kpi"] - best[base_key],
                    kpi=result["kpi"],
                    realized_capital=result["realized_capital"],
                    planned_capital=result["planned_capital"],
                    realized_loss=result["realized_loss"],
                    status=report["methods"][method]["status"],
                    decision_sha256=fingerprint,
                    data_sha256=meta["data_hash"],
                    population_sha256=population,
                )
            )
    groups = []
    for method in METHODS:
        for shock in SHOCKS:
            for reserve in RESERVES:
                subset = [
                    r
                    for r in rows
                    if (r["method"], r["usage_multiplier"], r["reserve_pct"])
                    == (method, shock, reserve)
                ]
                if len(subset) != len(SEEDS):
                    raise ValueError("incomplete")
                excess = [r["original_excess"] for r in subset]
                delta = [r["kpi_change"] for r in subset]
                groups.append(
                    dict(
                        method=method,
                        usage_multiplier=shock,
                        reserve_pct=reserve,
                        breaches=sum(x > 1e-7 for x in excess),
                        max_excess=max(excess),
                        mean_kpi=statistics.mean(r["kpi"] for r in subset),
                        mean_delta=statistics.mean(delta),
                        sd_delta=statistics.stdev(delta),
                        min_delta=min(delta),
                        max_delta=max(delta),
                    )
                )
    with (HERE / "pairs.csv").open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    totals = dict(
        disclaimer=DISCLAIMER,
        code_hash=code_hash("P04"),
        run=path.name,
        populations=len(people),
        paired_scores=len(rows),
        unit="nghìn đồng / 12 tháng",
        groups=groups,
    )
    write(HERE / "summary.json", totals)
    for g in groups:
        if g["method"] == "solve":
            print(
                g["usage_multiplier"],
                g["reserve_pct"],
                g["breaches"],
                *(round(g[k], 3) for k in ("max_excess", "mean_kpi", "mean_delta", "sd_delta")),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--existing", type=Path)
    parser.add_argument("--generate-only", action="store_true")
    args = parser.parse_args()
    output = args.existing or generate()
    if not args.generate_only:
        combine(output)
