"""Inspect the stock-only policy with the extra observation, on registered synthetic data."""

import argparse
import json
from pathlib import Path

import numpy as np

from pilots.refill import engine, spec
from research.contingent_refill.ledger import check, score
from research.early_service import study

from . import NOTICE, UNIT
from .ambiguity import environments
from .extra_lock import day_ten, revise
from .policy import Planner
from .reserve import CONTROL, NAMES, registered
from .study import GUARD, paths


def replay(record, scene):
    data, rng = spec.public(record["seed"])
    planner = Planner(data, GUARD)
    stock = np.asarray(data["initial"])
    rows, windows, marks = [], [], []
    demand = None
    for start, stop in ((0,4), (4,7), (7,10), (10,11), (11,14)):
        left = 604 - len(rows)
        if start < 10:
            orders, _ = planner.select(start, left, windows)
        elif start == 10:
            locked, _ = day_ten(planner, left, windows, strategy="bridge")
            orders = locked
        else:
            orders, _ = revise(planner, left + len(locked), windows[:3], locked, windows[3],
                               use_signal=False)
        check(len(orders) <= left and all(start <= r["day"] < stop for r in orders), "Lock broken")
        rows.extend(orders)
        marks.append(dict(day=start, left=left, trips=len(orders), orders=orders))
        if demand is None:
            demand = environments(paths(data, rng))[scene]
        targets = study.targets(data, orders)[:, start:stop]
        closed = engine.observe(stock, targets, demand[:, start:stop])
        stock = closed.available[:, -1] - closed.served[:, -1]
        windows.append(closed)
    settled = score(data, rows, demand)
    recorded = record["panels"][CONTROL][scene]
    check(spec.digest(demand.tolist()) == record["paths"][scene]
          and settled["decision_hash"] == recorded["decision_hash"]
          and settled["operating_k"] + 100 == recorded["revised_k"], "Replay drift")
    return dict(disclaimer=NOTICE, unit=UNIT, method=CONTROL, decisions=marks,
                scene=scene, extra_revision_k=100, cost_with_revision_k=recorded["revised_k"],
                settlement=settled)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("position", type=int, choices=range(1, 33))
    parser.add_argument("--scene", choices=NAMES, default="late")
    args = parser.parse_args()
    records = json.loads(Path(__file__).with_name("reserve_stock.json").read_text(encoding="utf-8"))
    record = records["records"][args.position - 1]
    check(record["seed"] == registered("stock")[args.position - 1], "Unexpected period")
    print(json.dumps(replay(record, args.scene), ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
