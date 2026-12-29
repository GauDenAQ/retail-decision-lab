"""Post-hoc correction using the original sealed decisions, without refitting."""

import argparse
import csv
from io import StringIO
from pathlib import Path

from quality.shift_review.ledger import Shift
from research.appointment_trial import registry
from research.appointment_trial.registry import digest, need, same, sha
from research.shift_assignment import market
from research.shift_assignment.plan import Board

from . import arrival_grade, arrival_trial, arrivals, causal, grade, trial

PACK = trial.PACK / "causal"
FIELDS = ("booked", "bad_R30", "cancel_R30", "score_delta", "bad_delta", "net_delta",
          "rescued", "new_bad", "cancel_delta", "lost", "added", "wait_longer", "wait_shorter",
          "raw_down", "new_early", "distance_up", "r30_changed", "changed")


def independent(b, routes, durations, leads, radius):
    """Offline interval reconciliation, independent of the minute controller."""
    b.check(routes)
    booked, trace = {}, []
    for row in b.p["prior"]:
        t = 0
        for i in row:
            booked[i] = t
            t += b.jobs[i]["minutes"]
    cut, horizon = b.p["cut"], b.p["horizon"]
    assigned = {i for row in routes for i in row}
    ready = [cut] * b.m
    for i, j, t, end in b.p["locked"]:
        if end is None:
            ready[j] = t + durations[i]
            trace.append((ready[j], j, i, "end"))
    items = {}
    for i in b.ids:
        if i not in assigned:
            trace.append((cut, -1, i, "unplanned"))
        items[i] = dict(id=i, phase="pending", appointment=booked.get(i), start=None, worker=None,
                        net=-b.p["queue_fee"] - b.p["change_fee"] * (i in b.old))
    for j, row in enumerate(routes):
        now = ready[j]
        for i in row:
            deadline = horizon - b.period[i] - 5
            if i in booked:
                release = max(cut, booked[i]-leads[i])
                # Closed form for the greatest supported epoch not exceeding the limit.
                bound = min(deadline, booked[i] + radius)
                last = max(cut, bound - (bound-booked[i]) % 5)
                possible = max(cut, booked[i]-radius) <= deadline
            else:
                release, last, possible = cut, cut, cut <= deadline
            if now > deadline or not possible:
                trace.append((now, j, i, "no_slot"))
            elif release > deadline:
                now = max(now, last)
                trace.append((now, j, i, "not_seen"))
            else:
                opened = max(now, release)
                now = opened + durations[i]
                need(now <= horizon, "Overtime")
                trace.extend(((opened, j, i, "start"), (now, j, i, "end")))
                gain = b.gain[i, j] - (b.loss[i] if now > b.jobs[i]["due"] else 0)
                items[i].update(start=opened, worker=j, net=items[i]["net"] + gain)
    results = dict(items=list(items.values()), score=sum(it["net"] for it in items.values()),
                   cancelled=sum(i in booked and item["start"] is None for i, item in items.items()))
    return results, sorted(trace, key=lambda row: row[:2])


def checked(board, book, routes, durations, leads, radius):
    result, log = causal.settle(book, routes, durations, leads, radius)
    other, events = independent(board, routes, durations, leads, radius)
    need(result == other and log == events, "Outcome or decision timestamp mismatch")
    original = arrivals.settle(book, routes, durations, leads)
    if radius == 0:
        need(original == result, "Known appointments changed")
    return result, int(original != result)


def case(record):
    p, durations = market.prepare(record["seed"], "absence", "small")
    same(digest(p), record["input_sha256"], "Input mismatch")
    b, book = Board(p), Shift(p)
    try:
        anchor = arrival_grade.check_selection(p, b, record, True)
        revised = causal.decide(p, anchor)
        variants = {**record["variants"], "causal": revised}
        same(causal.decide(p, anchor, radius=0), variants["idle"], "Known-arrival plan changed")
        scenarios = [("known", (0,)*b.n, ("idle", "robust", "aligned", "by_arrival"))]
        scenarios += [scene for scene in arrival_grade.scenarios(record["seed"], b.n)
                      if scene[0] != "available"]
        for scene, leads, methods in scenarios:
            radius = 0 if scene == "known" else 15
            old, r30_changed = checked(b, book, anchor, durations, leads, radius)
            for method in (*methods, "causal"):
                new, changed = checked(b, book, variants[method], durations, leads, radius)
                # Check the corrected robust variant in the full domain and the
                # original idle policy only when appointments are known exactly.
                guard = method == "causal" or (scene == "known" and method == "idle")
                tag = "robust" if guard else "descriptive"
                metrics, examples = arrival_grade.outcomes(old, new, scene, tag)
                metrics.update(changed=changed, r30_changed=r30_changed,
                               revised=int(revised != variants["robust"]))
                yield scene, method, metrics, examples
    finally:
        b.prefix.cache_clear()


def evaluate():
    records = arrival_trial.opened(arrival_trial.PACK)
    outcomes, examples = {}, {}
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["seed", "scenario", "method", *FIELDS, "revised", "notice"])
    for record in records:
        for scene, method, row, extra in case(record):
            outcomes.setdefault(scene, {}).setdefault(method, []).append(row)
            if "new_bad" in extra:
                examples.setdefault(scene, {}).setdefault(
                    method, dict(seed=record["seed"], **extra["new_bad"]))
            writer.writerow([record["seed"], scene, method, *(row[k] for k in FIELDS),
                             row["revised"], market.NOTICE])
    rows = buffer.getvalue().encode("utf8")
    summary = dict(notice=market.NOTICE, unit=market.UNIT, count=len(records),
                   design="post_hoc_fixed_routes",
                   seal_sha256=digest(trial.read(arrival_trial.PACK/"seal.json")),
                   csv_sha256=sha(rows), examples=examples, groups={})
    for scene, variants in outcomes.items():
        base = variants["idle"]
        group = dict(bad_R30=sum(r["bad_R30"] for r in base),
                     cancelled_R30=sum(r["cancel_R30"] for r in base),
                     r30_changed=sum(r["r30_changed"] for r in base),
                     revised=sum(r["revised"] for r in base), methods={})
        for name, sample in variants.items():
            need(len(sample) == 256, "Missing shifts")
            target = group["methods"][name] = grade._summarize(sample)
            for key in ("lost", "added", "changed", "more_late_minutes"):
                target[key] = sum(row[key] for row in sample)
        summary["groups"][scene] = group
    return summary, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("score", "verify"))
    parser.add_argument("out", type=Path, nargs="?", default=PACK)
    args = parser.parse_args()
    print(market.NOTICE)
    with registry.one_thread():
        result, rows = evaluate()
    if args.action == "score":
        args.out.mkdir(parents=True, exist_ok=False)
        trial.save(args.out/"summary.json", result)
        trial.write(args.out/"decisions.csv", rows)
    same(trial.read(args.out/"summary.json"), result, "Summary differs")
    need((args.out/"decisions.csv").read_bytes().replace(b"\r\n", b"\n") == rows, "CSV differs")
    for name, values in result["groups"].items():
        print(name, values["revised"], [(k, v["net"]["mean"], v["new_bad"])
                                       for k, v in values["methods"].items()])


if __name__ == "__main__":
    main()
