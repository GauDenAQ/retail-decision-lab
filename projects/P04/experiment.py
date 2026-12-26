"""Controlled policy and stress decomposition. Never use hidden labels for choice."""

import copy
import csv
from math import fsum
from pathlib import Path
from time import perf_counter

from retail_lab.engine import (
    DISCLAIMER,
    code_hash,
    config,
    digest,
    dump,
    new_run,
    read,
    write,
)
from retail_lab.world import make_world

from . import audit, model


def main():
    configs = {
        "full": {},
        "tight_capital": {"capital_each": 25},
        "ample_capital": {"capital_each": 110},
        "tight_el": {"loss_each": 2.5},
        "no_reviews": {"review_pct": 0},
        "underestimated_pd": {"pd_bias": 0.5},
        "sector_limit": {"region_share": 20},
        "lp": {"exact_limit": 0},
        "no_el_order": {},
        "no_funding_order": {},
        "pd_x3": {"pd_shock": 3.0},
        "util_x1.8": {"util_shock": 1.8},
        "expensive_funds": {"funding_shock": 0.04},
    }
    folder = new_run("P04_sensitivity") / "P04"
    folder.mkdir()
    rows = []
    for seed in (8, 17, 42):
        for name, settings in configs.items():
            world, truth = make_world(250, seed)
            cfg = dict(config(model, "small", settings), n=250)
            data = model.generate(world, cfg)
            altered = copy.deepcopy(data)
            if name in ("no_el_order", "no_funding_order"):
                # Only ranking is changed. Safety limits, reporting and evaluation keep all costs.
                for o in altered["offers"]:
                    o["net"] += o["loss"] if name == "no_el_order" else 0.1 * o["capital"]
            t = perf_counter()
            plan = model.solve(altered, cfg)
            seconds = perf_counter() - t
            if name in ("no_el_order", "no_funding_order"):
                plan.update(
                    status="FEASIBLE",
                    bound=None,
                    gap=None,
                    objective=fsum(data["offers"][r["offer"]]["net"] for r in plan["rows"]),
                )
            output = folder / f"{seed}_{name}.json"
            write(output, dict(decision=plan, config=cfg, hash=digest(dump(data))))
            assert not audit.check(data, read(output)["decision"], cfg)
            sc = model.evaluate(data, plan, truth, cfg)
            rows.append(
                dict(
                    seed=seed,
                    variant=name,
                    status=plan["status"],
                    seconds=seconds,
                    forecast=plan["objective"],
                    gap=plan["gap"],
                    **{k: v for k, v in sc.items() if k != "rate_by_segment"},
                )
            )
    write(
        folder / "manifest.json",
        dict(code_hash=code_hash("P04"), n=250, scenarios=configs, notice=DISCLAIMER),
    )
    for path in [folder / "study.csv", Path(__file__).with_name("study.csv")]:
        with path.open("w", encoding="utf8", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=rows[0].keys())
            wr.writeheader()
            wr.writerows(rows)
    print(folder, len(rows))


if __name__ == "__main__":
    main()
