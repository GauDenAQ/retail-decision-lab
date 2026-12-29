"""Chấm ca với giờ đến đã công bố và các đường đến sai lệch."""

from __future__ import annotations

import argparse
import csv
from io import StringIO
from pathlib import Path
from random import Random

from quality.shift_review.ledger import Shift
from research.appointment_trial import registry
from research.appointment_trial.registry import digest, need, same
from research.shift_assignment import market
from research.shift_assignment.plan import Board
from . import arrival_trial, arrivals, grade, idle, policy, trial


def independent(b, routes, durations, leads):
    """Sổ kiểm từ chi phí để mọi việc chưa làm trong hàng đợi."""
    b.check(routes)
    booked = {}
    for route in b.p["prior"]:
        time = 0
        for i in route:
            booked[i] = time
            time += b.jobs[i]["minutes"]
    initial = [b.p["cut"]] * b.m
    for i, j, start, done in b.p["locked"]:
        if done is None:
            initial[j] = start + durations[i]
    items = {}
    for i in b.ids:
        items[i] = dict(id=i, worker=None, start=None, phase="pending", appointment=booked.get(i),
                        net=-b.p["queue_fee"] - b.p["change_fee"] * (i in b.old))
    for j, row in enumerate(routes):
        clock = initial[j]
        for i in row:
            release = booked[i] - leads[i] if i in booked else 0
            last = b.p["horizon"] - (b.period[i] + 5)
            if clock > last or release > last:
                continue
            opened = max(clock, release)
            clock = opened + durations[i]
            need(clock <= b.p["horizon"], "Vượt thời gian ca")
            penalty = b.loss[i] if clock > b.jobs[i]["due"] else 0
            items[i].update(worker=j, start=opened, net=items[i]["net"] + b.gain[i, j] - penalty)
    return dict(items=list(items.values()), cancelled=sum(items[i]["worker"] is None
                for i in items if i in booked), score=sum(q["net"] for q in items.values()))


def checked(b, ledger, routes, durations, leads):
    result = arrivals.settle(ledger, routes, durations, leads)
    need(result == independent(b, routes, durations, leads), "Hai cách tính sổ khác nhau")
    return result


def scenarios(seed, n):
    rng = Random(seed + 285)
    methods = ("idle", "robust", "aligned", "by_arrival")
    yield "exact", (0,) * n, methods
    yield "early15", (15,) * n, methods
    yield "late15", (-15,) * n, methods
    yield "mixed", tuple(rng.randrange(-15, 16, 5) for _ in range(n)), methods
    yield "available", (360,) * n, ("aligned", "punctual")


def check_selection(p, b, record, replay):
    anchor = record["options"][record["selected"]]
    same(record["selected"], grade._anchor(p, record["options"]), "Khác R30")
    if replay:
        booked = policy._openings(b)
        same(record["variants"], dict(
            aligned=policy.decide(p, record["options"]), punctual=arrivals.punctual(b, anchor),
            by_arrival=[sorted(row, key=lambda i: max(p["cut"], booked.get(i, 0))) for row in anchor],
            idle=idle.decide(p, anchor), robust=idle.decide(p, anchor, radius=15)), "Khác quyết định")
    return anchor


def outcomes(before, after, scene, method):
    values, examples = grade.compare(before, after)
    for a, b in zip(before["items"], after["items"], strict=True):
        if a["start"] is not None and b["start"] is None:
            values["lost"] += 1
        if a["start"] is None and b["start"] is not None:
            values["added"] += 1
        t = a["appointment"]
        if t is not None and a["start"] is not None and b["start"] is not None:
            values["more_late_minutes"] += b["start"] > max(a["start"], t)
            values["crossed"] += a["start"] <= t < b["start"]
    if method == "robust" or (method == "idle" and scene == "exact"):
        need(all(values[k] == 0 for k in ("new_bad", "wait_longer", "lost", "raw_down", "new_early")),
             "Không bảo toàn kết quả khi đưa việc vào khoảng trống")
    if scene == "available":
        grade.safeguards("aligned", values)
        if method == "punctual":
            need(values["more_late_minutes"] == 0, "Thêm phút trễ dương")
    return values, examples


def case(record, replay):
    seed = record["seed"]
    p, d = market.prepare(seed, "absence", "small")
    same(digest(p), record["input_sha256"], "Khác đầu vào")
    b, ledger = Board(p), Shift(p)
    try:
        anchor = check_selection(p, b, record, replay)
        for scene, leads, methods in scenarios(seed, b.n):
            baseline = checked(b, ledger, anchor, d, leads)
            for method in methods:
                routes = record["variants"][method]
                after = checked(b, ledger, routes, d, leads)
                values, examples = outcomes(baseline, after, scene, method)
                yield scene, method, values, examples
    finally:
        b.prefix.cache_clear()


def evaluate(out, replay):
    dataset = arrival_trial.opened(out)
    groups, witnesses = {}, {}
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    fields = ("booked", "bad_R30", "cancel_R30", "score_delta", "bad_delta", "net_delta",
              "rescued", "new_bad", "cancel_delta", "lost", "added", "wait_longer", "wait_shorter")
    writer.writerow(["seed", *fields])
    for record in dataset:
        for scene, method, values, examples in case(record, replay):
            groups.setdefault(scene, {}).setdefault(method, []).append(values)
            if "new_bad" in examples:
                witnesses.setdefault(scene, {}).setdefault(method,
                    dict(seed=record["seed"], **examples["new_bad"], shift_net_delta=values["net_delta"]))
            if scene == "exact" and method == "idle":
                writer.writerow([record["seed"], *(values[k] for k in fields)])
    result = dict(notice=market.NOTICE, unit=market.UNIT, relative_to="R30_with_same_arrivals",
                  seal_sha256=digest(trial.read(out / "seal.json")), count=len(dataset),
                  first_new_bad=witnesses, groups={})
    for scene, methods in groups.items():
        base = methods["aligned"]
        part = dict(booked=sum(r["booked"] for r in base), bad_R30=sum(r["bad_R30"] for r in base),
                    cancelled_R30=sum(r["cancel_R30"] for r in base), methods={})
        for name, rows in methods.items():
            summary = grade._summarize(rows)
            for key in ("lost", "added", "more_late_minutes", "crossed"):
                summary[key] = sum(r[key] for r in rows)
            part["methods"][name] = summary
        result["groups"][scene] = part
    return result, buffer.getvalue().encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("score", "verify"))
    parser.add_argument("out", nargs="?", type=Path, default=arrival_trial.PACK)
    args = parser.parse_args()
    replay = args.action == "verify"
    with registry.one_thread():
        result, rows = evaluate(args.out, replay)
    summary, audit = args.out / "summary.json", args.out / "idle.csv"
    if replay:
        same(trial.read(summary), result, "Tổng hợp khác khi phát lại")
        need(audit.read_bytes().replace(b"\r\n", b"\n") == rows, "Bảng ca khác khi phát lại")
    else:
        trial.save(summary, result)
        trial.write(audit, rows)
    print(market.NOTICE)
    print(args.action, digest(result), result["groups"]["exact"]["methods"]["idle"]["net"])


if __name__ == "__main__":
    main()
