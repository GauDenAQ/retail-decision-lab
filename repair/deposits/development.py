"""Recheck all development clusters against frozen rows, methods and independent audit."""

import csv
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from pilots.deposits import planner, population as p
from pilots.deposits.api import audit
from retail_lab import DISCLAIMER
from retail_lab.world import make_world

from .api import run

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parents[1] / "pilots" / "deposits" / "by_seed.csv"
SEEDS = range(4501, 4531)


def replay():
    with OLD.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    lookup = {(int(r["seed"]), r["scenario"]): r for r in rows}
    expected = {(s, c) for s in SEEDS for c in p.SCENARIOS}
    if len(rows) != len(expected) or set(lookup) != expected:
        raise ValueError("Unexpected development cohort")
    hashes = []
    timings = []
    changed = 0
    for seed in SEEDS:
        idx, q = p.prepare(make_world(p.N, seed)[0])
        frozen = planner.choose(q)
        digests = set()
        for case in p.SCENARIOS:
            before = lookup[seed, case]
            begin = perf_counter()
            result = json.loads(json.dumps(run(seed, case), allow_nan=False))
            mid = perf_counter()
            errors = audit(result)
            timings.append([mid - begin, perf_counter() - mid])
            if errors:
                raise ArithmeticError((seed, case, errors))
            if (
                result["input_hash"] != before["input_hash"]
                or len(idx) != result["eligible"]
            ):
                raise ArithmeticError("Input changed")
            digests.add(result["decisions_hash"])
            for method in p.POLICIES:
                new = result["decisions"][method]
                for key in ("rows", "objective"):
                    if new[key] != frozen[method][key]:
                        raise ArithmeticError((seed, case, method, key))
                if result["methods"][method]["score"] != float(before[method]):
                    raise ArithmeticError((seed, case, method, "score"))
        if len(digests) != 1:
            raise ArithmeticError("Different decisions for the same public information")
        key = digests.pop()
        changed += int(key != lookup[seed, "base"]["decisions_hash"])
        hashes.append({"seed": seed, "decisions_hash": key})
        print(seed, "checked", flush=True)
    return dict(
        disclaimer=DISCLAIMER,
        stage="development",
        seeds=len(hashes),
        records=len(rows),
        methods=len(p.POLICIES),
        scores_checked=len(p.POLICIES) * len(rows),
        scores_changed=0,
        decision_rows_changed=0,
        objectives_changed=0,
        failed_original_audits=0,
        different_certificate_hashes=changed,
        decisions=hashes,
    ), timings


if __name__ == "__main__":
    print(DISCLAIMER)
    result, timings = replay()
    (ROOT / "development.json").write_text(
        json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    for stage, samples in zip(["run", "audit"], zip(*timings)):
        print(stage, round(median(samples), 5), round(max(samples), 5))
