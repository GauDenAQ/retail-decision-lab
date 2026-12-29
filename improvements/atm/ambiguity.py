"""Fresh stress test of uncertainty at the single extra observation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from pilots.refill import engine, spec
from research.contingent_refill.ledger import check, score
from research.early_service import study

from . import NOTICE, UNIT
from .__main__ import encode
from .extra_lock import day_ten, revise
from .observation import extract, seeds, stats
from .policy import Planner
from .study import GUARD, cohort, paths

HERE = Path(__file__).resolve().parent


def periods():
    old = cohort("development") + cohort("holdout") + seeds("challenge")
    chosen = tuple(int(sha256(f"RDL286/ambiguity/v1/{i}".encode()).hexdigest()[:15], 16)
                   for i in range(1, 33))
    check(len(set(chosen)) == 32 and not set(chosen).intersection(old), "Repeated profile")
    return chosen


def cautious(planner, left, history, locked, observed):
    """Fallback between the two cutoffs already used in the four-lock procedure."""
    # Reuse the validated day-11 selector. Resolve the ambiguous group by
    # re-optimising with observed stock and the previous two-regime mixture.
    rows, mark = revise(planner, left, history, locked, observed, use_signal=True, high_price=36)
    uncertain = mark["prior"] == "Q" and .75 <= mark["signal"] < 1.
    if uncertain:
        rows, _ = revise(planner, left, history, locked, observed, use_signal=False)
    return rows, dict(mark, uncertain=uncertain)


def environments(series):
    late, low = series["late"], series["shift"]
    ramp = late.copy()
    ramp[:, 10] = series["base"][:, 10]
    unseen = late.copy()
    unseen[:, 10] = low[:, 10]
    return {"shift":low, "late":late, "ramp":ramp, "unseen":unseen}


def experiment(seed):
    data, rng = spec.public(seed)
    planner = Planner(data, GUARD)
    stock = np.asarray(data["initial"])
    first, past = [], []
    opening, _ = planner.select(0, 604, [])
    series = environments(paths(data, rng))
    for day, stop in ((0,4), (4,7), (7,10)):
        rows = opening if not day else planner.select(day, 604 - len(first), past)[0]
        targets = study.targets(data, rows)
        first.extend(rows)
        observed = engine.observe(stock, targets[:, day:stop], series["shift"][:, day:stop])
        stock = observed.available[:, -1] - observed.served[:, -1]
        past.append(observed)
    left = 604 - len(first)
    frozen, _ = planner.select(10, left, past)
    locked, _ = day_ten(planner, left, past, strategy="bridge")
    day10 = study.targets(data, locked)[:, 10:11]
    commitment = spec.digest(first + locked)
    panels = {}
    for scene, requests in series.items():
        check(np.array_equal(requests[:, :10], series["shift"][:, :10]), "Past mismatch")
        observed = engine.observe(stock, day10, requests[:, 10:11])
        arms = {"price_36":revise(planner, left, past, locked, observed, use_signal=True, high_price=36),
                "bridge_stock":revise(planner, left, past, locked, observed, use_signal=False),
                "cautious":cautious(planner, left, past, locked, observed)}
        panels.setdefault("guarded", {})[scene] = extract(score(data, first + frozen, requests), 0)
        for name, (rows, mark) in arms.items():
            check(spec.digest(first + locked) == commitment and all(11 <= v["day"] < 14 for v in rows),
                  "Broken lock")
            card = score(data, first + locked + rows, requests)
            panels.setdefault(name, {})[scene] = dict(**extract(card, 100), through10=commitment, **mark)
    for panel in panels.values():
        check(panel["shift"]["decision_hash"] == panel["unseen"]["decision_hash"],
              "Predicting after the final observation")
    return dict(seed=seed, profile=spec.digest(data, ordered=True), panels=panels,
                paths={s:spec.digest(v.tolist()) for s,v in series.items()})


def summarize(rows):
    summary = {}
    for group in (("shift","late"), ("ramp","unseen")):
        mapped = [{"panels":{k:{"shift":v[group[0]], "late":v[group[1]]}
                             for k,v in row["panels"].items()}} for row in rows]
        group_stats = stats(mapped)
        for name, base in zip(group, ("shift","late"), strict=True):
            summary[name] = group_stats[base]
            summary[name]["cautious"]["uncertain"] = sum(
                row["panels"]["cautious"][name]["uncertain"] for row in rows)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    print(NOTICE)
    rows = [experiment(seed) for seed in periods()]
    report = dict(disclaimer=NOTICE, unit=UNIT, split="ambiguity", records=rows, summary=summarize(rows))
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode(report) + "\n")
    else:
        saved = json.loads((HERE / "ambiguity.json").read_text(encoding="utf-8"))
        check(json.loads(encode(report)) == saved, "Replay drift")
    print(encode(report["summary"]))


if __name__ == "__main__":
    main()
