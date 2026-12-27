"""Run the complete cross-media audit from the root of the repository."""

from __future__ import annotations

import argparse
from subprocess import SubprocessError
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .measure import NOTICE, measure
from .office import read_reports, vn
from .web import check_rendered, rendered, source_checks


def preciseness(word, slide, app):
    """Flag exact language around a rounded financial boundary, separately from numeric drift."""
    qualifiers = ("xấp xỉ", "làm tròn", "≈", "237,15")
    for part, body, locator in (("Word", word, "237,14"), ("Slide 6", slide, "237,14"),
                                ("Web", app, "fmt(p.break_even_bp)")):
        point = body.find(locator)
        context = body[max(point-50, 0):point + 165].lower()
        near = body[max(point-15, 0):point].lower()
        if point < 0 or not (any(term in context for term in qualifiers)
                             or "khoảng" in near or "gần" in near):
            yield f"{part} · cần nói rõ 237,14 là mức làm tròn"
    if "Nhu cầu dồn ngày 31" in app:
        yield "Web · P03 late thay ngày bắt đầu, không dồn hết nhu cầu vào ngày 31"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="Yêu cầu cả số liệu lẫn diễn đạt về mốc phí làm tròn đều khớp")
    args = parser.parse_args(argv)
    print(NOTICE)
    try:
        studies, info = measure()
        word, slides, _ = read_reports(studies, info)
        app = source_checks()
        check_rendered(rendered(), studies)
        warnings = list(preciseness(word, slides[6], app))
        for code, label in (("P02", "giảm bỏ lỡ"), ("P03", "lãi tăng"), ("P13", "chi thêm")):
            item = studies[code]
            print(code, label, vn(item["primary"]["mean_k"]), item["unit"])
        print("8.256 dòng chính · 5 biểu đồ và bảng tính · 10 slide cùng ghi chú")
        print("Web · 11 tình huống · 10 phép định phí · 453 vị trí thanh trượt")
        print("P03 · hiệu ở 237,14 và 237,15 điểm phí",
              *(vn(info["rounded"][p]["mean_k"], 6, signed=True) for p in ("237.14", "237.15")),
              "nghìn đồng")
        print("P13 · nếu tính cả phạt cuối kỳ", vn(info["full_delta"]), "nghìn đồng")
        n, cost = info["both_pass"]
        print("P13 · nếu chỉ lấy", n, "cặp cùng đạt", vn(cost), "nghìn đồng")
        print("P13 · tỷ lệ gộp của simple", vn(100 * info["pooled_simple"], 3) + "%",
              "· số kỳ premium có cả hai cảnh báo máy", info["both_machine_indicators"])
        for warning in warnings:
            print("Lưu ý ·", warning)
        if args.check and warnings:
            return 1
    except (ValueError, OSError, ArithmeticError, KeyError, IndexError, AttributeError, TypeError,
            ParseError, BadZipFile, SubprocessError) as err:
        print("Không xác minh được ·", err, file=sys.stderr)
        return 1
    print("Các phép đối chiếu số liệu đã khớp.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
