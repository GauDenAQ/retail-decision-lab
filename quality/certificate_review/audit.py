"""Audit both archived experiments. No imports from planning or certificate packages."""

from __future__ import annotations

from collections import Counter

from . import NOTICE, UNIT
from .contract import Book, canonical, check, integer, same, stamp
from .metrics import ROUTES, original, additional
from .panel import FOLLOW, HOME, METHODS, PANEL, QUICK, cases, decode, pinned
from .proof import screen, validate


def force_overlap(intervals):
    check(max(x["best_score"] for x in intervals) <= min(x["upper"] for x in intervals),
          "disjoint certified intervals")


def main_claim(book, submitted, claim, info):
    stats = {}
    result = validate(book, submitted, claim, stats)
    same(info["summary"], result, "primary published report")
    check(info["bytes"] == len(canonical(claim)), "certificate byte length")
    check(info["method"] == claim["proof"]["method"], "primary proof method")
    search = info["search"]
    check(search["open"] is bool(result["open_gap"]), "search status")
    for key, limit in (("operations", 40_000_000), ("expanded", 120000), ("nodes", 127),
                       ("half_peak", 450000), ("dp_peak", 4096)):
        integer(search[key], 0, limit)
    if "group_count" in stats:
        same([stats["group_count"], stats["column_count"]],
             [search["residual_groups"], search["residual_actions"]], "retained variables")
    return result, stats


def after_claim(book, claim, row, name, item):
    s = claim["summary"]
    q = book.prices(claim["proof"]["prices"])
    check(screen(book, q, s["best_score"], {}), "supplementary relaxation failed")
    fields = dict(profile=row["profile"], phase=row["phase"], seed=row["seed"], method=name,
                  certificate_sha256=stamp(claim), score=s["best_score"], primary_upper=s["upper"],
                  second_upper=s["best_score"], open_gap=0, original_status="optimal", reason="enumerated")
    same({k: item[k] for k in fields}, fields, "post-hoc review")
    integer(item["states"], 1, 32768)
    return dict(seed=row["seed"], planner=name, score=s["best_score"], main_gap=s["open_gap"])


def quick_claim(book, submitted, original_claim, row, name, tag, reports, i):
    order = ROUTES[i % 4:] + ROUTES[:i % 4]
    fields = dict(planner=name, order=order, phase=row["phase"], profile=row["profile"],
                  seed=row["seed"], schedule_sha256=stamp(submitted))
    same({k: tag[k] for k in fields}, fields, "timed schedule identity and order")
    check(set(reports) == tag["modes"].keys() == set(ROUTES), "follow-up methods")
    same(reports["ordinary"], original_claim, "ordinary repeat differs")
    results = []
    for mode in order:
        record = reports[mode]
        out = validate(book, submitted, record, {}, allow_screen=mode != "ordinary")
        results.append(out)
        values = dict(score=out["best_score"], upper=out["upper"], gain=out["gain"], affected=out["affected"],
                      original=out["original_status"], hash=stamp(record), method=record["proof"]["method"])
        saved = tag["modes"][mode]
        same({k: saved[k] for k in values}, values, "follow-up summary")
        if mode == "screen0":
            check(record["proposal"] is None, "screen0 may not replace a schedule")
    return results


def inspect(*, followup, progress=False):
    main = pinned(HOME / "results.json")
    measures = original(main)
    if followup:
        after = pinned(FOLLOW / "after.json")
        follow = pinned(FOLLOW / "timings.json")
        check(after["archive_sha256"] == follow["primary_sha256"] == PANEL and
              after["scope"] == "post_hoc_all_open_only" and follow["proofs_sha256"] == QUICK and
              follow["scope"] == "post_hoc_oracle_screen", "follow-up provenance")
        supplemental, timing = additional(follow)
        cases_after = iter(after["rows"])
        extras = iter(zip(follow["rows"], decode(FOLLOW / "quick.jsonl.gz", QUICK), strict=True))
    entries, pending = [], []
    counter = Counter()
    methods = Counter()
    max_states = max_dims = 0
    jobs = 0
    for row, problem, pair in cases(main):
        book = Book(problem)
        intervals = []
        plans = {}
        for name in METHODS:
            claim = pair[name]
            submitted = claim["original"]
            check(type(submitted) is dict, "expected six fields for benchmark schedules")
            summary, stats = main_claim(book, submitted, claim, row[name])
            methods[claim["proof"]["method"]] += 1
            intervals.append(summary)
            counter.update(stats)
            max_states = max(max_states, stats.get("peak_states", 0))
            max_dims = max(max_dims, stats["dimensions"])
            plans[name] = dict(original=summary["original_score"], lower=summary["best_score"],
                               upper=summary["upper"], affected=summary["affected"],
                               changed_rows=summary["row_edits"], stats=stats)
            if followup:
                if summary["open_gap"]:
                    pending.append(after_claim(book, claim, row, name, next(cases_after)))
                timed, records = next(extras)
                intervals.extend(quick_claim(book, submitted, claim, row, name, timed, records, jobs))
            jobs += 1
        force_overlap(intervals)
        entries.append(dict(profile=row["profile"], seed=row["seed"], phase=row["phase"],
                            digest=row["problem_sha256"], **plans))
        if progress:
            print(row["profile"], row["seed"], row["phase"], "ok", flush=True)
    check(jobs == 60, "primary coverage")
    result = dict(disclaimer=NOTICE, unit=UNIT, scenarios=len(entries), schedules=jobs,
                  archive_sha256=PANEL, methods=dict(methods), max_dimensions=max_dims,
                  max_half_states=max_states, sums={k: v for k, v in counter.items()
                                                   if k not in ("peak_states", "dimensions")},
                  primary=measures["all"], checks=entries)
    if followup:
        check(next(extras, None) is None and next(cases_after, None) is None, "extra follow-up")
        result["followup"] = dict(archive_sha256=QUICK, prior_open=pending, timings_count=jobs*4,
                                  methods=supplemental["all"], sensitivity=timing)
    return result

