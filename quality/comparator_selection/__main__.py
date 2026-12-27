"""Read-only entry point. Compare with the published result by default."""
import argparse
import csv
import sys

from quality.acceptance.records import NOTICE, PROJECTS

from .report import build, check, pretty, table


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chọn đối chứng rồi chấm trên các hạt còn lại.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Kiểm cả JSON và bảng README (mặc định)")
    modes.add_argument("--json", action="store_true", help="In bản tổng hợp tính lại")
    modes.add_argument("--table", action="store_true", help="In bảng 16 bài tính lại")
    modes.add_argument("--folds", choices=PROJECTS, metavar="Pxx", help="In các cách chia một bài")
    args = parser.parse_args(argv)
    try:
        result, details = build()
        if args.json:
            print(pretty(result), end="")
        elif args.table:
            print(NOTICE, table(result), sep="\n")
        elif args.folds:
            print(pretty(details[args.folds]), end="")
        else:
            check(result)
            print(NOTICE)
            print("Khớp 16 bài, 100 cặp, 335 điểm. Đã kiểm 100 cách giữ lại một hạt và "
                  "1.248 cách chia gần nửa có hướng.")
            for rule, c in result["by_rule"].items():
                print(f"{rule:12} cao hơn {c['higher']} · hòa {c['tied']} · thấp hơn {c['lower']}")
            print(result["limits"])
        return 0
    except (ValueError, TypeError, IndexError, KeyError, OSError, ArithmeticError, csv.Error) as exc:
        print(NOTICE, "Không khớp · " + str(exc), sep="\n", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
