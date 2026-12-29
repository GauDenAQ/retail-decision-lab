"""Recompute a registered benchmark, inspect a dispatch or verify the published records."""

import argparse
import json
from pathlib import Path

from research.contingent_refill.ledger import check

from . import NOTICE
from .study import METHODS, SCENARIOS, cohort, period, result

HERE = Path(__file__).resolve().parent


def rounded(data):
    if isinstance(data, dict):
        return {k: rounded(v) for k,v in data.items()}
    if isinstance(data, list):
        return [rounded(v) for v in data]
    return round(data, 10) if isinstance(data, float) else data


def encode(data):
    return json.dumps(rounded(data), sort_keys=True, ensure_ascii=False,
                      allow_nan=False, separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "holdout"))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--save", type=Path, help="write fresh replay to a new file")
    action.add_argument("--replay", action="store_true", help="recompute all decisions")
    action.add_argument("--show", type=int, choices=range(1, 33), help="recompute one period")
    parser.add_argument("--method", choices=METHODS, default="rebalanced")
    parser.add_argument("--scene", choices=SCENARIOS, default="reversal")
    args = parser.parse_args()
    seeds = cohort(args.split)
    if args.show:
        one = period(seeds[args.show - 1], detail=True)
        print(encode(dict(disclaimer=NOTICE, profile=one["profile"], split=args.split,
                          method=args.method, scene=args.scene, position=args.show,
                          result=one["panels"][args.method][args.scene])))
        return
    print(NOTICE, flush=True)
    if args.save:
        if args.save.exists():
            raise FileExistsError("Choose a new file to preserve the original results")
        replayed = result(args.split)
        with args.save.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode(replayed) + "\n")
        return
    published = json.loads((HERE / f"{args.split}.json").read_text(encoding="utf-8"))
    check(published["split"] == args.split and published["disclaimer"] == NOTICE and
          tuple(r["seed"] for r in published["records"]) == seeds, "Incorrect cohort")
    if args.replay:
        check(encode(result(args.split)) == encode(published), "Changed replay")
        print("Reproduced every registered decision and summary.")
    else:
        print("Published summary only. Use --replay to recompute.")
    print(json.dumps(published["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
