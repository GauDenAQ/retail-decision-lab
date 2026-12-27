"""Paired descriptive summaries. One unit is a shift, never a method or individual job."""

from __future__ import annotations

import csv
import io
from math import sqrt
from statistics import mean, stdev

from .market import DEVELOPMENT, METHODS, NOTICE, SCENARIOS, UNIT

MEASURES = ("score gross late_fee owner_fee change_fee queue_fee on_time late queued guarded "
            "moves cancelled retained added switches wait_p50 wait_p95 peak_load_bp minutes "
            "overtime violations").split()
DELTAS = ("nominal", "expected", "gap", "ceiling")
FEES = ("late_fee", "owner_fee", "change_fee", "queue_fee")
POLICIES = (*METHODS[:3], "screen", METHODS[3])
T_975_DF29 = 2.045229642132703


def _rounded(x):
    if isinstance(x, dict):
        return {key: _rounded(v) for key, v in x.items()}
    if isinstance(x, list):
        return [_rounded(v) for v in x]
    return round(x, 6) if type(x) is float else x


def table(rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def flatten(rec, screen):
    data = []
    for k in POLICIES:
        method = screen if k == "screen" else rec["methods"][k]
        d = rec["diagnostics"]["screen"] if k == "screen" else rec["decisions"][k]
        row = {key: rec[key] for key in ("profile", "seed", "scenario", "n", "input_hash",
                                        "decisions_hash", "unit")}
        row["policy"] = k
        row.update({name: method[name] for name in MEASURES})
        row.update({name: d[name] for name in DELTAS})
        row.update(status=d["status"], assigned=rec["n"] - len(d["queue"]),
                   locked=len(rec["problem"]["locked"]), notice=NOTICE)
        data.append(row)
    return data


def contrast(left, right, key="score", waive=None):
    if len(left) != len(DEVELOPMENT) or len(right) != len(left):
        raise ValueError("Incomplete panel")
    vals = []
    for a, b in zip(left, right):
        if any(a[x] != b[x] for x in ("seed", "profile", "scenario", "input_hash")):
            raise ValueError("Not paired")
        vals.append(a[key] - b[key] + (a[waive] - b[waive] if waive else 0))
    avg, sd = mean(vals), stdev(vals)
    margin = T_975_DF29 * sd / sqrt(len(vals))
    worst, best = min(vals), max(vals)
    return dict(n=len(vals), mean=avg, sd=sd, min=worst, max=best,
                worst_seed=left[vals.index(worst)]["seed"], best_seed=left[vals.index(best)]["seed"],
                wins=sum(v > 0 for v in vals), ties=vals.count(0), losses=sum(v < 0 for v in vals),
                descriptive_ci95=[avg - margin, avg + margin])


def summarize(rows):
    result = dict(schema="shift-development/1", unit=UNIT, notice=NOTICE,
                  primary="absence", comparator="reference", kpi="score",
                  seeds=list(DEVELOPMENT), profile="small", scenarios={})
    if len(rows) != len(DEVELOPMENT) * len(SCENARIOS) * len(POLICIES):
        raise ValueError("Bad panel size")
    for scenario in SCENARIOS:
        by = {}
        for k in POLICIES:
            by[k] = sorted((r for r in rows if r["policy"] == k and r["scenario"] == scenario),
                           key=lambda r: r["seed"])
            if [r["seed"] for r in by[k]] != list(DEVELOPMENT):
                raise ValueError("Seeds differ")
            for q in by[k]:
                if (q["profile"] != "small" or q["violations"] or q["overtime"]
                        or q["score"] != q["gross"] - sum(q[f] for f in FEES)
                        or q["on_time"] + q["late"] + q["queued"] != q["n"]
                        or q["nominal"] + q["gap"] != q["ceiling"] or q["gap"] < 0):
                    raise ValueError("Accounting error")
        methods = {}
        for k, values in by.items():
            averages = {m: mean(r[m] for r in values) for m in (*MEASURES, *DELTAS)}
            methods[k] = dict(mean=averages, bound_met=sum(r["gap"] == 0 for r in values))
        cand = by["candidate"]
        ref = by["reference"]
        pair = {k: contrast(cand, by[k]) for k in POLICIES if k != "candidate"}
        waive = {k: contrast(cand, ref, waive=k) for k in FEES}
        result["scenarios"][scenario] = dict(
            policies=methods, candidate_minus=pair, waived=waive,
            screen_minus_reference=contrast(by["screen"], ref),
            on_time_difference=contrast(cand, ref, "on_time"),
            expected_difference=contrast(cand, ref, "expected"),
            nominal_difference=contrast(cand, ref, "nominal"),
        )
    return _rounded(result)
