"""Inputs and validation shared by the numeric and physical reviews."""

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "research" / "service_level"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("shift", "base", "reversal")
FIXED = ("periodic", "baseline", "reference")
NEW = ("premium", "shield", "reserve")
METHODS = FIXED + ("simple", "candidate", "state") + NEW
COST = ("operating_k", "full_k", "direct_k")
FROZEN = {
    "LOCK.json": "08a65686899d1e9133fc44ff0df9c4c0a4267859d02c248bdc6d453f1138b5fc",
    "evaluation.json": "21221ce50a00fdcdbd00fae32b730cb3aa4889cb58d78bf90c04c4984ba99921",
    "evaluation.csv": "f447d435d0c73b38a9c35827fd7d846e145abc9d8434ee2cc2b01459dbea0160",
    "evaluation_days.csv": "a5c4185d2eb6a43949e603c5a0b9bfee841f7b8eae46d6b3033966b8fb3824ef",
    "evaluation_prefix.csv": "2f4cc8acc1a407fc3a3c1b3b192b1e919c0334338fcf62e5117c75d8d827149d",
}


def require(ok, where):
    if not ok:
        raise ValueError(str(where))


def same(actual, wanted, where):
    if isinstance(wanted, dict):
        require(type(actual) is dict and actual.keys() == wanted.keys(), where)
        for k, value in wanted.items():
            same(actual[k], value, f"{where}.{k}")
    elif isinstance(wanted, list):
        require(type(actual) is list and len(actual) == len(wanted), where)
        for i, pair in enumerate(zip(actual, wanted, strict=True)):
            same(*pair, f"{where}[{i}]")
    elif type(wanted) is float:
        # A t endpoint near zero may cancel two large terms. The SciPy
        # and integrated critical values differ by 1.01e-11 at df=149.
        tol = 2e-8 if ".ci95[" in where else 2e-10
        require(
            type(actual) in (int, float)
            and math.isclose(actual, wanted, rel_tol=2e-11, abs_tol=tol),
            where,
        )
    else:
        require(type(actual) is type(wanted) and actual == wanted, where)


def read(filename):
    return json.loads((STUDY / filename).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def locked():
    for file, digest in FROZEN.items():
        same(sha(STUDY / file), digest, file)
    record = read("LOCK.json")
    for name, digest in record["source_sha256_lf"].items():
        same(sha(ROOT / name), digest, name)
    same(record["selected"], "premium", "locked choice")
    ids = read("cohort.json")
    earlier = json.loads((ROOT / "adaptive" / "pilot-plan.json").read_text(encoding="utf-8"))
    full = ids["development"] + ids["evaluation"]
    require(
        len(ids["development"]) == 32
        and len(ids["evaluation"]) == 150
        and len(set(full)) == 182
        and all(type(i) is int and 2**41 <= i < 2**42 for i in full)
        and set(full).isdisjoint(earlier["refill"]),
        "cohort",
    )
    return ids


def _value(k, v):
    if k in {"scene", "method", "decision_hash", "input_hash", "record_hash", "notice"}:
        return v
    if k in ("met", "low_and_met"):
        return {"True": True, "False": False}[v]
    if v == "":
        return None
    if k in {
        "fill_rate",
        "score",
        "miss_pp",
        "worst_decile",
        "worst_machine",
        "factor4",
        "factor7",
        "factor10",
    }:
        x = float(v)
        require(math.isfinite(x), k)
        return x
    return int(v)


def table(file, keys, domain):
    rows = {}
    with (STUDY / file).open("r", encoding="utf-8", newline="") as stream:
        for raw in csv.DictReader(stream):
            same(raw.pop("notice"), NOTICE, file)
            row = {k: _value(k, v) for k, v in raw.items()}
            key = tuple(row[k] for k in keys)
            require(key not in rows, (file, key))
            rows[key] = row
    same(set(rows), set(domain), file)
    return rows


def inputs(phase, ids):
    from itertools import product

    all_rows = table(phase + ".csv", ["seed", "scene", "method"], product(ids, SCENES, METHODS))
    prefix = table(phase + "_prefix.csv", ["seed", "scene"], product(ids, SCENES))
    days = table(
        phase + "_days.csv", ["scene", "method", "day"], product(SCENES, METHODS, range(14))
    )
    return all_rows, prefix, days
