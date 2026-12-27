"""Public reproducibility checks for four release families. Standard library only."""

import csv
import io
import json
from hashlib import sha256
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def close(observed, expected, label, *, atol=1e-7, rtol=1e-12):
    require(
        type(observed) in (int, float)
        and type(expected) in (int, float)
        and isclose(observed, expected, abs_tol=atol, rel_tol=rtol),
        label,
    )


def digest(data):
    return sha256(data).hexdigest()


def lf(path):
    return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")


def parse(data):
    def unique(entries):
        obj = dict(entries)
        require(len(obj) == len(entries), "duplicate JSON key")
        return obj

    def invalid(tag):
        raise ValueError("nonfinite number: " + tag)

    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def read(path):
    return parse(lf(path))


def table(path, checksum, count):
    raw = lf(path)
    require(digest(raw) == checksum, f"changed CSV {path}")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    columns = reader.fieldnames
    require(columns and len(columns) == len(set(columns)), f"headers {path}")
    rows = list(reader)
    require(
        len(rows) == count
        and all(None not in r and None not in r.values() for r in rows),
        f"CSV shape {path}",
    )
    return rows


def signed_plan(path, signature):
    raw = lf(path)
    require(digest(raw) == lf(signature).split()[0].decode(), "plan hash " + path)
    return parse(raw)


def assignments(plan, keys):
    require(set(plan) == set(keys), "study names")
    seeds = [seed for key in keys for seed in plan[key]]
    require(
        all(len(plan[key]) == 100 for key in keys)
        and len(seeds) == len(set(seeds))
        and all(type(s) is int and s > 0 for s in seeds),
        "study seeds",
    )
    return set(seeds)


def replacement(initial, final, keys, study):
    first = assignments(initial, keys)
    assignments(final, keys)
    require(not first.intersection(final[study]), "reused failed panel")
    for k in keys:
        if k != study:
            require(initial[k] == final[k], "non-replaced plan changed")
