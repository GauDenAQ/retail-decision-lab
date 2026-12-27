"""Recalculate from protocol. Fail on omitted, repeated or mis-keyed rows."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean, stdev, median

import lab  # noqa: F401
import numpy as np
from scipy.special import stdtr, stdtrit

ROOT = Path(__file__).resolve().parents[2]
J = ROOT/"research/journey/evidence"
M = ROOT/"research/merchant"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
J_NAMES = ("none", "fifo", "rate", "rolling", "booked", "candidate", "timing_now", "timing_wait")
J_CASES = ("base", "fast", "late_harm", "null")
M_NAMES = ("none", "uniform", "gross", "bank", "reference", "covered", "candidate", "greedy", "perfect")
M_CASES = ("stable", "cycling", "switch")
J_SEAL = "4e51169cc9811c2662371b7f258a837129bd477680863c8bcbe359ac5a3cac42"
M_SEAL = "89cd90d446c5824a8c67c8a7da03e9aa00e6c13b3c53d8b969dae25466c87886"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def lf(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def digest(obj):
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(s.encode()).hexdigest()


def indexed(path, *keys):
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        assert len(set(reader.fieldnames)) == len(reader.fieldnames)
        rows = {}
        for row in reader:
            assert None not in row and None not in row.values()
            assert row.pop("notice" if "notice" in row else "disclaimer") == NOTICE
            key = tuple(row.pop(k) for k in keys)
            assert key not in rows, (path.name, key)
            rows[key] = row
    return rows


def journey_ids(phase):
    if phase == "develop":
        return list(range(6101, 6113))
    assert phase == "confirm"
    return [int(sha256(f"RDL61-confirm-v1-{i}".encode("ascii")).hexdigest()[:32], 16)
            for i in range(100)]


def merchant_ids(phase):
    return read(M/"cohort.json")[phase]


def contrast(values, ids=None):
    n = len(values)
    a, sd = fmean(values), stdev(values)
    se = sd/math.sqrt(n)
    width = float(stdtrit(n-1, .975))*se
    order = sorted(values)
    k, r = divmod(n-1, 10)
    cut = order[k]+(order[k+1]-order[k])*r/10
    eps = 0 if ids is None else 1e-8
    result = dict(n=n, mean=a, sd=sd, median=median(values), p10=cut,
                  ci95=[a-width, a+width] if sd or ids else None,
                  wins=sum(v > eps for v in values), ties=sum(abs(v) <= eps for v in values),
                  losses=sum(v < -eps for v in values))
    if ids is None:
        result.update(low=min(values), high=max(values))
    else:
        result.update(min=min(values), max=max(values), weakest_seed=ids[values.index(min(values))],
                      strongest_seed=ids[values.index(max(values))],
                      p_two_sided=float(2*stdtr(n-1, -abs(a)/se)) if se else None)
    return result


def same(got, expected, tol=1e-6):
    if isinstance(expected, dict):
        assert isinstance(got, dict) and got.keys() == expected.keys(), (got.keys(), expected.keys())
        for k, x in expected.items():
            try:
                same(got[k], x, tol)
            except AssertionError as e:
                raise AssertionError((k, str(e)[:260])) from e
    elif isinstance(expected, (tuple, list)):
        assert isinstance(got, (tuple, list)) and len(got) == len(expected)
        for a, b in zip(got, expected, strict=True):
            same(a, b, tol)
    elif type(expected) in (int, float):
        assert type(got) in (int, float) and math.isfinite(got) and abs(got-expected) <= tol, (got, expected)
    else:
        assert type(got) is type(expected) and got == expected, (got, expected)


def choose(groups, limits, *, real=False):
    """Independent Bellman recursion by stacking all alternatives then argmax.
    Each alternative is (label, cost tuple, profit). Reverse traversal prefers omission on ties.
    """
    shape = tuple(k+1 for k in limits)
    best = np.zeros(shape, dtype=float if real else np.int64)
    back = []
    for i, options in groups:
        covers = [best]
        for _, costs, value in options:
            a = np.full_like(best, -10**15)
            src = tuple(slice(0, max(0, b-c)) for c, b in zip(costs, shape))
            dst = tuple(slice(c, None) for c in costs)
            a[dst] = best[src]+value
            covers.append(a)
        candidates = np.stack(covers)
        best = candidates.max(axis=0)
        # Real-valued plans compare within 1e-9 of the optimum.
        pick = (candidates >= best-1e-9).argmax(axis=0) if real else candidates.argmax(axis=0)
        back.append((i, options, pick.astype(np.uint8)))
    selected = {}
    remaining = limits
    for i, options, selector in reversed(back):
        k = int(selector[remaining])
        if k:
            label, costs, _ = options[k-1]
            selected[i] = label
            remaining = tuple(a-b for a,b in zip(remaining, costs))
    return selected, best[limits].item()

