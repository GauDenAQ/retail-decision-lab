"""Run from the repository root with python -m improvements.roster."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from .experiment import DEVELOP, HOLDOUT, NOTICE, SCENES, paired
from .summary import performance, summarize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = (
    "requirements.lock", "src/retail_lab/world.py", "projects/P09/model.py",
    "studies/queueing/inputs.py", "studies/queueing/policy.py",
    "pilots/shifts/world.py", "pilots/shifts/planning.py", "pilots/shifts/events.py",
    "pilots/shifts/PROTOCOL.md", "quality/field/review.py", "improvements/roster/PROTOCOL.md",
    *(f"improvements/roster/{name}.py" for name in (
        "__init__", "__main__", "engine", "policy", "audit", "experiment", "summary")),
)


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def lock():
    return dict(notice=NOTICE, sha256_lf={f: digest((ROOT / f).read_bytes()) for f in FILES})


def dump(path, data):
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("phase", nargs="?", default="smoke",
                        choices=("smoke", "development", "confirmation", "stress"))
    parser.add_argument("--out", type=Path, help="Directory for CSV, summary and timing JSON")
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if lock() != json.loads((HERE / "lock.json").read_text(encoding="utf8")):
        raise ValueError("Source differs from protocol lock")
    seeds = {"smoke": DEVELOP[:2], "development": DEVELOP,
             "confirmation": HOLDOUT, "stress": HOLDOUT[:20]}[args.phase]
    timing, rows = [], []
    for i, seed in enumerate(seeds, 1):
        for scene in SCENES:
            rows.extend(paired(seed, scene, args.phase, timing))
        if i % 10 == 0:
            print(f"{args.phase} {i}/{len(seeds)}", flush=True)
    report = summarize(rows, args.phase, seeds)
    means = report["groups"]["equal"]
    print({name: values["means"]["score"] for name, values in means.items()})
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        path = args.out / (args.phase + ".csv")
        with path.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        report["csv_sha256_lf"] = digest(path.read_bytes())
        report["lock_sha256_lf"] = digest((HERE / "lock.json").read_bytes())
        dump(args.out / (args.phase + ".json"), report)
        dump(args.out / (args.phase + "_timing.json"), performance(timing))


if __name__ == "__main__":
    main()
