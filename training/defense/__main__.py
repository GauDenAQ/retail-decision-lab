"""Kiểm kết quả hoặc rút một phiếu để bảo vệ phương án."""

from __future__ import annotations

from argparse import ArgumentParser
import sys

from .manual import CASES, NOTICE, REVEAL, check, sections


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--case", choices=tuple(CASES), help="Chọn một bài")
    stage = cli.add_mutually_exclusive_group()
    stage.add_argument("--ask", action="store_true", help="Chỉ hiện câu hỏi")
    stage.add_argument("--reveal", action="store_true", help="Mở dữ kiện sau khi đã chốt")
    stage.add_argument("--answer", action="store_true", help="Hiện lời giải sau khi kiểm số")
    args = cli.parse_args(argv)
    if (args.ask or args.reveal or args.answer) and not args.case:
        cli.error("Chọn --case khi đọc phiếu")
    if args.reveal and args.case not in REVEAL:
        cli.error("Các bài có phiếu bổ sung gồm " + ", ".join(REVEAL))
    print(NOTICE)
    try:
        if args.ask or args.reveal:
            source = "questions.md" if args.ask else "reveal.md"
            print(args.case, sections(source)[args.case], sep="\n")
            return 0
        if args.answer:
            check(args.case)
            print(args.case, sections("answers.md")[args.case], sep="\n")
            return 0
        codes = [args.case] if args.case else list(CASES)
        total = 0
        for code in codes:
            verified = check(code)
            total += len(verified)
            print(code, " · ".join(verified))
        print(f"Đã khớp {total} kết quả của {len(codes)} bài.")
        return 0
    except (OSError, ValueError, ArithmeticError, KeyError) as err:
        print(f"Không xác minh được · {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
