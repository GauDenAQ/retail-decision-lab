"""Phân tích thăm dò riêng khi người có hẹn chưa chắc đã sẵn sàng tại phút 125."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from quality.shift_review.ledger import Shift
from research.appointment_trial import registry
from research.shift_assignment import market
from research.shift_assignment.plan import Board
from . import grade, policy, trial


class BeforeWaiting(policy.Prefix):
    """Chỉ xếp lại đoạn chắc chắn không phát sinh chờ khách hoặc bỏ việc."""

    def __init__(self, b, j, row, booked, lead):
        earliest = min(b.start_mass[j])
        n = 0
        for i in row[:policy._prefix_size(b, j, row)]:
            if i in booked and booked[i] - lead > earliest:
                break
            n += 1
            earliest += b.period[i] - 5
        super().__init__(b, j, row[:n], booked)
        self.lead = lead

    def _allows(self, mask, k, variant):
        i = self.row[k]
        return (self.booked.get(i, 0) - self.lead <= self.first + self.minimum[mask]
                and super()._allows(mask, k, variant))


class Punctual(policy.Prefix):
    """Không tăng cả số phút trễ dương, kể cả khi vẫn trễ dưới 30 phút."""

    def _allows(self, mask, k, variant):
        if not super()._allows(mask, k, variant):
            return False
        old = (1 << k) - 1
        i = self.row[k]
        behind = self.maximum[mask & ~old] - self.minimum[old & ~mask]
        return behind <= 0 or i not in self.booked or self.last + self.maximum[mask] <= self.booked[i]


def punctual(board, anchor):
    board.check(anchor)
    booked = policy._openings(board)
    rows = [Punctual(board, j, row, booked).solve("aligned") for j, row in enumerate(anchor)]
    board.check(rows)
    return rows


def _later(seed, before, after, stats, trace):
    for a, b in zip(before["items"], after["items"], strict=True):
        if a["start"] is None or b["start"] is None or b["start"] <= a["start"]:
            continue
        appt = a["appointment"]
        registry.need(appt is not None and a["start"] < appt, "Khách đã trễ còn phải chờ")
        delay = b["start"] - appt
        stats["moved_later"] += 1
        stats["still_early"] += delay < 0
        stats["at_appointment"] += delay == 0
        stats["now_late"] += delay > 0
        stats["now_over_30"] += delay > 30
        stats["added_late_minutes"] += max(0, delay)
        stats["added_minutes"] += b["start"] - a["start"]
        if delay > stats["worst_late"]:
            stats["worst_late"] = delay
            trace.update(seed=seed, job=a["id"], appointment=appt, before=a["start"], after=b["start"])


def repair(board, anchor, lead):
    """Lead là số phút đến sớm tối thiểu giả định, chỉ nhận giờ hẹn quan sát."""
    registry.need(type(lead) is int and 0 <= lead <= board.p["horizon"], "Giờ đến")
    board.check(anchor)
    booked = policy._openings(board)
    revised = []
    for j, row in enumerate(anchor):
        prefix = BeforeWaiting(board, j, row, booked, lead)
        revised.append(prefix.solve("aligned") + row[prefix.n:])
    board.check(revised)
    return revised


def settle(book, routes, durations, lead):
    """Chờ người đến theo thứ tự đã xếp, bỏ qua nếu biết trước không kịp ca."""
    book.valid(routes)
    ready = [book.p["cut"]] * len(book.staff)
    for i, (j, start, end) in book.frozen.items():
        if end is None:
            ready[j] = start + durations[i]
    actual = {}
    for j, row in enumerate(routes):
        for i in row:
            appointment = book.original[i][1] if i in book.original else 0
            start = max(ready[j], appointment - (lead[i] if isinstance(lead, tuple) else lead))
            if start + book.minutes[i] + 5 <= book.p["horizon"]:
                ready[j] = start + durations[i]
                actual[i] = j, start, ready[j]
    items = []
    for i in book.pending:
        worker, start, end = actual.get(i, (None, None, None))
        appointment = book.original[i][1] if i in book.original else None
        items.append(dict(id=i, worker=worker, start=start, appointment=appointment,
                          phase="pending", net=book.net(i, worker, end)))
    return dict(items=items, score=sum(x["net"] for x in items),
                cancelled=sum(x["start"] is None and x["appointment"] is not None for x in items))


def run(out):
    rows, examples = {}, {}
    later = {k: Counter() for k in ("aligned", "bounded", "punctual")}
    worst = {k: {} for k in later}
    strict = []
    for record in trial.opened(out):
        if record["group"] != "main":
            continue
        seed = record["seed"]
        p, durations = market.prepare(seed, record["scene"], "small")
        registry.same(market.digest(p), record["input_sha256"], "Đề thay đổi")
        board, book = Board(p), Shift(p)
        try:
            anchor = record["options"][record["selected"]]
            old = settle(book, anchor, durations, p["horizon"])
            for k in later:
                routes = punctual(board, anchor) if k == "punctual" else record["variants"][k]
                new = settle(book, routes, durations, p["horizon"])
                _later(seed, old, new, later[k], worst[k])
                if k == "punctual":
                    delta, _ = grade.compare(old, new)
                    grade.safeguards("aligned", delta)
                    strict.append(delta)
            for lead in (0, 15, 30, 60):
                guarded = repair(board, anchor, lead)
                reference = settle(book, anchor, durations, lead)
                for name, routes in (("aligned", record["variants"]["aligned"]), ("repair", guarded)):
                    scores = settle(book, routes, durations, lead)
                    delta, witnesses = grade.compare(reference, scores)
                    if name == "repair":
                        grade.safeguards("aligned", delta)
                    rows.setdefault(str(lead), {}).setdefault(name, []).append(delta)
                    if "new_bad" in witnesses and str(lead) not in examples:
                        examples[str(lead)] = dict(seed=seed, lead=lead, **witnesses["new_bad"],
                                                   shift_net_delta=delta["net_delta"])
        finally:
            board.prefix.cache_clear()
    registry.need(later["punctual"]["now_late"] == 0, "Tăng trễ dương")
    return dict(notice=market.NOTICE, status="exploratory", unit=market.UNIT,
                available_at_cut=dict(later=later, worst=worst, punctual=grade._summarize(strict)),
                seal_sha256=registry.digest(trial.read(out / "seal.json")),
                relative_to="R30_with_same_arrivals", count=len(rows["0"]["aligned"]),
                first_new_bad=examples, groups={lead: {k: grade._summarize(v) for k, v in methods.items()}
                                                 for lead, methods in rows.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("score", "verify"))
    parser.add_argument("out", nargs="?", type=Path, default=trial.PACK)
    args = parser.parse_args()
    target = args.out / "arrivals.json"
    with registry.one_thread():
        result = run(args.out)
    if args.action == "score":
        trial.save(target, result)
    registry.same(trial.read(target), result, "Kết quả giờ đến khác")
    print(market.NOTICE)
    for lead, methods in result["groups"].items():
        print(lead, [(name, row["net"]["mean"], row["new_bad"]) for name, row in methods.items()])


if __name__ == "__main__":
    main()
