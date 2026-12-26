"""Check all retained P04 decisions. Optionally regenerate the same inputs in a sandbox."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import isclose
import os
from pathlib import Path
from statistics import fmean
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from research.p04_audit.audit import METHODS, NOTICE, UNIT, audit, require


def fresh(seed, params=None):
    # The engine only writes a new candidate run. Scoring and checking happen in audit.py.
    from retail_lab.engine import execute

    with TemporaryDirectory(dir=HERE) as tmp:
        execute("P04", "standard", seed, Path(tmp), params)
        return audit(Path(tmp) / "P04")


def replay(regenerate=False):
    public = json.loads((ROOT / "reports/evaluation.json").read_bytes())["projects"]["P04"]
    require(public["profile"] == "standard" and public["n"] == 10_000
            and public["state"] == "VERIFIED", "not the standard P04 report")
    require(public["seeds"] == [3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661]
            and public["seeds"] == [x["seed"] for x in public["runs"]], "seed roster changed")
    rows = []
    for row in public["runs"]:
        seed = row["seed"]
        folder = ROOT / "runs" / public["evidence"] / str(seed) / "P04"
        item = fresh(seed) if regenerate else audit(folder)
        for field in ("seed", "input_hash", "decision_hashes"):
            require(row[field] == item[field], f"seed {seed} {field} differs from release")
        require(item["original_cap"] == item["capital_cap"] == 550_000
                and item["code_hash"] == public["code_hash"], f"seed {seed} policy")
        for m in METHODS:
            fields = row["details"][m]
            for name in ("objective", "kpi", "realized_capital", "excess_capital", "realized_loss"):
                require(isclose(item["methods"][m][name], fields[name],
                                rel_tol=1e-11, abs_tol=1e-7), f"seed {seed} {m} {name}")
            require(fields["kpi"] == row["scores"][m], f"seed {seed} {m} score")
        rows.append(item)

    totals = {}
    for method in METHODS:
        scores = [x["methods"][method] for x in rows]
        hits = [x["seed"] for x in rows if x["methods"][method]["over_cap"]]
        excess = [x["excess_capital"] for x in scores if x["over_cap"]]
        totals[method] = dict(
            over_seeds=hits, over_count=len(hits), plans_valid=sum(x["feasible_at_plan"] for x in scores),
            mean_kpi=fmean(x["kpi"] for x in scores),
            mean_planned_headroom=fmean(x["planned_headroom"] for x in scores),
            mean_excess_all=fmean(x["excess_capital"] for x in scores),
            mean_excess_when_over=fmean(excess) if excess else None, max_excess=max(excess, default=0),
        )
    return dict(
        disclaimer=NOTICE, project="P04", profile="standard", unit=UNIT,
        source=public["evidence"],
        audit_sha256=sha256((HERE / "audit.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        totals=totals, holdout=rows,
        extra_seed_excluded_from_totals=[fresh(2301, {"capital_each": x}) for x in (55, 48)],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true",
                       help="regenerate ephemeral runs if the original runs/ folder is absent")
    args = parser.parse_args()
    print(json.dumps(replay(args.fresh), indent=2, ensure_ascii=True, allow_nan=False))
