"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Paired terminal-clock and uninterrupted-access reads. No changes to the locked engine.
"""

import argparse
from bisect import bisect_right
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from heapq import heappop, heappush
from pathlib import Path

import orjson

from . import MODES, NOTICE
from .audit import check_roster, make_checker, paid_through, require, score
from .inspection import make_inspector
from .schedule import dispatch, finish, simulate
from .search import pick, prepare, show
from .stats import p95
from .study import HERE, digest, load_blocks, read_lock, save, save_blocks
from .world import VOCAB, generate

START, COUNT = 310000, 240
ARM = ("manual3", "rerank")
DURATION = {"lookup": 1, "review": 4, "deep": 8}
OUT = HERE / "window"


def visible(shift, i, now, replied):
    query = shift.tickets[i].question
    if replied:
        query = replace(query, channel=shift.hidden[i].channel, event=shift.hidden[i].event)
    if now >= 210:
        query = replace(query, group=shift.hidden[i].after)
    return query


def reader(shift, method):
    """Read metadata only until the source and titles have survived the entire job."""
    changes = sorted({210, *(d.publish for d in shift.docs)})
    by_code = {d.code: d for d in shift.docs}

    @lru_cache(None)
    def view(i, job, replied, now):
        q = visible(shift, i, now, replied)
        if job == "lookup" and method == "manual3":
            op = "ask" if None in (q.channel, q.event, q.weekend) else "review"
            return op, None, (), frozenset()
        data = prepare(shift.docs, q, now)
        which = {"lookup": method, "review": "review", "deep": "catalog"}[job]
        action, doc, _, seen = pick(data, q, which, 80)
        pool = frozenset(d.code for d in data[0]) if job == "deep" else frozenset()
        return action, doc.code if doc else None, seen, pool

    def complete(i, job, replied, start, end):
        # At completion, replay only changes already observable by this time.
        a, ref, titles, scanned = view(i, job, replied, start)
        for at in changes[bisect_right(changes, start):bisect_right(changes, end)]:
            b, after, current, allowed = view(i, job, replied, at)
            removed = bool(scanned - allowed)
            if (a, ref, titles) != (b, after, current) or removed:
                return "retry", None, None, titles, at, ref, after
        q = visible(shift, i, end, replied)
        answer = show(a, by_code.get(ref), q)
        return *answer, titles, None, ref, ref

    return complete


def strict_trace(shift, method):
    require(method in ARM and all(t.question.weekend is not None for t in shift.tickets),
            "Cần loại ngày và cách tra thuộc phạm vi mô phỏng")
    read = reader(shift, method)
    pending = [[] for _ in range(4)]
    staff = [{0, 1}, {2, 3}, {4, 5}, {6}]
    events, rows = [], []
    for i, ticket in enumerate(shift.tickets):
        heappush(events, (ticket.arrival, i, "lookup", False, -1, -1, -1))
    while events:
        now = events[0][0]
        while events and events[0][0] == now:
            _, i, job, replied, release, worker, start = heappop(events)
            if i < 0:
                continue
            ticket = shift.tickets[i]
            pool = 3 if job == "review" else ticket.skill
            if worker < 0:
                heappush(pending[pool], (ticket.due, now, i, job, replied))
                continue
            staff[pool].add(worker)
            result = read(i, job, replied, start, now)
            rows.append((i, job, release, worker, start, now, *result))
            action = result[0]
            if action == "ask":
                require(not replied, "Thiếu dữ kiện sau bổ sung")
                heappush(events, (now+20, i, "lookup", True, -1, -1, -1))
            elif action in ("review", "deep", "retry"):
                again = job if action == "retry" else action
                heappush(events, (now, i, again, replied, -1, -1, -1))
        if 165 <= now % 360 < 180 and any(pending):
            resume = now + 180 - now % 360
            if not events or events[0][0] > resume:
                heappush(events, (resume, -1, "", False, -1, -1, -1))
        for i, job, replied, release, worker in dispatch(pending, staff, now):
            end = finish(now, DURATION[job] * shift.hidden[i].cost)
            heappush(events, (end, i, job, replied, release, worker, now))
    require(not any(pending), "Chưa xử lý hết hàng đợi")
    return rows


def audit_window(shift, method, rows):
    """Reconstruct each decision independently from the answer book and reviewer postings."""
    top = make_inspector(shift)
    valid = make_checker(shift)
    people = [[] for _ in range(4)]
    tickets = [[] for _ in shift.tickets]
    for row in rows:
        require(len(row) == 13 and 0 <= row[0] < len(tickets), "Sai dòng")
        tickets[row[0]].append(row)
    flags = Counter(dict.fromkeys(("retry", "retry_minutes", "new_target", "lost_target",
                                   "withdrawn", "grant", "published", "access_revoked"), 0))
    examples = {}
    cuts = sorted({210, *(r[3] for r in shift.book)})
    for i, account in enumerate(tickets):
        ticket, truth = shift.tickets[i], shift.hidden[i]
        q = ticket.question
        need = q.channel is None or q.event is None
        expected, ready, replied = "lookup", ticket.arrival, False

        def state(s):
            if need and not replied:
                return "ask", None, (), set()
            role = truth.after if s >= 210 else q.group
            valid_docs = {ref: title for title, lo, hi, pub, chan, group, ref, _ in shift.book
                          if pub <= s and lo <= truth.event < hi and truth.channel in chan
                          and group in ("*", role)}
            matched = {code for code, title in valid_docs.items() if title == truth.title}
            ref = next(iter(matched)) if len(matched) == 1 else None
            if job == "lookup":
                # The corpus always appends two name tokens, so exact titles have a BM25 hit.
                known = any(q.text == term+" "+" ".join(truth.title.split()[-2:])
                            for terms in VOCAB for term in terms[:3])
                if not (method == "rerank" and known and ref):
                    return "review", None, (), set()
                return "cite", ref, (), {ref}
            if job == "review":
                seen = top(i, s)
                if matched.isdisjoint(seen):
                    return "deep", None, seen, set(seen)
                return "cite" if ref else "hold", ref, seen, set(seen)
            return "cite" if ref else "hold", ref, (), set(valid_docs)

        for _, job, release, worker, start, end, act, ref, quote, seen, stop, pre, post in account:
            require(job == expected and release == ready and ready <= start < end,
                    "Sai bước hoặc thời điểm xếp hàng")
            pool = 3 if job == "review" else ticket.skill
            people[pool].append((start, worker, end, release, ticket.due, i))
            minutes = paid_through(end)-paid_through(start)
            require(minutes == truth.cost*{"lookup": 1, "review": 4, "deep": 8}[job]
                    and not 165 < end % 360 <= 180, "Sai công đọc")
            a, initial, titles, exposed = state(start)
            require(initial == pre and tuple(seen) == titles, "Sai nguồn hoặc tiêu đề đầu lượt")
            first_change, current = None, initial
            for at in cuts:
                if start < at <= end:
                    b, current, other, readable = state(at)
                    if (a, initial, titles) != (b, current, other) or (
                            job == "deep" and not exposed.issubset(readable)):
                        first_change = at
                        break
            require((first_change, current) == (stop, post), "Sai mốc đổi nguồn")
            ready = end
            if first_change is not None:
                require((act, ref, quote) == ("retry", None, None), "Phải chặn và đọc lại")
                flags["retry"] += 1
                flags["retry_minutes"] += minutes
                flags["new_target"] += current is not None and current != initial
                flags["lost_target"] += initial is not None and initial != current
                stamp = [i, job, start, stop, end, initial, current]
                if stop == 210 and q.group != truth.after:
                    revoked = {r[6] for r in shift.book if r[5] == q.group}
                    flags["withdrawn"] += bool(exposed & revoked)
                    flags["access_revoked"] += initial in revoked
                    flags["grant"] += current is not None and current != initial
                    if initial in revoked:
                        examples.setdefault("access_revoked", stamp)
                    if current is not None and current != initial:
                        examples.setdefault("grant", stamp)
                elif current is not None and current != initial:
                    flags["published"] += 1
                    examples.setdefault("published", stamp)
                continue
            require((act, ref) == (a, initial), "Quyết định không đúng lúc đọc")
            if act in ("deep", "review"):
                require(quote is None, "Hiện trích đoạn quá sớm")
                expected = act
                continue
            require((act, ref, quote) in valid(i, end, replied), "Sai kết quả khi trả")
            if act == "ask":
                require(not replied, "Hỏi lặp lại")
                ready, replied = end + 20, True
            else:
                expected = None
        require(expected is None, "Thiếu kết quả")
    for tasks, staff in zip(people, ((0, 1), (2, 3), (4, 5), (6,)), strict=True):
        check_roster(tasks, staff)
    return dict(flags), examples


def metrics(shift, rows):
    docs = {r[6]: r for r in shift.book}
    values = Counter(dict.fromkeys(("labor", "carry_min", "late", "carry", "timely", "cite",
                                    "auto", "hold", "new_during", "new_at_end"), 0))
    closed, cited, timely = {}, set(), set()
    for row in rows:
        i, job, _, _, start, end, action, ref = row[:8]
        values["labor"] += paid_through(end) - paid_through(start)
        values["carry_min"] += max(0, paid_through(end)-paid_through(max(360, start)))
        if action not in ("cite", "hold"):
            continue
        ticket = shift.tickets[i]
        require(i not in closed, "Trùng kết quả cuối")
        closed[i] = end-ticket.arrival
        values["late"] += end > ticket.due
        values["carry"] += end > 360
        values[action] += 1
        if action == "cite":
            cited.add(i)
            if end <= ticket.due:
                timely.add(i)
            values["auto"] += job == "lookup"
            publish, scope = docs[ref][3], docs[ref][5]
            gained = start < 210 <= end and scope not in ("*", ticket.question.group)
            values["new_during"] += gained or start < publish <= end
            values["new_at_end"] += (gained and end == 210) or publish == end
    require(len(closed) == len(shift.tickets), "Thiếu yêu cầu")
    values["timely"] = len(timely)
    return dict(counts=dict(values), waits=[closed[j] for j in range(len(closed))],
                trace_sha256=digest(rows)), cited, timely


def paired(seed, mode):
    shift = generate(seed, mode)
    allowed = make_checker(shift)
    result = dict(notice=NOTICE, seed=seed, mode=mode, data_sha256=digest(shift), methods={})
    for method in ARM:
        old = orjson.loads(orjson.dumps(simulate(shift, method, 80, "base", allowed)))
        checked = score(shift, old, "base", allowed)["totals"]
        base, before, timely_before = metrics(shift, old)
        require(not checked["incidents"] and all(checked[k] == base["counts"][k]
                for k in ("labor", "late", "carry", "carry_min", "auto")), "Sai phép đối chiếu")
        rows = orjson.loads(orjson.dumps(strict_trace(shift, method)))
        flags, examples = audit_window(shift, method, rows)
        window, after, timely_after = metrics(shift, rows)
        require(not window["counts"]["new_during"], "Chưa đọc đủ thời gian")
        window["counts"].update(flags)
        result["methods"][method] = dict(
            base=base, window=window, examples=examples, lost=sorted(before-after),
            gained=sorted(after-before), lost_timely=sorted(timely_before-timely_after),
            gained_timely=sorted(timely_after-timely_before))
    return result


def summarize(rows, mode):
    lo = START + MODES.index(mode)*COUNT
    require([r["seed"] for r in rows] == list(range(lo, lo+COUNT))
            and len({r["data_sha256"] for r in rows}) == COUNT
            and all(r["mode"] == mode for r in rows), "Thiếu hoặc trùng ca")
    result = dict(shifts=COUNT, first=lo, last=lo+COUNT-1, rows_sha256=digest(rows), methods={})
    for method in ARM:
        group = [r["methods"][method] for r in rows]
        out = result["methods"][method] = {}
        for key in ("base", "window"):
            totals = Counter()
            waits = []
            for trial in group:
                totals.update(trial[key]["counts"])
                waits.extend(trial[key]["waits"])
            require(len(waits) == totals["hold"]+totals["cite"] == 120*COUNT, "Thiếu lượt")
            out[key] = dict(totals, p95=p95(waits), longest=max(waits))
        for part in ("lost", "gained", "lost_timely", "gained_timely"):
            out[part] = sum(len(trial[part]) for trial in group)
        out["examples"] = {}
        for idx, trial in enumerate(group):
            for label, value in trial["examples"].items():
                out["examples"].setdefault(label, [lo+idx, *value])
    for key in ("base", "window"):
        m = result["methods"]
        result[key+"_saving"] = 1-m["rerank"][key]["labor"]/m["manual3"][key]["labor"]
    return result


def run(out, verify=False, full=False):
    require(read_lock()["threshold"] == 80, "Sai ngưỡng đã khóa")
    if not verify:
        out.mkdir(parents=True, exist_ok=False)
    report = dict(notice=NOTICE, modes={})
    for idx, mode in enumerate(MODES):
        lo = START+idx*COUNT
        path = out/(mode+".jsonl.gz")
        if not verify:
            save_blocks(path, (paired(s, mode) for s in range(lo, lo+COUNT)))
        rows = load_blocks(path)
        report["modes"][mode] = summarize(rows, mode)
        if full:
            for row in rows:
                require(row == paired(row["seed"], mode), "Khác bản phát lại")
        print(mode, len(rows), report["modes"][mode]["window_saving"], flush=True)
    if verify:
        require(report == orjson.loads((out/"summary.json").read_bytes()), "Khác báo cáo")
    else:
        save(out/"summary.json", report)
    return report


def main():
    print(NOTICE, flush=True)
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("command", choices=("trace", "run", "verify"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--seed", type=int, default=291001)
    parser.add_argument("--mode", choices=MODES, default="steady")
    parser.add_argument("--method", choices=ARM, default="rerank")
    parser.add_argument("--ticket", type=int, choices=range(120), default=35)
    args = parser.parse_args()
    if args.command == "trace":
        shift = generate(args.seed, args.mode)
        rows = strict_trace(shift, args.method)
        audit_window(shift, args.method, rows)
        for row in rows:
            if row[0] == args.ticket:
                print(row)
    elif args.command == "run" and not args.out:
        parser.error("Chọn thư mục mới bằng --out")
    else:
        run(args.out or OUT, args.command == "verify", args.full)


if __name__ == "__main__":
    main()
