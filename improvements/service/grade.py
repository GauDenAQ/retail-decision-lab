"""Chấm sổ niêm phong và phát lại bằng hai cách tính độc lập."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import argparse
import csv
from io import StringIO
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t as student

from quality.appointment_cost import ORDER, choice
from quality.shift_review.ledger import Shift
from research.appointment_trial import registry
from research.appointment_trial.registry import digest, need, same
from research.shift_assignment import market
from research.shift_assignment.plan import Board
from research.shift_assignment.scoring import simulate
from . import policy, trial

TOTALS = ("new_bad", "rescued", "new_early", "distance_up", "excess_up", "walkin_later",
          "wait_longer", "wait_shorter", "later_minutes", "earlier_minutes", "absolute_delta",
          "changed_service", "raw_down", "cancel_delta")
FIELDS = ("seed", "group", "R30_source", "booked", "score_R30", "bad_R30", "cancel_R30",
          "net_R30", "score_delta", "bad_delta", "net_delta", *TOTALS, "max_later", "max_earlier")


def _booked(item):
    return item["phase"] == "pending" and item["appointment"] is not None


def _bad(item):
    return _booked(item) and (item["start"] is None or item["start"] > item["appointment"] + 30)


def _early(item):
    return _booked(item) and item["start"] is not None and item["start"] < item["appointment"] - 30


def checked(book, b, durations, routes):
    b.check(routes)
    actual = simulate(b, {"routes": routes}, durations)
    independent = book.settle(routes, durations)
    need(actual["score"] == independent["score"] and actual["items"] == independent["items"],
         "Hai cách tính sổ khác nhau")
    need(actual["violations"] == actual["overtime"] == 0, "Lịch không hợp lệ")
    return actual


def compare(before, after):
    totals = Counter()
    totals["score_delta"] = after["score"] - before["score"]
    totals["cancel_delta"] = after["cancelled"] - before["cancelled"]
    witnesses = {}
    for a, b in zip(before["items"], after["items"], strict=True):
        need(a["id"] == b["id"] and a["appointment"] == b["appointment"], "Khác đối tượng")
        witness = dict(job=a["id"], appointment=a["appointment"], before=a["start"], after=b["start"])
        totals["booked"] += _booked(a)
        totals["bad_R30"] += _bad(a)
        totals["rescued"] += _bad(a) and not _bad(b)
        if _bad(b) and not _bad(a):
            totals["new_bad"] += 1
            witnesses.setdefault("new_bad", witness)
        if _early(b) and not _early(a):
            totals["new_early"] += 1
            witnesses.setdefault("new_early", witness)
        totals["changed_service"] += a["worker"] != b["worker"]
        totals["raw_down"] += a["net"] > b["net"]
        if a["start"] is None or b["start"] is None:
            continue
        shift = b["start"] - a["start"]
        totals["wait_longer"] += shift > 0
        totals["wait_shorter"] += shift < 0
        totals["later_minutes"] += max(0, shift)
        totals["earlier_minutes"] += max(0, -shift)
        if shift > totals["max_later"]:
            totals["max_later"] = shift
            witnesses["max_later"] = witness
        if -shift > totals["max_earlier"]:
            totals["max_earlier"] = -shift
            witnesses["max_earlier"] = witness
        if _booked(a):
            old, new = (q["start"] - q["appointment"] for q in (a, b))
            totals["absolute_delta"] += abs(new) - abs(old)
            if abs(new) > abs(old):
                totals["distance_up"] += 1
                witnesses.setdefault("distance_up", witness)
            totals["excess_up"] += new > max(old, 30) or new < min(old, -30)
        else:
            totals["walkin_later"] += shift > 0
    totals["bad_delta"] = totals["new_bad"] - totals["rescued"]
    totals["net_delta"] = totals["score_delta"] - 14_000 * totals["bad_delta"]
    totals["score_R30"] = before["score"]
    totals["cancel_R30"] = before["cancelled"]
    totals["net_R30"] = totals["score_R30"] - 14_000 * totals["bad_R30"]
    return totals, witnesses


def safeguards(method, values):
    if method not in policy.VARIANTS:
        return
    keys = ["changed_service", "cancel_delta"]
    if method != "free":
        keys += ["raw_down", "new_bad"]
    if method in ("window", "aligned", "bounded"):
        keys += ["new_early", "excess_up", "walkin_later"]
    if method in ("aligned", "bounded"):
        keys.append("distance_up")
    if method == "bounded":
        need(max(values["max_earlier"], values["max_later"]) <= 60, "Đổi giờ quá 60 phút")
    need(all(values[key] == 0 for key in keys), f"Vi phạm bảo vệ ở {method}")


def _anchor(problem, options):
    _, _, estimates = choice.forecast(problem, options)
    robust = {}
    for name in ORDER:
        contrasts = []
        for law in ("I", "C"):
            a, b = estimates[name][law], estimates["reference"][law]
            contrasts.append(a.score - b.score - 14_000 * (a.bad(30) - b.bad(30)))
        robust[name] = min(contrasts)
    return max(ORDER, key=robust.get)


def _stress(board, times, x):
    new = list(times)
    for i in board.ids:
        new[i] = board.period[i] + x
    return new


def case(record, replay=False):
    p, durations = market.prepare(record["seed"], record["scene"], "small")
    same(digest(p), record["input_sha256"], "Đầu vào thay đổi")
    options, selected, variants = (record[k] for k in ("options", "selected", "variants"))
    need(selected == _anchor(p, options) and set(variants) == set(policy.VARIANTS), "Khác R30 hoặc biến thể")
    if replay:
        same(policy.comparison(p, options), [selected, variants], "Khác lịch khi phát lại")
    b, book = Board(p), Shift(p)
    try:
        group = record["group"]
        scenarios = [(group, durations, {**options, **variants})]
        if group == "main":
            for x in (-5, 5):
                scenarios.append((f"offset{x:+}", _stress(b, durations, x), {"aligned": variants["aligned"]}))
        for scene, times, methods in scenarios:
            before = checked(book, b, times, options[selected])
            for name, routes in methods.items():
                after = checked(book, b, times, routes)
                values, witnesses = compare(before, after)
                safeguards(name, values)
                yield scene, name, values, witnesses
    finally:
        b.prefix.cache_clear()


@lru_cache(maxsize=8)
def _t(n):
    return float(student.ppf(0.975, n - 1)) / sqrt(n)


def distribution(values):
    x = mean(values)
    radius = stdev(values) * _t(len(values))
    return dict(mean=round(x, 6), t95=[round(x - radius, 6), round(x + radius, 6)],
                min=min(values), max=max(values), positive=sum(v > 0 for v in values),
                zero=values.count(0), negative=sum(v < 0 for v in values))


def _summarize(rows):
    return dict(score=distribution([r["score_delta"] for r in rows]),
                net=distribution([r["net_delta"] for r in rows]),
                bad=distribution([r["bad_delta"] for r in rows]),
                max_later=max(r["max_later"] for r in rows),
                max_earlier=max(r["max_earlier"] for r in rows),
                **{key: sum(r[key] for r in rows) for key in TOTALS})


def evaluate(out, replay):
    records = trial.opened(out)
    groups, examples = {}, {}
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(FIELDS)
    for index, record in enumerate(records):
        for group, name, row, witnesses in case(record, replay):
            groups.setdefault(group, {}).setdefault(name, []).append(row)
            if group == "main":
                for key, witness in witnesses.items():
                    by_method = examples.setdefault(name, {})
                    if key not in by_method or row[key] > by_method[key]["value"]:
                        by_method[key] = dict(value=row[key], seed=record["seed"], **witness,
                                              shift_bad_delta=row["bad_delta"],
                                              shift_net_delta=row["net_delta"])
            if name == "aligned" and group == record["group"]:
                writer.writerow([record["seed"], group, record["selected"],
                                 *(row[key] for key in FIELDS[3:])])
        if (index + 1) % 128 == 0:
            print("checked", index + 1, flush=True)
    result = dict(notice=market.NOTICE, seal_sha256=digest(trial.read(out / "seal.json")),
                  unit=market.UNIT, relative_to="R30", groups={}, main_examples=examples)
    for group, methods in groups.items():
        base = methods["aligned"]
        result["groups"][group] = dict(
            count=len(base), booked=sum(r["booked"] for r in base),
            bad_R30=sum(r["bad_R30"] for r in base), cancelled_R30=sum(r["cancel_R30"] for r in base),
            score_R30=sum(r["score_R30"] for r in base), net_R30=sum(r["net_R30"] for r in base),
            methods={name: _summarize(rows) for name, rows in methods.items()})
    return result, buffer.getvalue().encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("score", "verify"))
    parser.add_argument("out", nargs="?", type=Path, default=trial.PACK)
    args = parser.parse_args()
    replay = args.action == "verify"
    print(market.NOTICE)
    with registry.one_thread():
        result, rows = evaluate(args.out, replay)
    summary, audit = args.out / "summary.json", args.out / "aligned.csv"
    if replay:
        same(trial.read(summary), result, "Tổng hợp khác khi phát lại")
        need(audit.read_bytes().replace(b"\r\n", b"\n") == rows, "Bảng ca khác khi phát lại")
    else:
        trial.save(summary, result)
        trial.write(audit, rows)
    primary = result["groups"]["main"]["methods"]["aligned"]
    print(args.action, digest(result), primary["net"])


if __name__ == "__main__":
    main()
