"""Final fixed-weight sensitivity. Keep the day-10 orders identical at all weights."""

import argparse
from dataclasses import replace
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
from .extra_lock import day_ten, revise
from .observation import extract, seeds
from .policy import Planner
from .study import GUARD, cohort, interval, paths

HERE = Path(__file__).resolve().parent
NAMES = ("shift", "late", "ramp", "unseen")
GRID = (25, 50, 75, 100)  # per thousand
CONTROL = "stock_100"


def registered(split):
    if split == "development":
        return cohort(split)
    check(split == "stock", "Unregistered cohort")
    old = periods() + seeds("challenge") + cohort("holdout") + cohort("development")
    new = tuple(int(sha256(f"RDL286/stock/v1/{i}".encode()).hexdigest()[:15], 16)
                for i in range(1, 33))
    check(len(set(new)) == 32 and not set(new).intersection(old), "Repeated seed")
    return new


def simulate(seed, grid):
    data, rng = spec.public(seed)
    guard = Planner(data, GUARD)
    stock = np.asarray(data["initial"])
    first, past = [], []
    opening, _ = guard.select(0, 604, [])
    scenarios = environments(paths(data, rng))
    for t, u in ((0,4), (4,7), (7,10)):
        active = opening if not t else guard.select(t, 604-len(first), past)[0]
        first.extend(active)
        view = engine.observe(stock, study.targets(data, active)[:, t:u], scenarios["shift"][:, t:u])
        stock = view.available[:, -1] - view.served[:, -1]
        past.append(view)
    left = 604-len(first)
    frozen, _ = guard.select(10, left, past)
    locked, _ = day_ten(guard, left, past, strategy="bridge")
    calendar = study.targets(data, locked)[:, 10:11]
    through = spec.digest(first + locked)
    plans = {w:Planner(data, replace(GUARD, late=w/1000)) for w in grid}
    panels = {"guarded":{}}
    memo = {}
    for name, demand in scenarios.items():
        check(np.array_equal(demand[:, :10], scenarios["shift"][:, :10]), "Different past")
        observed = engine.observe(stock, calendar, demand[:, 10:11])
        panels["guarded"][name] = extract(score(data, first + frozen, demand), 0)
        for weight, planner in plans.items():
            key = (weight, observed.available.tobytes(), observed.served.tobytes())
            if key not in memo:
                memo[key] = revise(planner, left, past, locked, observed, use_signal=False)[0]
            rest = memo[key]
            check(through == spec.digest(first + locked) and all(11 <= r["day"] < 14 for r in rest),
                  "Retroactive booking")
            card = score(data, first + locked + rest, demand)
            panels.setdefault(f"stock_{weight}", {})[name] = dict(**extract(card, 100), through10=through)
    for panel in panels.values():
        check(panel["shift"]["decision_hash"] == panel["unseen"]["decision_hash"], "Look-ahead")
    return dict(seed=seed, profile=spec.digest(data, ordered=True), panels=panels,
                paths={k:spec.digest(v.tolist()) for k,v in scenarios.items()})


def summary(records):
    output = {}
    for name in records[0]["panels"]:
        rows = {}
        for scene in NAMES:
            candidate = [r["panels"][name][scene] for r in records]
            benchmark = [r["panels"][CONTROL][scene] for r in records]
            passed = sum(v["met"] for v in candidate)
            kept = passed - sum(v["met"] for v in benchmark)
            change = fmean(v["worst_decile"]-b["worst_decile"] for v,b in zip(candidate, benchmark))
            savings = [b["revised_k"]-v["revised_k"] for v,b in zip(candidate, benchmark)]
            acceptable = passed >= 29 and kept >= -1 and change >= -.01 and sum(savings) >= 0
            rows[scene] = dict(
                passed=passed, delta_passed=kept, delta_decile=change,
                saved_k=fmean(savings), ci95=interval(savings), acceptable=acceptable,
                rescued=sum(v["met"] and not b["met"] for v,b in zip(candidate, benchmark)),
                dropped=sum(b["met"] and not v["met"] for v,b in zip(candidate, benchmark)),
                weak_passes=sum(v["met"] and v["below90"] > 0 for v in candidate),
                means={k:fmean(v[k] for v in candidate) for k in (
                    "operating_k", "revised_k", "full_k", "fill_rate", "worst_decile", "trips",
                    "empty_trips", "below90", "shortage_bundles")})
        output[name] = rows
    return output


def comparison(dev):
    eligible = [w for w in GRID[:-1] if all(dev[f"stock_{w}"][s]["acceptable"] for s in NAMES)]
    return min(eligible, default=75)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "stock"))
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if args.split == "development":
        grid = GRID
    else:
        dev = json.loads((HERE / "reserve_development.json").read_text(encoding="utf-8"))
        check(tuple(r["seed"] for r in dev["records"]) == registered("development"), "Wrong development set")
        grid = (comparison(summary(dev["records"])), 100)
    rows = [simulate(seed, grid) for seed in registered(args.split)]
    outcome = dict(disclaimer=NOTICE, unit=UNIT, split=args.split, weights_per_thousand=list(grid),
                   records=rows, summary=summary(rows))
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode(outcome)+"\n")
    else:
        previous = json.loads((HERE / f"reserve_{args.split}.json").read_text(encoding="utf-8"))
        check(previous == json.loads(encode(outcome)), "Replay drift")
    print(encode(outcome["summary"]))


if __name__ == "__main__":
    main()
