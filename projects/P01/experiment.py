"""Development study, independent of final held-out seeds. See README."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from retail_lab.world import make_world
from . import audit, model


def main() -> None:
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = Path("runs") / f"solver_P01_{now}" / "P01"
    out.mkdir(parents=True)
    marker = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
    folder = Path(__file__).parent
    sha = lambda b: hashlib.sha256(b).hexdigest()
    manifest = dict(note=marker, seeds=[17, 42, 59], n=250, stage="development",
                    command="python -m projects.P01.experiment", run_id=out.parent.name,
                    sources={p.name: sha(p.read_bytes()) for p in sorted(folder.glob("*.py"))},
                    inputs={}, threads=1, python=sys.version.split()[0])
    summary, validation = [], []
    for seed in manifest["seeds"]:
        world, truth = make_world(manifest["n"], seed)
        data = model.generate(world, {})
        dump = json.dumps(data, default=lambda x: x.tolist(), allow_nan=False)
        manifest["inputs"][seed] = sha(dump.encode())
        serial = json.loads(dump)
        variants = [
            ("milp", {}), ("top1", {"top_k": 1}), ("top3", {"top_k": 3}),
            ("dual", {"milp_edges": 0}), ("unpriced", {"milp_edges": 0, "dual_steps": 0}),
            ("no_shift", {"milp_edges": 0}), ("no_risk", {"milp_edges": 0}),
            ("no_calls", {"call_pct": 0, "milp_edges": 0}),
            ("low_budget", {"cash_per_client": 1.25, "milp_edges": 0}),
            ("higher_cost", {"cost_scale": 2., "milp_edges": 0}),
            ("low_response", {"response_scale": .6, "milp_edges": 0}),
        ]
        for label, cfg in variants:
            # Omitting a cost alters only decision-time forecasts. Scoring charges it in full.
            physical = model.generate(world, cfg)
            plan = physical
            if label in {"no_risk", "no_shift"}:
                gain = (data["response"] - data["base"]) * data["margin"][data["product"]]
                rate = data["risk"][data["id"]] if label == "no_risk" else data["shift_share"]
                plan = dict(data, value=data["value"] + np.maximum(gain, 0) * rate)
            start = time.perf_counter()
            d = model.solve(plan, cfg)
            elapsed = time.perf_counter() - start
            if plan is not physical:
                # Reprice at full cost and drop the optimality bound of the altered model.
                d.update(objective=sum(data["value"][r["offer"]] for r in d["rows"]),
                         bound=None, gap=None, status="FEASIBLE")
            path = out / f"{seed}_{label}.json"
            path.write_text(json.dumps(d, allow_nan=False), encoding="utf-8")
            disk = serial if plan is not physical else json.loads(json.dumps(physical, default=lambda x: x.tolist()))
            errors = audit.check(disk, json.loads(path.read_text(encoding="utf-8")), cfg)
            validation.append(dict(file=path.name, errors=errors))
            if errors:
                raise RuntimeError(errors)
            metrics = model.evaluate(physical, d, truth, cfg)
            summary.append(dict(seed=seed, mode=label, status=d["status"], variables=d["variables"],
                                solve_s=elapsed, forecast=d["objective"], kpi=metrics["kpi"],
                                bound=d["bound"], reserved=metrics["committed_k"], violations=len(errors)))
    manifest["cases"] = dict(variants)
    manifest["exit_code"] = 0
    for name, obj in [("run_manifest", manifest), ("metrics", summary), ("validator", validation)]:
        (out / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "study.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0])
        writer.writeheader()
        writer.writerows(summary)
    print(marker)
    print(out)
    for row in summary:
        print(row["seed"], row["mode"], row["status"], row["variables"],
              *(round(row[k], 4) for k in ("solve_s", "forecast", "kpi")))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
