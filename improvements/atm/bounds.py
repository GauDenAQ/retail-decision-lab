"""After settlement only. Dual bound for one shared final block under a late surge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from pilots.refill import engine, spec
from research.contingent_refill.ledger import check
from research.early_service import study

from . import NOTICE, UNIT
from .policy import Planner
from .study import SELECTED, cohort, paths, simulate

HERE = Path(__file__).resolve().parent
PRICES = (0, 2, 4, 8, 16, 32, 64, 128)
INF = 10**12


def paired_value(capacity, stock, quiet, surge, penalty):
    """Exact minimum of quiet operating cost + penalty * surge shortfall.

    Same fixed targets, a known pair of paths, no aggregate visit constraint.
    The two opening stocks are identical. No decisions are returned.
    """
    n = len(capacity)
    width = int(max(capacity)) + 1
    v = np.zeros((n, width, width), dtype=np.int64)
    i = np.arange(n)[:, None, None]
    x = np.arange(width)[None, :, None]
    y = np.arange(width)[None, None, :]
    upper = np.asarray(capacity)[:, None, None]
    joined = np.maximum(x, y)
    for lo, hi in zip(quiet.T[::-1], surge.T[::-1], strict=True):
        a = x - lo[:, None, None]
        b = y - hi[:, None, None]
        no_visit = (np.maximum(0, a) + 12 * np.maximum(0, -a) + penalty * np.maximum(0, -b)
                    + v[i, np.maximum(0, a), np.maximum(0, b)])
        no_visit = np.where(joined <= upper, no_visit, INF)
        # For x <= y, target q >= x sends the pair to (q, max(q,y)).
        # For x > y use its transpose. Suffix minima avoid a fourth dimension.
        above_x = np.minimum.accumulate(no_visit[i, x, joined][:, ::-1, :], axis=1)[:, ::-1, :]
        above_y = np.minimum.accumulate(no_visit[i, joined, y][:, :, ::-1], axis=2)[:, :, ::-1]
        v = np.minimum(no_visit, 25 + np.where(x <= y, above_x, above_y))
    return int(v[np.arange(n), stock, stock].sum())


def analyze(record):
    data, rng = spec.public(record["seed"])
    series = paths(data, rng)
    low, late = series["shift"], series["late"]
    check(np.array_equal(low[:, :10], late[:, :10]), "Mismatched observations")
    # Reconstruct only the actual prefix. No dual information reaches the selector.
    rows, _, card = simulate(data, "rebalanced", Planner(data, SELECTED).select, low, {})
    expected = record["panels"]["rebalanced"]["shift"]
    check(card["decision_hash"] == expected["decision_hash"] and card["operating_k"] == expected["operating_k"],
          "Decision drift")
    locked = study.targets(data, rows)[:, :10]
    visible = engine.observe(np.asarray(data["initial"]), locked, low[:, :10])
    closing = visible.available - visible.served
    lost = int(low[:, :10].sum() - visible.served.sum())
    prefix = 300 + 25 * int(np.count_nonzero(locked)) + 12 * lost + int(closing.sum())
    tolerance = int(late.sum()) // 50 - lost
    cap = np.array(data["capacities"])
    penalties = [paired_value(cap, closing[:, -1], low[:, 10:], late[:, 10:], p) for p in PRICES]
    lower = max(v - p * tolerance for v,p in zip(penalties, PRICES)) + prefix
    guarded = record["panels"]["guarded"]
    passed = guarded["late"]["met"]
    if passed:
        check(guarded["shift"]["operating_k"] >= lower, "A feasible calendar beat its lower bound")
    check(prefix + penalties[0] <= expected["operating_k"], "Invalid unrestricted bound")
    return dict(seed=record["seed"], quiet_k=expected["operating_k"],
                guarded_k=guarded["shift"]["operating_k"], guarded_passed=passed,
                prefix_k=prefix, allowance=tolerance, values=penalties, floor_k=lower)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    batch = json.loads((HERE / "holdout.json").read_text(encoding="utf-8"))
    check(tuple(r["seed"] for r in batch["records"]) == cohort("holdout"), "Wrong cohort")
    rows = [analyze(record) for record in batch["records"]]
    result = dict(disclaimer=NOTICE, unit=UNIT, split="holdout_posthoc", penalties=list(PRICES),
                  records=rows)
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        check(result == json.loads((HERE / "bounds.json").read_text(encoding="utf-8")), "Changed bound")
    print(NOTICE)
    print("Verified", len(rows), "paired periods")


if __name__ == "__main__":
    main()
