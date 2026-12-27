"""Read only the 30 development seeds, check all 90 pricing records and their menus."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
import os
from pathlib import Path
from statistics import fmean

if __name__ == "__main__":
    for key in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    ):
        os.environ[key] = "1"

import numpy as np

from pilots.pricing import api
from src.retail_lab.world import make_world
from .oracle import Book, CASES, GRID, GUARDED, NAMES, PLAN, make_future, rows, solutions

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SEEDS = range(4601, 4631)
ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "pilots" / "pricing"
EPSILON = 1e-7


def require(condition, tag):
    if not condition:
        raise ValueError(tag)


def sha(raw):
    return sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def signature(v):
    return sha(json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def equal(actual, expected, path):
    """Compare typed JSON, retaining the largest discrepancy for numeric ledger fields."""
    if isinstance(expected, (float, np.floating)):
        require(type(actual) is float and isfinite(actual), path + " type")
        diff = abs(float(expected) - actual)
        require(diff <= EPSILON, path + " value")
        return diff
    require(type(actual) is type(expected), path + " type")
    if type(expected) is dict:
        require(set(actual) == set(expected), path + " keys")
        return max(equal(actual[k], v, path + "." + k) for k, v in expected.items())
    if type(expected) is list:
        require(len(actual) == len(expected), path + " size")
        return max(equal(a, b, path + "[]") for a, b in zip(actual, expected, strict=True))
    require(actual == expected, path + " mismatch")
    return 0.0


def plan_check(sheet):
    chosen, peaks, regret, floors = solutions(sheet)
    certificate = dict(
        grid_size=len(GRID),
        guarded_count=len(GUARDED),
        ceilings=peaks.tolist(),
        indices=chosen,
        values={k: sheet[:, i].tolist() for k, i in chosen.items()},
    )
    menus = {k: rows(i) for k, i in chosen.items()}
    forecast = {
        k: dict(
            forecast=sheet[0, i],
            plan_floor=floors[i],
            plan_regret=regret[i],
            status="FIXED" if k == "baseline" else "OPTIMAL_GRID",
            violations=0,
        )
        for k, i in chosen.items()
    }
    return certificate, menus, forecast


def check_record(record, expected, book, seed, case):
    require(
        type(record["seed"]) is int and record["seed"] == seed and record["scenario"] == case,
        "seed/scenario",
    )
    require(record["n"] == 1000 and record["disclaimer"] == NOTICE, "size/notice")
    require(record["unit"] == "nghìn đồng / 12 tháng", "unit")
    certificate, menus, forecast = expected
    methods = {k: dict(**book.detail(i), **forecast[k]) for k, i in certificate["indices"].items()}
    return max(
        equal(record["decisions"], menus, "menus"),
        equal(record["certificate"], certificate, "certificate"),
        equal(record["methods"], methods, "methods"),
    )


def load_records():
    raw = (PATH / "by_seed.csv").read_bytes()
    report = json.loads((PATH / "summary.json").read_bytes())
    require(sha(raw) == report["csv_sha256"], "CSV digest")
    require(report["seeds"] == list(SEEDS), "unexpected cohort")
    for name in (
        "api.py",
        "audit.py",
        "design.py",
        "policy.py",
        "score.py",
        "PROTOCOL.md",
        "../../projects/P02/market.py",
        "../../src/retail_lab/world.py",
    ):
        file = (PATH / name).resolve()
        key = file.relative_to(ROOT).as_posix()
        require(report["code"][key] == sha(file.read_bytes()), "changed " + key)
    source = list(csv.DictReader(StringIO(raw.decode("utf8"))))
    table = {(int(r["seed"]), r["scenario"]): r for r in source}
    require(len(source) == 90 and set(table) == {(s, c) for s in SEEDS for c in CASES}, "CSV keys")
    return table, report


def review():
    table, summary = load_records()
    results = defaultdict(list)
    count = Counter()
    max_diff = 0.0
    for seed in SEEDS:
        x, _ = make_world(1000, seed)
        sheet = np.stack([Book(x, state).surface() for state in PLAN])
        expected = plan_check(sheet)
        chosen = expected[0]["indices"]
        # Freeze the optional decision and all mandatory decisions before generating noise.
        extended = solutions(sheet, include_defer=True)[0]
        for k, i in extended.items():
            count["defer_" + k] += int(i == len(GRID))
            count["changed_" + k] += int(i != chosen[k])
        count["negative_plan_ceiling"] += int(np.any(sheet.max(axis=1) < 0))
        diffs = []
        future = make_future(seed, 1000)
        stable = None
        for case, state in CASES.items():
            data = table[seed, case]
            record = api.run(seed, case)
            require(data["notice"] == NOTICE, "missing notice")
            require(signature(record) == data["record_hash"], f"record digest: {seed} {case}")
            count["identical_record_hash"] += 1
            submitted = (record["input_hash"], record["decisions"], record["certificate"])
            if stable is None:
                stable = submitted
            require(
                stable == submitted and data["input_hash"] == stable[0], "changed inputs or plan"
            )
            book = Book(x, state, future)
            max_diff = max(max_diff, check_record(record, expected, book, seed, case))
            scored = book.surface()
            hindsight = float(scored.max())
            require(abs(float(data["oracle"]) - hindsight) <= EPSILON, "hindsight")
            count["negative_oracle_" + case] += int(hindsight < 0)
            results[case + "_oracle"].append(hindsight)
            for name, i in chosen.items():
                require(int(data[name + "_idx"]) == i, "CSV index")
                value = float(scored[i])
                require(abs(value - float(data[name])) <= EPSILON, "CSV score")
                count["negative_" + case + "_" + name] += int(value < 0)
                results[case + "_" + name].append(value)
                alt = extended[name]
                alternate_value = float(scored[alt]) if alt != len(GRID) else 0.0
                count["negative_" + case + "_" + name + "_optional"] += int(alternate_value < 0)
                results[case + "_" + name + "_optional"].append(alternate_value)
            gap = float(scored[chosen["candidate"]] - scored[chosen["reference"]])
            require(abs(float(data["delta"]) - gap) <= EPSILON, "CSV gap")
            results[case + "_difference"].append(gap)
            diffs.append(gap)
        results["primary"].append(fmean(diffs))
        count["positive_primary"] += int(fmean(diffs) > 1e-8)
    for case in CASES:
        require(
            count["negative_oracle_" + case] == summary["scenarios"][case]["oracle_negative"],
            "negative oracle count",
        )
    return dict(
        disclaimer=NOTICE,
        development_only=True,
        seeds=len(SEEDS),
        records=len(table),
        methods=len(NAMES),
        menus=len(GRID),
        csv_sha256=summary["csv_sha256"],
        worker_summary_sha256=sha((PATH / "summary.json").read_bytes()),
        qa_code={p.name: sha(p.read_bytes()) for p in Path(__file__).parent.glob("*.py")},
        max_abs_record_error=max_diff,
        means_k={k: fmean(v) for k, v in sorted(results.items())},
        counts=dict(sorted(count.items())),
    )


if __name__ == "__main__":
    print(json.dumps(review(), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))
