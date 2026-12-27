"""Publish the handwritten defense exercises as a local UTF-8 JavaScript dataset."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
import re
import sys

from . import manual


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "practice" / "exercises.js"
REPO = "https://github.com/GauDenAQ/retail-decision-lab/blob/main/"
LOCK = {"P08": 4, "P09": 0, "P10": 2, "P13": 4}

# No solution values here. Pin the label order so an upstream reordering cannot
# silently move an answer across a reveal boundary or give it the wrong unit.
K = "nghìn đồng"
M = "triệu đồng"
P = "xác suất (0–1)"
POINT = "điểm"
GUIDE = {
    "P05": (
        "Hỗ trợ kích hoạt",
        "Bạn dành suất hỗ trợ cho ai? Ghi lý do dựa trên thông tin lúc chốt.",
        [("A có điều kiện", "mức tăng (0–1)"), ("A lúc chốt", "lượt kỳ vọng"),
         ("B lúc chốt", "lượt kỳ vọng"), ("Điểm hòa", "tỷ lệ (0–1)"),
         ("Lợi thế B", "lượt kỳ vọng")],
    ),
    "P06": (
        "Quỹ hoàn tiền",
        "Bạn duyệt mức trần nào cho mỗi thẻ? Ghi lý do và nghĩa vụ phải bảo đảm.",
        [("Gộp sai", "đồng"), ("Theo thẻ", "đồng"), ("Cam kết", "đồng"),
         ("Thiếu quỹ", "đồng"), ("Trần an toàn", "đồng/thẻ")],
    ),
    "P07": (
        "Phân công theo phút",
        "Bạn chọn gói nào hay giữ nguyên? Ghi lịch giao việc và lý do.",
        [("Cận chia nhỏ", K), ("Việc nguyên", K), ("Gói hai phút", K),
         ("Gói ba phút", K), ("Lãi thêm", K)],
    ),
    "P08": (
        "Rủi ro danh mục",
        "Bạn giữ X hay chia đôi? Ghi lý do, phân biệt lợi nhuận với điểm có phạt.",
        [("Giữ X", POINT), ("Lãi chia đôi", M), ("Đuôi gốc", M), ("Điểm gốc", POINT),
         ("Đuôi ghép sai", M), ("Điểm ghép sai", POINT)],
    ),
    "P09": (
        "Điều phối cuối ca",
        "Bạn nhận việc nào ở phút 330? Ghi lý do, quy tắc nhận việc và cách đếm hồ sơ xong.",
        [("A quay lại", "mốc phút"), ("Lần sửa", "phút"), ("Sớm nhất", "mốc phút"),
         ("Đúng hạn", "hồ sơ"), ("Khi rút một phút", "hồ sơ")],
    ),
    "P10": (
        "Giữ chân khách hàng",
        "Với mỗi mô hình, bạn liên hệ ai vào ngày nào hay bỏ qua? Ghi lý do cho từng lựa chọn.",
        [("Dự báo M", K), ("Dự báo N", K), ("Brier tăng M", "điểm Brier"),
         ("Brier tăng N", "điểm Brier"), ("Lãi chấm M", K),
         ("Lãi chấm N", K), ("Chênh lãi", K)],
    ),
    "P11": (
        "Phân bổ hỗ trợ",
        "Bạn cấp hỗ trợ cho hộ nào? Ghi lý do và cách xử lý phần quỹ còn lại.",
        [("Lãi khả thi", K), ("Giá phụ", "nghìn đồng/đơn vị"),
         ("Cận trên", K), ("Lãi tăng", K)],
    ),
    "P12": (
        "Thử nghiệm hai đợt",
        "Bạn mở hay hoãn kế hoạch? Ghi lý do dựa trên quy tắc dừng và hạn quỹ.",
        [("Ngày mỗi đợt", "ngày"), ("Báo thắng sai", P), ("Chi kỳ vọng", K),
         ("Cam kết", K), ("Xác suất vượt", P)],
    ),
    "P13": (
        "Điều phối tồn kho",
        "Bạn chọn ngày và mức tồn nào hay bỏ qua chuyến? Ghi lý do trước khi xem nhu cầu.",
        [("Ngày nạp", "chỉ số ngày"), ("Mức nạp tới", "bó"), ("Chi dự báo", K),
         ("Chuyến khi phí 9", "chuyến"), ("Thiếu phục vụ", "bó"), ("Hụt cuối kỳ", "bó"),
         ("Chi chấm", K), ("Bỏ qua", K)],
    ),
    "P14": (
        "Xếp chỗ theo vùng",
        "Bạn có thể xác nhận bao nhiêu chỗ trong từng kịch bản? Ghi lý do theo nhóm khách.",
        [("Số xa tối thiểu", "người"), ("Xa tối đa ở 71", "người"),
         ("Chỗ ở 70", "chỗ"), ("Tổng mét", "m")],
    ),
    "P15": (
        "Cảnh báo số dư",
        "Bạn có gửi cảnh báo không? Ghi lý do và cách ghép các ngày vào từng tuần.",
        [("Phân vị gốc", K), ("Phân vị ghép lại", K), ("Hiệu điểm", POINT)],
    ),
    "P16": (
        "Lịch triển khai dự án",
        "Bạn khởi công dự án nào trước? Ghi lịch theo quý và lý do chọn lịch đó.",
        [("A đi trước", M), ("B đi trước", M), ("Chênh lệch", M),
         ("Sau tăng công", M), ("Lợi ích tăng", M)],
    ),
}

# This publisher supports only the three inline constructs used in the worksheets.
TOKEN = re.compile(
    r"\*\*(?P<strong>[^*\n]+)\*\*|"
    r"`(?P<code>[^`\n]+)`|"
    r"\[(?P<label>[^\[\]\n]+)\]\((?P<path>[^()\n]+)\)"
)
SOURCE = re.compile(
    r"(?:\.\./\.\./projects/P(?:0[5-9]|1[0-6])/(?:README\.md|model\.py|queueing\.py|design\.py)"
    r"|\.\./impact/README\.md)"
)


def link(label, path):
    if path == "reveal.md" or path in {f"reveal.md#{code.lower()}" for code in manual.REVEAL}:
        return escape(label)
    if not SOURCE.fullmatch(path):
        raise ValueError(f"Liên kết ngoài phạm vi tài liệu dự án: {path}")
    source = (manual.HERE / path).resolve(strict=True)
    dest = source.relative_to(ROOT).as_posix()
    if not source.is_file() or not dest.startswith(("projects/", "training/impact/")):
        raise ValueError(f"Nguồn không hợp lệ: {path}")
    return (f'<a href="{REPO}{escape(dest)}" target="_blank" rel="noopener noreferrer">'
            f"{escape(label)}</a>")


def inline(text):
    def literal(value):
        if "](" in value or "**" in value or "`" in value:
            raise ValueError("Dấu định dạng hoặc liên kết chưa khép đúng")
        return escape(value)

    start = 0
    pieces = []
    for m in TOKEN.finditer(text):
        pieces.append(literal(text[start:m.start()]))
        if m["path"] is not None:
            pieces.append(link(m["label"], m["path"]))
        else:
            tag = m.lastgroup
            pieces.append(f"<{tag}>{escape(m[tag])}</{tag}>")
        start = m.end()
    pieces.append(literal(text[start:]))
    return "".join(pieces)


def table(lines):
    if len(lines) < 3 or not all(x.startswith("|") and x.endswith("|") for x in lines):
        raise ValueError("Bảng cần dòng tiêu đề, phân cách và dữ liệu")
    columns, dividers, *rows = [[c.strip() for c in line[1:-1].split("|")] for line in lines]
    if (not all(columns) or not all(re.fullmatch(r":?-{3,}:?", c) for c in dividers)
            or any(len(row) != len(columns) for row in [dividers, *rows])):
        raise ValueError("Bảng thiếu cột hoặc sai định dạng")
    header = "".join(f'<th scope="col">{inline(c)}</th>' for c in columns)
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                   for row in rows)
    return ('<div class="data" tabindex="0" role="region" aria-label="Bảng dữ kiện">'
            f"<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>")


def render(block):
    pieces = []
    for paragraph in re.split(r"\n[ \t]*\n+", block.strip()):
        lines = [line.strip() for line in paragraph.splitlines()]
        if any(line.startswith("|") for line in lines):
            pieces.append(table(lines))
        elif lines:
            pieces.append("<p>" + inline(" ".join(lines)) + "</p>")
    return "\n".join(pieces)


def workbook(root=manual.HERE):
    questions = manual.sections("questions.md", root)
    answers = manual.sections("answers.md", root)
    more = manual.sections("reveal.md", root)
    if tuple(questions) != tuple(GUIDE) or tuple(more) != tuple(LOCK):
        raise ValueError("Danh sách bài thực hành đã thay đổi")
    problems = {}
    for code, question in questions.items():
        topic, decision, units = GUIDE[code]
        title = re.match(r"\A\*\*([^*\n]+)\*\*\s+", question)
        if not title:
            raise ValueError(f"{code} · thiếu tiêu đề đầu câu")
        body = question[title.end():]
        reveal = more.get(code, "")
        if re.search(r"`[^`\n]+ = [^`\n]+`", body + "\n" + reveal):
            raise ValueError(f"{code} · ô đáp số lẫn vào dữ kiện")
        fields = []
        for line, (expected, unit) in zip(manual.check(code, root), units, strict=True):
            label, sep, answer = line.partition(" = ")
            if label != expected or not sep or not answer:
                raise ValueError(f"{code} · nhãn hoặc thứ tự ô đã đổi ở {expected}")
            fields.append(dict(label=label, unit=unit, answer=answer))
        problems[code] = dict(title=title[1], topic=topic, ask=render(body), decision=decision,
                              lock=LOCK.get(code, len(fields)), reveal=render(reveal),
                              answer=render(answers[code]), fields=fields)
    return dict(notice=manual.NOTICE, problems=problems)


def javascript():
    data = json.dumps(workbook(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    # Keep the JavaScript single-line even for Unicode paragraph separators in source text.
    data = data.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return ("const WORKBOOK = " + data + ";\n").encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Đối chiếu bộ phiếu thực hành với nguồn Markdown.",
                                     allow_abbrev=False)
    parser.add_argument("--write", action="store_true", help="Tạo lại docs/practice/exercises.js.")
    args = parser.parse_args(argv)
    print(manual.NOTICE)
    try:
        expected = javascript()
        if args.write:
            OUTPUT.parent.mkdir(parents=True, exist_ok=True)
            OUTPUT.write_bytes(expected)
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != expected:
            print("Thiếu hoặc sai exercises.js. Dùng --write để tạo lại.", file=sys.stderr)
            return 1
    except (OSError, ValueError) as exc:
        print(f"Không thể xuất dữ liệu thực hành. {exc}", file=sys.stderr)
        return 2
    print("docs/practice/exercises.js khớp đề, dữ kiện mở sau và đáp án.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
