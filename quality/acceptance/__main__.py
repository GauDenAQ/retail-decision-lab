"""python -B -S -X utf8 -m quality.acceptance [--root ...] [--runs ...] [--json]"""

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import sys

from .records import NOTICE, ROOT
from .verify import verify


def number(v):
    return f"{v:+,.4f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))


def text_report(report):
    print(NOTICE)
    print(f"Khớp {report['reviews']}/16 hồ sơ, {report['paired_runs']} cặp chuẩn, "
          f"{report['reviewer_checks']} lượt kiểm ghi trong 16 biên bản.")
    print(f"Bảng ghi {report['decisions_hashed_in_reports']} dấu quyết định. "
          f"Đã đọc đối chiếu {report['decision_files_checked']} tệp quyết định gốc.")
    extra = report["supporting"]
    print(f"Đối chiếu thêm {extra['loads']} phép đo tải và {extra['time_limits']} lượt so giới hạn thời gian.")
    print("Δ là điểm đề xuất trừ đối chứng. Số dưới đây là bình quân theo cặp.")
    print("Gốc = baseline. Cố định = tốt nhất theo trung bình cả bài. Từng lượt = chọn lại sau chấm.")
    print("Bài   Cặp      Δ gốc        Δ cố định   Δ từng lượt   Đối chứng cố định  Đơn vị")
    for p, v in report["projects"].items():
        a, b, c = (number(v[k]["mean"]) for k in report["definitions"])
        print(f"{p}   {v['pairs']:>3} {a:>14} {b:>14} {c:>13}   {v['comparator_fixed']:<18} {v['unit']}")
    print("Số bài cao hơn / hòa / thấp hơn theo chênh trung bình, cùng ngưỡng 10⁻⁸.")
    for key, label in zip(report["definitions"], ("Gốc", "Cố định", "Từng lượt")):
        a = report["counts"][key]
        print(f"{label:<12} {a['higher']:>2} / {a['tied']} / {a['lower']}")
    print("Không cộng điểm giữa các bài. Giao diện minh họa small/42 ở mục demo của --json.")
    print(report["limits"])


def main(argv=None):
    parser = ArgumentParser(description="Đối chiếu chỉ đọc bộ nghiệm thu 12 + 4 bài.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Gốc bản sao cần kiểm.")
    parser.add_argument("--runs", type=Path, help="Bắt buộc có thêm sổ ban đầu trong thư mục runs này.")
    parser.add_argument("--json", action="store_true", help="In chi tiết cùng nguồn đối chiếu.")
    args = parser.parse_args(argv)
    try:
        out = verify(args.root, args.runs)
    except (ValueError, KeyError, TypeError, OSError, IndexError, ArithmeticError,
            AttributeError, SyntaxError, csv.Error, RuntimeError) as error:
        message = str(error) if isinstance(error, ValueError) else type(error).__name__
        if isinstance(error, FileNotFoundError):
            message = "Thiếu thư mục hoặc tệp " + Path(error.filename or ".").name
        if args.json:
            print(json.dumps(dict(state="REJECTED", notice=NOTICE, error=message), ensure_ascii=False))
        else:
            print(NOTICE, "\nKhông khớp hồ sơ ·", message, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(out, ensure_ascii=False, allow_nan=False, indent=2))
    else:
        text_report(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
