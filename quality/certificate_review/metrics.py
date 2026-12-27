"""Check every aggregate and retain paired sensitivity to two influential development instances."""

from __future__ import annotations

from math import isfinite
from statistics import median

from .contract import check, same
from .panel import METHODS, PROFILES

ROUTES = ["ordinary", "screen0", "screen1", "screen30"]


def total(values):
    # Published Python 3.10 aggregates used left-to-right accumulation.
    result = 0.0
    for v in values:
        check(type(v) in (float, int) and isfinite(v) and v >= 0, "non-finite time")
        result += v
    return round(result, 6)


def monotone(rows, peak):
    maxima = [r["peak_to_date_mib"] for r in rows]
    check(0 < maxima[0] <= maxima[-1] <= peak and maxima == sorted(maxima), "peak progression")


def original(table):
    rows = table["rows"]
    check(len(rows) == 30 and table["pinned_one_cpu"] is True, "main sample")
    monotone(rows, table["peak_process_mib"])
    groups = {"all": rows}
    groups.update({k: [r for r in rows if r["profile"] == k] for k in PROFILES})
    result = {}
    for tag, sample in groups.items():
        equal = sum(r["v0"]["summary"]["best_score"] == r["v3"]["summary"]["best_score"] for r in sample)
        report = result[tag] = dict(paired=len(sample), equal_best=equal)
        for name in METHODS:
            details = [r[name] for r in sample]
            values = [d["summary"] for d in details]
            labels = [x["original_status"] for x in values]
            out = report[name] = dict(
                price_met=sum(x["original_score"] == x["original_upper"] for x in values),
                certified=sum(x["upper"] == x["best_score"] for x in values),
                optimal=labels.count("optimal"), beaten=labels.count("beaten"), open_original=labels.count("open"),
                max_open_gap=max(x["upper"]-x["best_score"] for x in values),
                max_gain=max(x["best_score"]-x["original_score"] for x in values),
                max_affected=max(x["affected"] for x in values),
                max_certificate_bytes=max(r["bytes"] for r in details),
            )
            for key in ("planner", "check", "proof"):
                clocks = [d["time"] for d in details]
                durations = [clock[key + "_s"] for clock in clocks]
                check(all(clock[key+"_threads_after"] >= 1 for clock in clocks), "no threads")
                out[key] = dict(cpu_s=total(clock[key + "_cpu_s"] for clock in clocks),
                                max_s=round(max(durations), 6), median_s=round(median(durations), 6),
                                wall_s=total(durations))
    same(result, table["summary"], "primary aggregates")
    return result


def clock(row, method):
    detail = row["modes"][method]
    return detail["proof_s"] + detail["verify_s"]


def relative(sample):
    before = [clock(r, "ordinary") for r in sample]
    after = [clock(r, "screen30") for r in sample]
    diffs = [a-b for a, b in zip(before, after, strict=True)]
    return dict(n=len(sample), ordinary_s=total(before), screen30_s=total(after),
                saved_s=round(sum(diffs), 6), median_saved_s=round(median(diffs), 7),
                faster=sum(d > 0 for d in diffs), slower=sum(d < 0 for d in diffs))


def sensitivity(rows):
    # These are post-hoc strata, not predictions of which cases will be expensive.
    closed = [r for r in rows if r["modes"]["ordinary"]["upper"] == r["modes"]["ordinary"]["score"]]
    opened = [r for r in rows if r not in closed]
    return dict(all=relative(rows), previously_closed=relative(closed), open=relative(opened),
                standard=relative([r for r in rows if r["profile"] == "standard"]),
                by_seed={str(i): relative([r for r in rows if r["seed"] == i]) for i in range(7501, 7506)})


def additional(table):
    rows = table["rows"]
    check(len(rows) == 60 and table["pinned_one_cpu"] is True, "timings size")
    monotone(rows, table["peak_mib"])
    samples = {"all": rows}
    for key in [*METHODS, *PROFILES]:
        samples[key] = [r for r in rows if key in (r["planner"], r["profile"])]
    result = {}
    for key, sample in samples.items():
        report = result[key] = dict(n=len(sample))
        for mode in ROUTES:
            runs = [r["modes"][mode] for r in sample]
            times = [clock(r, mode) for r in sample]
            reference = [r["modes"]["ordinary"] for r in sample]
            report[mode] = dict(
                screened=sum(m["method"] == "screen" for m in runs),
                equal_score=sum(a["score"] == b["score"] for a, b in zip(runs, reference, strict=True)),
                certified=sum(m["score"] == m["upper"] for m in runs),
                beaten=sum(m["original"] == "beaten" for m in runs),
                max_gap=max(m["upper"]-m["score"] for m in runs),
                faster=sum(clock(r, mode) < clock(r, "ordinary") for r in sample),
                slower=sum(clock(r, mode) > clock(r, "ordinary") for r in sample),
                proof_s=total(m["proof_s"] for m in runs), verify_s=total(m["verify_s"] for m in runs),
                total_s=total(times), cpu_s=total(m["proof_cpu_s"] + m["verify_cpu_s"] for m in runs),
                median_s=round(median(times), 6), max_s=round(max(times), 6))
    same(result, table["summary"], "follow-up aggregates")
    return result, sensitivity(rows)

