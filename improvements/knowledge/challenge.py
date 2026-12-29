"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

import orjson

from . import MODES, NOTICE
from .__main__ import print_ticket
from .audit import make_checker, require, score
from .direct import DIRECT, observe, read, simulate_direct
from .schedule import simulate
from .search import show
from .stats import bootstrap, compare, summarize
from .study import HERE, digest, load_blocks, read_lock, save, save_blocks
from .world import generate

START = 295000
ARMS = ("rerank", *DIRECT)


def opportunities(shift, trace, allowed, check_direct=False):
    """Use both ends of each task to bound an optimistic instantaneous read."""
    asked, closed, changed, stale, new = {}, {}, [], [], []
    for i, job, _, _, start, end, act, ref, part, _, _ in trace:
        replied = i in asked
        before = allowed(i, start, replied)
        after = allowed(i, end, replied)
        if before != after:
            changed.append([i, start, end])
        if act == "cite" and (act, ref, part) in after and (act, ref, part) not in before:
            new.append([i, start, end])
        if any(a[0] == "cite" for a in before) and before != after:
            stale.append([i, start, end])
        if check_direct and job == "lookup":
            query = observe(shift, i, end, replied)
            op, doc, _, _ = read(shift.docs, query, end, "dict3", job)
            require(show(op, doc, query) == (act, ref, part), "Lệch khớp trực tiếp ở lượt tra")
        if act == "ask":
            asked[i] = end + 20
        if act in ("cite", "hold") and (act, ref, part) in after:
            closed[i] = (end, act, ref, part)
    require(len(closed) == len(shift.tickets), "Thiếu kết quả cuối")
    return {"asked": asked, "closed": closed, "changes": changed,
            "stale": stale, "need_reread": new}


def compare_tickets(shift, trace_set, allowed):
    # The common information at the deadline includes a clarification only
    # when the reply was already available under *all* compared policies.
    due_set, delayed = {}, []
    for i, ticket in enumerate(shift.tickets):
        replies = [arm["asked"].get(i, -1) for arm in trace_set.values()]
        if max(replies) > ticket.due:
            delayed.append(i)
            continue
        answers = allowed(i, ticket.due, max(replies) >= 0)
        if any(a[0] == "cite" for a in answers):
            due_set[i] = answers
    stats = {}
    for method, arm in trace_set.items():
        citations = {i: event for i, event in arm["closed"].items() if event[1] == "cite"}
        by_due = {i for i, event in citations.items() if event[0] <= shift.tickets[i].due}
        matched = {i for i in due_set if i in by_due and citations[i][1:] in due_set[i]}
        stats[method] = {
            "cited": len(citations), "timely": len(by_due),
            "comparable": len(due_set), "missing_at_due": len(delayed),
            "matching_due": len(matched), "unmet_due": sorted(set(due_set) - matched),
            "lost": [], "gained": [], "lost_due": [], "gained_due": [],
            "changes": arm["changes"], "stale": arm["stale"],
            "need_reread": arm["need_reread"],
        }
        if method == "rerank":
            reference = (set(citations), matched)
        else:
            stats[method].update(
                lost=sorted(reference[0] - set(citations)),
                gained=sorted(set(citations) - reference[0]),
                lost_due=sorted(reference[1] - matched),
                gained_due=sorted(matched - reference[1]),
            )
    return stats


def one(seed, mode):
    shift = generate(seed, mode)
    oracle = make_checker(shift)
    traces, measures = {}, {}
    for method in ARMS:
        trace = (simulate(shift, "rerank", 80, "base", oracle)
                 if method == "rerank" else simulate_direct(shift, method, oracle))
        traces[method] = opportunities(shift, trace, oracle, method == "rerank")
        raw = orjson.dumps(trace)
        row = score(shift, orjson.loads(raw), "base", oracle)
        row["trace_sha256"] = sha256(raw).hexdigest()
        measures[method] = row
    metrics = compare_tickets(shift, traces, oracle)
    return {"notice": NOTICE, "seed": seed, "mode": mode, "data_sha256": digest(shift),
            "runs": measures, "paired": metrics}


def summarize_trials(rows, mode):
    start = START + 1000 * MODES.index(mode)
    require([r["seed"] for r in rows] == list(range(start, start + 600)) and
            all(r["mode"] == mode for r in rows) and
            len({r["data_sha256"] for r in rows}) == 600, "Sai bộ ca vòng 2")
    reports = {}
    ref_rows = [r["runs"]["rerank"] for r in rows]
    ref = summarize(ref_rows)
    for method in ARMS:
        group = [r["runs"][method] for r in rows]
        summary = summarize(group)
        numbers = Counter()
        for row in rows:
            for k, v in row["paired"][method].items():
                numbers[k] += len(v) if isinstance(v, list) else v
        summary["pairs"] = dict(numbers)
        reports[method] = summary
        if method != "rerank":
            summary["vs_rerank"] = compare(ref, summary)
            if method == "dict3":
                summary["vs_rerank"]["intervals"] = bootstrap(ref_rows, group, mode)
            changes = summary["vs_rerank"]["p95_change"]
            summary["no_new_harm"] = (
                ref["incident_shifts"] == summary["incident_shifts"] == 0
                and numbers["lost"] == numbers["lost_due"] == 0
                and all(v is not None and v <= 5 for v in changes.values())
                and summary["coverage"] is not None and summary["coverage"] >= 0.50)
    return reports


def experiment(out, verify=False, full=False):
    require(read_lock()["threshold"] == 80, "Sai khóa ban đầu")
    result = {"notice": NOTICE, "modes": {}}
    out.mkdir(exist_ok=True, parents=True)
    for idx, mode in enumerate(MODES):
        path = out / (mode + ".jsonl.gz")
        start = START + idx * 1000
        if not verify:
            require(not path.exists(), "Chọn thư mục đầu ra mới")

            def records():
                for seed in range(start, start + 600):
                    if seed % 100 == 0:
                        print(mode, seed, flush=True)
                    yield one(seed, mode)
            save_blocks(path, records())
        rows = load_blocks(path)
        if full:
            for row in rows:
                require(row == one(row["seed"], mode), "Lệch nhật ký phát lại")
        result["modes"][mode] = {"arms": summarize_trials(rows, mode),
                                 "rows_sha256": digest(rows)}
        del rows
    if verify:
        require(result == orjson.loads((out / "summary.json").read_bytes()),
                "Lệch tổng kết vòng 2")
    else:
        save(out / "summary.json", result)
    return result


def main():
    print(NOTICE, flush=True)
    parser = argparse.ArgumentParser(description="O32 · Đối chứng tra thẳng")
    parser.add_argument("command", choices=("run", "verify", "trace"))
    parser.add_argument("--out", type=Path, default=HERE / "dictionary")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--seed", type=int, default=291000)
    parser.add_argument("--mode", choices=MODES, default="steady")
    parser.add_argument("--method", choices=ARMS, default="dict3")
    parser.add_argument("--ticket", type=int, choices=range(120), default=4, metavar="0..119")
    args = parser.parse_args()
    if args.command == "trace":
        shift = generate(args.seed, args.mode)
        oracle = make_checker(shift)
        trace = (simulate(shift, args.method, 80, "base", oracle) if args.method == "rerank"
                 else simulate_direct(shift, args.method, oracle))
        print_ticket({"shift": shift, "trace": trace,
                      "score": score(shift, trace, "base", oracle)}, args.ticket)
        return
    data = experiment(args.out, args.command == "verify", args.full)
    for mode, report in data["modes"].items():
        for key in DIRECT:
            s = report["arms"][key]
            print(mode, key, "· giảm công", s["vs_rerank"]["saving"],
                  "· mất/thêm", s["pairs"]["lost"], s["pairs"]["gained"])


if __name__ == "__main__":
    main()
