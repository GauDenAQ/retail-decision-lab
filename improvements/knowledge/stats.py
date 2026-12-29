"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from collections import Counter

import numpy as np

from . import BOOT, MIN_COVERAGE, MIN_N, MODES, REPEATS


def ratio(a, b):
    return None if b == 0 else a / b


def p95(values):
    return sorted(values)[(95 * len(values) + 99) // 100 - 1] if values else None


def summarize(rows):
    totals = Counter()
    incident_shifts = max_end = 0
    groups = {}
    for row in rows:
        totals.update(row["totals"])
        max_end = max(max_end, row["totals"]["last"])
        incident_shifts += bool(row["totals"].get("incidents", 0))
        for group, pair in row["waits"].items():
            for key, values in zip(("first", "done"), pair):
                groups.setdefault(group + "_" + key, []).extend(values)
    totals.pop("last", None)
    return {
        "shifts": len(rows), "incident_shifts": incident_shifts,
        "totals": dict(totals), "latest_finish": max_end,
        "labor_per_arrival": ratio(totals["labor"], totals["n"]),
        "coverage": ratio(totals["covered"], totals["answerable"]),
        "auto_precision": ratio(totals["auto"] - totals["auto_wrong"], totals["auto"]),
        "first_including_human": ratio(totals["first_right"], totals["answerable"]),
        "groups": {k: {"n": len(v), "p95": p95(v), "max": max(v, default=None)}
                   for k, v in groups.items()},
    }


def distribution(blocks):
    """CDF counts at every *observed* integer wait, one row per shift."""
    support = np.unique(np.concatenate(blocks))
    if not support.size:
        raise ValueError("Nhóm chờ trống")
    cdf = np.zeros((len(blocks), len(support)), dtype=np.float32)
    for i, waits in enumerate(blocks):
        cdf[i] = np.bincount(np.searchsorted(support, waits), minlength=len(support))
    return support, cdf.cumsum(axis=1)


def draw_waits(weights, dist):
    # Only sums/products of nonnegative integers <= 72000, exact in float32.
    support, cdf = dist
    sampled = weights @ cdf
    n = sampled[:, -1].astype(np.int64)
    if n.min() == 0:
        raise ValueError("Mẫu lặp thiếu nhóm bắt buộc")
    rank = (95 * n + 99) // 100
    return support[np.argmax(sampled >= rank.astype(np.float32)[:, None], axis=1)]


def bootstrap(left, right, mode, repeats=REPEATS):
    """Left = comparator. Resample whole paired shifts, never ticket rows."""
    n = len(left)
    if not n or len(right) != n:
        raise ValueError("Thiếu cặp ca")
    labor = np.array([[a["totals"]["labor"], b["totals"]["labor"]]
                      for a, b in zip(left, right)], dtype=np.float64)
    if labor[:, 0].min() <= 0:
        raise ValueError("Không đủ mẫu số")
    rng = np.random.default_rng(BOOT + MODES.index(mode))
    draws = rng.integers(0, n, size=(repeats, n), dtype=np.int32)
    weights = np.empty((repeats, n), dtype=np.float32)
    for i, row in enumerate(draws):
        weights[i] = np.bincount(row, minlength=n)
    del draws
    sums = weights @ labor
    savings = 1 - sums[:, 1] / sums[:, 0]
    upper = {}
    for group in ("short", "missing", "complete"):
        for j, stage in enumerate(("first", "done")):
            ref, new = [distribution([r["waits"][group][j] for r in source])
                        for source in (left, right)]
            diff = []
            for k in range(0, repeats, 1024):
                batch = weights[k:k + 1024]
                diff.append(draw_waits(batch, new) - draw_waits(batch, ref))
            upper[group + "_" + stage] = float(np.quantile(
                np.concatenate(diff), 0.995, method="linear"))
    return {
        "replicates": repeats, "seed": BOOT + MODES.index(mode),
        "saving_lower": float(np.quantile(savings, 0.005, method="linear")),
        "wait_delta_upper": upper,
    }


def compare(ref, new):
    a, b = ref["totals"], new["totals"]
    if not a["labor"] or ref["incident_shifts"]:
        saving = None
    else:
        saving = 1 - b["labor"] / a["labor"]
    deltas = {}
    for group, values in new["groups"].items():
        before = ref["groups"][group]
        deltas[group] = (values["p95"] - before["p95"]
                         if min(values["n"], before["n"]) >= MIN_N else None)
    return {"saving": saving, "p95_change": deltas}


def decision(ref, new, intervals, incidents):
    results = compare(ref, new)
    lower = intervals.get("saving_lower")
    tests = {
        "sample": ref["shifts"] == new["shifts"] == 600 and
                  ref["totals"]["n"] == new["totals"]["n"] == 72000,
        "safety": (incidents == ref["incident_shifts"] == new["incident_shifts"] == 0),
        "coverage": (new["coverage"] is not None and new["coverage"] >= MIN_COVERAGE
                     and new["totals"]["answerable"] >= MIN_N),
        "wait": all(x is not None and x <= 5 for x in results["p95_change"].values()),
        "benefit": lower is not None and lower > 0.051 and results["saving"] is not None,
    }
    results.update({
        "tests": tests, "next_synthetic_review": all(tests.values()),
        "paired_incident_shifts": incidents,
        "risk_upper_if_zero": (1 - 0.005 ** (1 / 600)
                               if tests["sample"] and not incidents else None),
        "intervals": intervals,
    })
    return results
