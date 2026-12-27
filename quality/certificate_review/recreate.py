"""Optional provenance check. Regenerate inputs and scheduler outputs, never the subject proofs."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_EVEN, ROUND_CEILING
import json
import os
from time import perf_counter, process_time

from . import NOTICE
from .contract import check, same, stamp
from .panel import HOME, PROFILES, cases, pinned


def source_panel(profile, seed):
    import lab  # noqa: F401
    from retail_lab.integrated import build

    n, count = PROFILES[profile]
    source = build(profile, seed, {"staff_pct": 100 * count / n})

    def currency(x, rounding):
        return int((Decimal(str(x)) * 1000).quantize(Decimal(1), rounding=rounding))

    offers = []
    for a in source["offers"]:
        i, channel = a["id"], a["channel"]
        check(source["consent"][i] and source["recent"][i] < 2, "forbidden customer")
        check(a["source"] == ("P02", "P03", "P04")[a["product"]] and a["reason"] is None,
              "wrong source")
        check(0 <= a["day"] < a["expires"] <= 30 and channel in a["allowed"], "expiry or channel")
        if a["product"] == 2:
            check(channel == 0 and "rà soát" in a["label"], "review only")
        offers.append(dict(client=i, product=a["product"], region=a["region"], channel=channel,
                           minutes=a["minutes"], gain=currency(a["value"], ROUND_HALF_EVEN),
                           reserve=currency(a["cost"], ROUND_CEILING)))
    return dict(n=n, offers=offers, staff=source["staff"], prior=[], penalties=[600, 200, 50],
                capacity=source["capacities"], blocked=[], budget=currency(source["budget"], ROUND_HALF_EVEN))


def main():
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS",
                "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[key] = "1"
    import psutil
    process = psutil.Process()
    if hasattr(process, "cpu_affinity"):
        process.cpu_affinity(process.cpu_affinity()[:1])
    from dispatch import optimizer
    from research.portfolio_components import solver

    print(NOTICE, flush=True)
    start, cpu = perf_counter(), process_time()
    tally = dict(v0=0, v3=0, original=0, combined=0)
    wall = dict(v0=0., v3=0.)
    for row, p, pair in cases(pinned(HOME / "results.json")):
        profile, phase, seed = row["profile"], row["phase"], row["seed"]
        if phase == "initial":
            same(source_panel(profile, seed), p, f"source {profile}/{seed}")
            tally["original"] += 1
        else:
            tally["combined"] += 1  # cases() already compares against changed v0.
        for method in row["order"]:
            t = perf_counter()
            if method == "v0":
                result = optimizer.solve(p)
            else:
                counts = {}
                result, explanation = solver.run(p, strict=True, stats=counts)
                check(not explanation["portfolio"]["errors"], "portfolio.errors")
                check(not any(counts[k] in ("clock", "error", "disagreed")
                              for k in ("search", "repair", "check")), "v3 interruption")
            wall[method] += perf_counter() - t
            same(result, pair[method]["original"], f"{method} {profile}/{seed}/{phase}")
            check(stamp(p) == row["problem_sha256"], "input mutated")
            tally[method] += 1
        print(profile, seed, phase, "OK", flush=True)
    peak = getattr(process.memory_info(), "peak_wset", None)
    print(json.dumps(dict(disclaimer=NOTICE, matched=tally, scheduler_s=wall,
                          wall_s=perf_counter()-start, cpu_s=process_time()-cpu,
                          peak_mib=peak / 2**20 if peak else None), ensure_ascii=False))


if __name__ == "__main__":
    main()

