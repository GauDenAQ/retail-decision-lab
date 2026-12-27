"""Reconstruct a downloaded exercise using its small recipe, never its displayed totals."""

import argparse
from datetime import datetime
import json
from pathlib import Path

from dispatch.market import stamp
from dispatch.statistics import METHODS
from dispatch.trial import require, DISCLAIMER
from workbench.web import unique
from .ledger import HOLDS
from .service import DEFAULT_PATH, Exercises, ID, outcomes, simulate, view


def utc(value):
    require(type(value) is str and value.endswith("+00:00"), "Invalid UTC timestamp")
    return datetime.fromisoformat(value)


def verify(obj, *, ledger=None):
    keys = {"choice", "version", "exercise", "viewed"}
    require(type(obj) is dict and keys <= obj.keys(), "Missing fields")
    choice = obj["choice"]
    decided = choice is not None
    if decided:
        require(type(choice) is str and (choice in METHODS or choice in HOLDS), "Decision")
        keys.add("outcomes")
    require(
        obj["viewed"] in METHODS
        and type(obj["version"]) is int
        and obj["version"] == 1 + int(decided),
        "Version or method",
    )
    exercise = obj["exercise"]
    require(type(exercise) is dict and "recipe" in exercise, "Missing exercise")
    if "id" in obj:
        keys.update({"id", "created", "decided"})
        require(type(obj["id"]) is str and ID.fullmatch(obj["id"]), "Bad local ID")
        begin = utc(obj["created"])
        if decided:
            require(begin <= utc(obj["decided"]), "Invalid ordering")
        else:
            require(obj["decided"] is None, "Unexpected decision")
    require(obj.keys() == keys, "Unexpected fields")
    if ledger is not None:
        require("id" in obj, "No local ID")
        require(
            stamp(ledger.get(obj["id"])) == stamp({k: obj[k] for k in keys if k != "viewed"}),
            "Local record differs",
        )
    data = simulate(exercise["recipe"])
    require(stamp(exercise) == stamp(view(data)), "Reconstructed schedule or input differs")
    if decided:
        require(stamp(outcomes(data)) == stamp(obj["outcomes"]), "Settlement differs")
    return dict(
        seed=exercise["recipe"]["seed"],
        status=choice or "pending",
        input_hash=exercise["input_hash"],
        local_match=ledger is not None,
    )


def load(path):
    with path.open("rb") as f:
        raw = f.read(2_000_001)
    require(len(raw) <= 2_000_000, "Oversized download")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument(
        "--local",
        action="store_true",
        help="Compare against the same current local decision as well",
    )
    args = p.parse_args()
    print(DISCLAIMER)
    try:
        if args.local:
            require(DEFAULT_PATH.is_file(), "No local journal")
        result = verify(load(args.path), ledger=Exercises() if args.local else None)
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError, OSError) as exc:
        print("Không xác minh được tệp", type(exc).__name__)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
