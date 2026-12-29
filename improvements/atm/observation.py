"""Counterfactual rehearsal with a new observation after day ten. No actual orders."""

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
from .extra_lock import day_ten, revise
from .policy import Planner
from .study import (CONTROL, GUARD, cohort, dispatch, interval, paths, selectors, simulate)

HERE = Path(__file__).resolve().parent
SCENES = ("shift", "late")
TRIALS = ("prefix", "bridge")
METRICS = ("trips", "empty_trips", "shortage_bundles", "below90", "worst_decile", "fill_rate",
           "operating_k", "full_k", "met", "decision_hash", "demand_bundles")


def seeds(split):
    dev = cohort("development")
    if split == "development":
        return dev
    check(split == "challenge", "Unknown split")
    result = tuple(int(sha256(f"RDL286/observation/v1/{i}".encode()).hexdigest()[:15], 16)
                   for i in range(1, 33))
    check(len(set(result)) == 32 and not set(result).intersection(dev + cohort("holdout")),
          "Repeated period")
    return result


def extract(card, surcharge):
    return dict(**{k: card[k] for k in METRICS}, extra_k=surcharge,
                revised_k=card["operating_k"] + surcharge)


def experiment(seed, *, prices=()):
    data, rng = spec.public(seed)
    stamp = spec.digest(data, ordered=True)
    books = selectors(data)
    memo, panels = {}, {}
    for method in (CONTROL, "rebalanced", "guarded"):
        dispatch(method, books[method], 0, 604, [], memo)
    series = paths(data, rng)
    trials = {}
    for method in (CONTROL, "rebalanced", "guarded"):
        panels[method] = {}
        for scene in SCENES:
            rows, _, card = simulate(data, method, books[method], series[scene], memo)
            panels[method][scene] = extract(card, 0)
            if method == "guarded":
                trials[scene] = [v for v in rows if v["day"] < 10]
        check(panels[method]["late"]["decision_hash"] == panels[method]["shift"]["decision_hash"],
              "Anticipated the late event")
    check(trials["late"] == trials["shift"], "Inconsistent first ten days")
    first = trials["shift"]
    active = study.targets(data, first)
    stock = np.asarray(data["initial"])
    past = []
    for day, stop in ((0,4), (4,7), (7,10)):
        view = engine.observe(stock, active[:, day:stop], series["shift"][:, day:stop])
        stock = view.available[:, -1] - view.served[:, -1]
        past.append(view)
    guard = Planner(data, GUARD)
    left = 604 - len(first)
    for strategy in TRIALS:
        locked, _ = day_ten(guard, left, past, strategy=strategy)
        calendar = study.targets(data, locked)
        signature = spec.digest(first + locked)
        for scene in SCENES:
            demand = series[scene]
            view = engine.observe(stock, calendar[:, 10:11], demand[:, 10:11])
            arms = [(strategy + "_stock", False, 360), (strategy, True, 360)]
            if strategy == "bridge":
                arms += [(f"price_{p}", True, p) for p in prices]
            for name, use_signal, price in arms:
                rest, mark = revise(guard, left, past, locked, view, use_signal=use_signal,
                                    high_price=price)
                check(all(11 <= r["day"] < 14 for r in rest) and signature == spec.digest(first+locked),
                      "Altered lock")
                rows = first + locked + rest
                card = score(data, rows, demand)
                panels.setdefault(name, {})[scene] = dict(
                    **extract(card, 100), through10=signature, day10_trips=len(locked),
                    day10_lost=card["daily"]["lost"][10], **mark)
    check(spec.digest(data, ordered=True) == stamp, "Modified profile")
    return dict(seed=seed, profile=stamp, paths={s: spec.digest(series[s].tolist()) for s in SCENES},
                panels=panels)


def stats(records):
    summary = {}
    for scene in SCENES:
        summary[scene] = {}
        guard = [r["panels"]["guarded"][scene] for r in records]
        for method in records[0]["panels"]:
            x = [r["panels"][method][scene] for r in records]
            savings = [g["operating_k"]-a["operating_k"] for a,g in zip(x, guard)]
            summary[scene][method] = dict(
                passed=sum(a["met"] for a in x),
                detected=sum(a.get("high", False) for a in x),
                rescued=sum(a["met"] and not g["met"] for a,g in zip(x, guard)),
                dropped=sum(g["met"] and not a["met"] for a,g in zip(x, guard)),
                means={k:fmean(a[k] for a in x) for k in (*METRICS, "revised_k", "day10_trips",
                        "day10_lost") if k not in ("decision_hash", "met") and k in x[0]},
                break_even_extra_k=fmean(savings), paired_ci95=interval(savings))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "challenge"))
    parser.add_argument("--save", type=Path)
    parser.add_argument("--prices", action="store_true", help="repeat the development price comparison")
    args = parser.parse_args()
    check(not args.prices or (args.split == "development" and args.save is None),
          "Only the original development period supports exploratory prices")
    prices = (36, 72, 180) if args.prices else ((36,) if args.split == "challenge" else ())
    registered = seeds(args.split)
    print(NOTICE, flush=True)
    rows = []
    for i,seed in enumerate(registered, 1):
        rows.append(experiment(seed, prices=prices))
        print(i, flush=True)
    report = dict(disclaimer=NOTICE, unit=UNIT, split=args.split, summary=stats(rows), records=rows)
    if args.prices:
        print(encode(report["summary"]["late"]))
        return
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode(report)+"\n")
    else:
        source = HERE / ("observation_" + args.split + ".json")
        check(json.loads(encode(report)) == json.loads(source.read_text(encoding="utf-8")),
              "Observation trial drift")
    print(NOTICE)
    print(encode(report["summary"]))


if __name__ == "__main__":
    main()
