"""One-factor-at-a-time study of prescreening. Run as a module."""

import csv
from time import perf_counter
from statistics import median

import lab  # noqa: F401
from retail_lab.integrated import build, coordinate, settle, check
from retail_lab.world import make_world
from retail_lab.engine import DISCLAIMER, new_run, write, resources
from .solver import solve, bound_from_prices


def benchmark():
    base = new_run("coordination_development")
    print(base, flush=True)
    rows = []
    for seed in range(3701, 3711):
        for pct in [4.0, 1.2, 0.4]:
            d = build("small", seed, {"staff_pct": pct})
            policies = coordinate(d)
            prior = policies[policies["preferred"]]
            _, truth = make_world(d["n"], seed)
            candidates = {}
            for label, enabled, radius in [
                ("full", False, 0.0),
                ("screened", True, 0.18),
                ("narrow", True, 0.025),
            ][:: 1 if seed % 2 else -1]:
                t = perf_counter()
                plan, cert = solve(d, prior, seconds=5, prescreen=enabled, radius=radius)
                elapsed = perf_counter() - t
                upper = bound_from_prices(d, cert)
                if check(d, plan) or upper + 1e-6 < plan["net"]:
                    raise ValueError("Feasibility or bound failure")
                record = dict(
                    seed=seed,
                    staff=len(d["staff"]),
                    profile=label,
                    seconds=elapsed,
                    columns=cert["columns"],
                    passes=len(cert["passes"]),
                    fixed=cert["passes"][-1]["fixed"],
                    nodes=cert["nodes"],
                    stop=cert["reason"],
                    fallback=cert["fallback"],
                    forecast=plan["net"],
                    reference=prior["net"],
                    upper=upper,
                    actual=settle(d, plan, truth)["simulated_net"],
                    actual_reference=settle(d, prior, truth)["simulated_net"],
                )
                rows.append(record)
                candidates[label] = (plan, cert)
            solved = [p["net"] for p, c in candidates.values() if c["reason"] == "solved"]
            if solved and max(solved) - min(solved) > 1e-5:
                raise ValueError(f"Conflicting optima {solved}")
            write(
                base / f"s{seed}-{pct}.json",
                dict(notice=DISCLAIMER, input=d, decisions=candidates, reference=prior),
            )
            print(
                seed,
                pct,
                [(r["profile"], round(r["seconds"], 3), r["stop"]) for r in rows[-3:]],
                flush=True,
            )
            with (base / "timings.csv").open("w", newline="", encoding="utf-8") as f:
                table = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                table.writeheader()
                table.writerows(rows)
    stats = {k: median(r["seconds"] for r in rows if r["profile"] == k) for k in candidates}
    write(
        base / "metadata.json", dict(disclaimer=DISCLAIMER, median_s=stats, resources=resources())
    )
    print(stats)
    return base


if __name__ == "__main__":
    benchmark()
