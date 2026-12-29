"""Separate exploration of the bottom decile under the exact same visit allowances."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import fmean

import numpy as np

from pilots.refill import engine, spec
from research.contingent_refill.ledger import check, score
from research.early_service import study

from . import NOTICE, UNIT
from .__main__ import encode
from .ambiguity import environments, periods
from .extra_lock import day_ten
from .fair_policy import proposals
from .observation import extract, seeds
from .policy import Planner
from .reserve import CONTROL, NAMES, registered
from .study import GUARD, cohort, interval, paths
from .tail_bound import evaluate

HERE = Path(__file__).resolve().parent
GRID = (500, 1500, 5000)


def selected(split):
    if split in ("development", "expanded", "linear"):
        return registered("development")
    check(split == "fair", "Invalid split")
    taken = periods() + seeds("challenge") + cohort("holdout") + cohort("development") + registered("stock")
    new = tuple(int(sha256(f"RDL286/tail/v1/{i}".encode()).hexdigest()[:15], 16) for i in range(1,33))
    check(len(set(new)) == 32 and not set(new).intersection(taken), "Repeated seed")
    return new


def period(seed, weights, *, expanded=False, threshold=.03):
    data, rng = spec.public(seed)
    planner = Planner(data, GUARD)
    first, windows, cases, memo = [], [], {}, {}
    stock = np.array(data["initial"])
    opening, _ = planner.select(0, 604, [])
    streams = environments(paths(data, rng))
    # Reusing one observation history is valid only for identical closed days.
    check(set(streams) == set(NAMES) and all(d.shape == (len(stock), 14) for d in streams.values()),
          "Invalid scenario panel")
    check(all(np.array_equal(d[:, :10], streams["shift"][:, :10]) for d in streams.values()),
          "Different demand before day 10")
    check(np.array_equal(streams["unseen"][:, 10], streams["shift"][:, 10]),
          "Different demand before day 11 in unseen and shift")
    for start, end in ((0,4), (4,7), (7,10)):
        orders = opening if start == 0 else planner.select(start, 604-len(first), windows)[0]
        check(all(start <= v["day"] < end for v in orders), "Order outside its booking window")
        first.extend(orders)
        view = engine.observe(stock, study.targets(data, orders)[:, start:end], streams["shift"][:, start:end])
        stock = view.available[:, -1] - view.served[:, -1]
        windows.append(view)
    left = 604 - len(first)
    locked, _ = day_ten(planner, left, windows, strategy="bridge")
    prefix = study.targets(data, first + locked)[:, :11]
    commitment = spec.digest(first + locked)
    ceilings = {}
    # All actions are committed before any ex-post bound is computed.
    for name, demand in streams.items():
        view = engine.observe(stock, prefix[:, 10:11], demand[:, 10:11])
        key = (view.available.tobytes(), view.served.tobytes())
        if key not in memo:
            memo[key] = proposals(planner, left, windows, locked, view, weights, expanded=expanded,
                                  threshold=threshold)
        for arm, plan in memo[key].items():
            check(all(11 <= v["day"] < 14 for v in plan)
                  and spec.digest(first + locked) == commitment, "Changed prefix")
            card = score(data, first + locked + plan, demand)
            cases.setdefault(arm, {})[name] = extract(card, 100)
    for arm in cases.values():
        check(arm["unseen"]["decision_hash"] == arm["shift"]["decision_hash"], "Look-ahead")
    for name, demand in streams.items():
        allowed = cases[CONTROL][name]["trips"]
        ceilings[name] = evaluate(data, prefix, demand, allowed - int(np.count_nonzero(prefix)))
        for arm in cases.values():
            check(arm[name]["trips"] <= allowed and arm[name]["worst_decile"] <= ceilings[name] + 1e-9,
                  "Invalid ceiling or budget")
    return dict(seed=seed, panels=cases, ceiling=ceilings, prefix=commitment,
                paths={s:spec.digest(v.tolist()) for s,v in streams.items()})


def summary(records):
    result = {}
    for method in records[0]["panels"]:
        rows = {}
        for scene in NAMES:
            cards = [r["panels"][method][scene] for r in records]
            baseline = [r["panels"][CONTROL][scene] for r in records]
            delta = [a["worst_decile"]-b["worst_decile"] for a,b in zip(cards,baseline)]
            fee = [a["revised_k"]-b["revised_k"] for a,b in zip(cards,baseline)]
            rows[scene] = dict(passed=sum(v["met"] for v in cards),
                extra_k=fmean(fee), delta_tail=fmean(delta), tail_ci=interval(delta),
                mean_ceiling=fmean(r["ceiling"][scene] for r in records),
                raised=sum(v > 1e-10 for v in delta), worsened=sum(v < -1e-10 for v in delta),
                means={k:fmean(v[k] for v in cards) for k in
                       ("revised_k", "worst_decile", "below90", "trips", "empty_trips", "fill_rate")})
        result[method] = rows
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "expanded", "linear", "fair"))
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    weights = (0, *GRID) if args.split == "expanded" else GRID
    if args.split == "fair":
        weights = (0, 500, 5000)
    records = [period(seed, weights, expanded=args.split != "development",
                      threshold=.0 if args.split in ("linear", "fair") else .03)
               for seed in selected(args.split)]
    report = dict(disclaimer=NOTICE, unit=UNIT, split=args.split, records=records, summary=summary(records))
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode(report) + "\n")
    else:
        saved = json.loads((HERE / f"fairness_{args.split}.json").read_text(encoding="utf-8"))
        check(json.loads(encode(report)) == saved, "Changed comparison")
    print(encode(report["summary"]))


if __name__ == "__main__":
    main()
