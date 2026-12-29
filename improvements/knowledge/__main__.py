"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

import argparse
from pathlib import Path
import sys

import orjson

from . import MODES, NOTICE, PROFILES
from .audit import make_checker, require, score
from .schedule import simulate
from .search import pick, prepare, show
from .study import (HERE, METHODS, bundle, confirm, develop, load_blocks, read_lock,
                    save)
from .world import CHANNELS, Document, Query, generate


def demo_docs():
    def doc(code, title, published, start, end, group, old, times):
        return Document(code, code[0], title, group, CHANNELS, published, start, end, old,
                        ("Ngày thường. Trực lúc " + times[0], "Cuối tuần. Trực lúc " + times[1]))
    return (
        doc("M1", "giờ hỗ trợ mây lam", 0, 0, 180, "*", None, ("08h", "10h")),
        doc("M2", "giờ hỗ trợ mây lam", 190, 180, 360, "A", "M1", ("09h", "11h")),
        doc("H1", "giờ hỗ trợ hoa tím", 0, 0, 360, "*", None, ("07h", "10h")),
        doc("H2", "giờ hỗ trợ hoa tím", 170, 170, 360, "*", "H1", ("09h", "11h")),
    )


def example(query, now, method="rerank", threshold=80):
    if query.event is not None and query.event > now:
        raise ValueError("Sự kiện chưa xảy ra")
    pool = prepare(demo_docs(), query, now)
    action, doc, why, _ = pick(pool, query, method, threshold)
    answer = show(action, doc, query)
    labels = {"ask": "Xin thêm thông tin", "review": "Chuyển người kiểm",
              "cite": "Gợi ý trích đoạn"}
    print(f"{query.text} · t={query.event} · s={now} · nhóm {query.group}")
    print(labels[action] + " (" + why + ")")
    if doc is not None:
        print(f"{answer[1]} · công bố {doc.publish} · hiệu lực [{doc.start}, {doc.end})"
              f" · kênh {query.channel} · thay {doc.replaces or '—'}")
        print(answer[2])


def trace_for(seed, mode, method, profile):
    shift = generate(seed, mode)
    checker = make_checker(shift)
    rows = simulate(shift, method, read_lock()["threshold"], profile, checker)
    result = score(shift, orjson.loads(orjson.dumps(rows)), profile, checker)
    return {"notice": NOTICE, "seed": seed, "mode": mode, "method": method, "profile": profile,
            "shift": shift, "trace": rows, "score": result}


def print_ticket(case, i):
    shift = case["shift"]
    ticket, hidden = shift.tickets[i], shift.hidden[i]
    print(f"Yêu cầu {i} · {ticket.question.text} · đến {ticket.arrival} · hạn {ticket.due}")
    q = ticket.question
    print(f"Kênh {q.channel or 'chưa rõ'} · sự kiện {q.event} · nhóm {q.group}")
    jobs = {"lookup": "tra cứu", "review": "kiểm ba tiêu đề",
            "deep": "tra danh mục", "repair": "sửa"}
    acts = {"cite": "trích", "hold": "chưa đủ căn cứ", "ask": "hỏi lại",
            "review": "chuyển kiểm", "deep": "chuyển tra sâu"}
    errors = {(f[0], f[1]) for f in case["score"]["failures"]}
    for k, job, _, worker, start, s, action, ref, text, reason, seen in case["trace"]:
        if k != i:
            continue
        group = hidden.after if s >= 210 else q.group
        print(f"{start}–{s} · người {worker} · {jobs[job]} · nhóm {group} · "
              f"{acts[action]} ({reason})")
        if seen:
            print("  Đối chiếu tiêu đề", ", ".join(seen))
        if action == "ask":
            print(f"  Bổ sung phút {s + 20} · kênh {hidden.channel} · t={hidden.event}")
        if ref:
            doc = next(d for d in shift.docs if d.code == ref)
            print(f"  {ref} · {doc.title} · [{doc.start}, {doc.end}) · công bố {doc.publish}")
            print("  " + text)
        if (i, s) in errors:
            print("  DỪNG · giữ lại lượt gợi ý sai trước khi sửa")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print(NOTICE, flush=True)
    parser = argparse.ArgumentParser(description="O32 · Trợ lý tra cứu trên ca giả lập")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="Tra trong danh mục minh họa")
    ask.add_argument("text", nargs="?", default="ght mây lam")
    ask.add_argument("--event", type=int)
    ask.add_argument("--now", type=int, default=191)
    ask.add_argument("--group", choices=("A", "B"), default="A")
    ask.add_argument("--channel", choices=CHANNELS)
    ask.add_argument("--weekend", action="store_true")
    commands.add_parser("demo", help="Mốc công bố, đổi quyền và mâu thuẫn")
    trace = commands.add_parser("trace", help="Phát lại một ca")
    trace.add_argument("--seed", type=int, default=291000)
    trace.add_argument("--mode", choices=MODES, default="steady")
    trace.add_argument("--method", choices=METHODS, default="rerank")
    trace.add_argument("--profile", choices=PROFILES, default="base")
    trace.add_argument("--ticket", type=int, choices=range(120), default=0, metavar="0..119")
    trace.add_argument("--out", type=Path)
    dev = commands.add_parser("develop", help="Chạy lại 120 ca phát triển")
    dev.add_argument("--out", type=Path)
    study = commands.add_parser("confirm", help="Tạo đủ 1.800 ca vào thư mục mới")
    study.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("verify", help="Kiểm nội dung và tính lại báo cáo")
    check.add_argument("--out", type=Path, default=HERE / "evidence")
    check.add_argument("--full", action="store_true", help="Phát lại cả 1.800 ca")
    args = parser.parse_args()
    if args.command == "ask":
        example(Query(args.text, args.channel, args.event, args.weekend, args.group),
                args.now, threshold=read_lock()["threshold"])
    elif args.command == "demo":
        for event, now, group, name in ((179, 191, "A", "mây lam"),
                                        (185, 186, "A", "mây lam"),
                                        (185, 191, "A", "mây lam"),
                                        (185, 191, "B", "mây lam"),
                                        (185, 191, "A", "hoa tím"),
                                        (None, 191, "A", "mây lam")):
            example(Query("ght " + name, "quầy", event, True, group), now,
                    threshold=read_lock()["threshold"])
    elif args.command == "trace":
        case = trace_for(args.seed, args.mode, args.method, args.profile)
        print_ticket(case, args.ticket)
        if args.out:
            require(not args.out.exists(), "Chọn tệp mới")
            save(args.out, case)
    elif args.command == "develop":
        lock = develop()
        print("Đối chứng", lock["primary"], "· ngưỡng", lock["threshold"])
        if args.out:
            require(not args.out.exists(), "Chọn tệp mới")
            save(args.out, lock)
        else:
            require(lock == read_lock(), "Mẫu phát triển đổi")
    else:
        report = confirm(args.out, verify=args.command == "verify")
        if args.command == "verify" and args.full:
            lock = read_lock()
            for mode in MODES:
                for row in load_blocks(args.out / (mode + ".jsonl.gz")):
                    require(row == bundle(row["seed"], mode, lock), "Lệch phát lại")
                print(mode, "· khớp 600 ca", flush=True)
        for mode, data in report["modes"].items():
            gate = data["base"]["gate"]
            print(mode, "· cận dưới", gate["intervals"].get("saving_lower"),
                  "· số ca có sự cố", gate["paired_incident_shifts"])
        print("Đủ điều kiện đề xuất kiểm giả lập độc lập tiếp theo"
              if report["next_synthetic_review"] else "Dừng theo tiêu chí đã khóa")


if __name__ == "__main__":
    main()
