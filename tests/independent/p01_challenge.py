"""Fixed counterexample search. These seeds must never be used for tuning."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import csv
import json
import os
import sys

from review import code_hash, DISCLAIMER, ROOT

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from checks import config, plain
from projects.P01 import model, audit
from retail_lab.world import make_world


def main():
    os.chdir(ROOT)
    start = datetime.now(timezone.utc)
    directory = Path("runs") / f"reviewer_challenge_P01_{start:%Y%m%dT%H%M%S%fZ}"
    directory.mkdir(exist_ok=False)
    revision = code_hash("P01")
    cfg = config(model)
    cfg["n"] = 32
    rows = []
    policies = {"greedy": model.greedy, "solve": model.solve}
    for seed in range(80000, 80040):
        world, truth = make_world(cfg["n"], seed)
        data = model.generate(world, cfg)
        decisions = {key: policy(data, cfg) for key, policy in policies.items()}
        scores = {"seed": seed}
        for key, d in decisions.items():
            assert not audit.check(plain(data), plain(d), cfg)
            scores[key + "_forecast"] = d["objective"]
            scores[key + "_hidden"] = model.evaluate(data, d, truth, cfg)["kpi"]
        if decisions["solve"]["status"] == "OPTIMAL":
            assert scores["solve_forecast"] >= scores["greedy_forecast"] - 1e-8
        scores["status"] = decisions["solve"]["status"]
        scores["delta_hidden"] = scores["solve_hidden"] - scores["greedy_hidden"]
        rows.append(scores)
    assert revision == code_hash("P01"), "Application changed during test. Rerun."
    summary = {"notice": DISCLAIMER, "code_hash": revision, "command": "python tests/independent/p01_challenge.py",
               "config": cfg, "seed_range_inclusive": [80000, 80039], "n_cases": len(rows),
               "win": sum(r["delta_hidden"] > 1e-8 for r in rows),
               "tie": sum(abs(r["delta_hidden"]) <= 1e-8 for r in rows),
               "loss": sum(r["delta_hidden"] < -1e-8 for r in rows),
               "mean_delta_hidden": mean(r["delta_hidden"] for r in rows),
               "worst": min(rows, key=lambda r: r["delta_hidden"])}
    with (directory / "cases.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (directory / "challenge.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(directory)
    print(summary)


if __name__ == "__main__":
    main()
