"""Build or audit the printable Vietnamese defense workbook. Run from the repository root."""
from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Mm, Pt, RGBColor
from lxml import html, etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from training.defense import publish, manual

FILE = HERE / "Defense_Workbook.docx"
DIGEST = "4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6"
CODES = tuple(f"P{i:02}" for i in range(5, 17))
MORE = ("P08", "P09", "P10", "P13")
ORDER = ("Index", "Guide", *("Q"+c for c in CODES), *("R"+c for c in MORE),
         *("A"+c for c in CODES))
PAGES = {name: i for i, name in enumerate(ORDER, 1)}
INK, BLUE, TEAL, MUTED, OCHRE = "162D3B", "17466A", "006455", "394F5F", "854011"
WIDTH = 172
FONT = "Times New Roman"
PHASE = {"Q": "PHIẾU ĐỀ", "R": "DỮ KIỆN MỞ SAU", "A": "LỜI GIẢI"}
LABELS = ("Quyết định", "Phép tính", "Dữ liệu", "Đơn vị", "Điều kiện dừng")
# Relative widths for the native source tables, in source column order.
WIDTHS = {
    "QP05": (13, 15, 14, 16, 21, 21), "QP06": (20, 40, 40),
    "QP07": (15, 14, 20, 23, 28), "QP08": (22, 39, 39),
    "QP09": (15, 20, 22, 25, 18), "RP09": (15, 20, 22, 25, 18),
    "QP10": (16, 14, 14, 14, 14, 14, 14), "RP10": (19, 33, 24, 24),
    "QP11": (18, 31, 51), "QP12": (15, 12, 15, 15, 15, 16, 12),
    "QP13": (40, 60), "RP13": (40, 60), "QP14": (26, 29, 45),
    "QP15": (14, 43, 43), "QP16": (16, 10, 26, 26, 22),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    blob = publish.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    need(hashlib.sha256(blob).hexdigest() == DIGEST, "Sai phiên bản exercises.js")
    need(blob == publish.javascript(), "Bản web lệch đề, dữ kiện, đáp án hoặc phép tính")
    obj = json.loads(blob.removeprefix(b"const WORKBOOK = ").removesuffix(b";\n"))
    cases = obj["problems"]
    need(obj["notice"] == manual.NOTICE and tuple(cases) == CODES, "Sai danh sách")
    need(tuple(c for c, x in cases.items() if x["reveal"]) == MORE, "Sai nhóm mở sau")
    need([cases[c]["lock"] for c in MORE] == [4, 0, 2, 4], "Sai ranh giới mở")
    need(sum(x["lock"] for x in cases.values()) == 46 and
         sum(len(x["fields"]) for x in cases.values()) == 62, "Sai số ô")
    raw = (manual.HERE / "README.md").read_text(encoding="utf-8")
    rubric = re.findall(r"^\| (\d+) \| ([^|]+) \|$", raw, re.M)
    need([int(a) for a, _ in rubric] == [20, 30, 20, 15, 15], "Đổi thang tự chấm")
    return cases, rubric


def tag(local, **attrs):
    el = OxmlElement("w:" + local)
    for k, v in attrs.items():
        el.set(qn("w:"+k), str(v))
    return el


def font(obj, size=None, color=None, bold=None):
    f = obj.font
    f.name = FONT
    if size:
        f.size = Pt(size)
    if color:
        f.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        f.bold = bold
    r = obj.element.get_or_add_rPr()
    node = r.rFonts
    for a in list(node.attrib):
        if "theme" in a.lower():
            del node.attrib[a]
    for a in ("ascii", "hAnsi", "eastAsia", "cs"):
        node.set(qn("w:"+a), FONT)
    r.append(tag("lang", val="vi-VN"))


def text(p, s, **kw):
    r = p.add_run(s)
    if kw:
        font(r, **kw)
    return r


def link(p, s, target):
    if target in PAGES:
        a = tag("hyperlink", anchor=target)
    else:
        need(target.startswith(publish.REPO), "Liên kết ngoài kho")
        rel = p.part.relate_to(target, RT.HYPERLINK, is_external=True)
        a = tag("hyperlink")
        a.set(qn("r:id"), rel)
    r = text(p, s, color=BLUE)
    r.underline = True
    a.append(r._r)
    p._p.append(a)


def mark(p, name):
    start = tag("bookmarkStart", id=PAGES[name], name=name)
    p._p.insert(1 if p._p.pPr is not None else 0, start)
    p._p.append(tag("bookmarkEnd", id=PAGES[name]))


def sheet():
    d = Document()
    sec = d.sections[0]
    sec.page_height, sec.page_width = Mm(297), Mm(210)
    sec.left_margin = sec.right_margin = Mm(19)
    sec.top_margin = sec.bottom_margin = Mm(19)
    sec.header_distance = sec.footer_distance = Mm(9)
    for name, size, color, bold, before, after, spacing in (
        ("Normal", 12, INK, False, 0, 6, 1.08),
        ("Title", 24, BLUE, True, 0, 7, 1.04),
        ("Heading 1", 19, BLUE, True, 0, 7, 1.03),
        ("Heading 2", 14, BLUE, True, 6, 4, 1.02),
        ("Header", 10, MUTED, False, 0, 0, 1.0),
        ("Footer", 10, MUTED, False, 0, 0, 1.0),
        ("Phase", 10.5, TEAL, True, 0, 3, 1.0),
        ("Band", 11.5, MUTED, False, 5, 5, 1.05),
        ("Cell", 11.5, INK, False, 0, 0, 1.0),
        ("Instruction", 11, MUTED, False, 7, 3, 1.05),
        ("Line", 12, INK, False, 0, 0, 1.0),
    ):
        s = d.styles[name] if name in d.styles else d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        font(s, size, color, bold)
        fmt = s.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing, fmt.widow_control = spacing, True
        fmt.keep_with_next = name in ("Title", "Heading 1", "Heading 2", "Phase")
        if name == "Phase":
            fmt.tab_stops.add_tab_stop(Mm(WIDTH), WD_TAB_ALIGNMENT.RIGHT)
        for b in s.element.xpath("./w:pPr/w:pBdr"):
            b.getparent().remove(b)
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.add_run(manual.NOTICE)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    text(fp, "Retail Decision Lab     /     Thực hành bảo vệ quyết định     /     Trang ")
    fp._p.append(tag("fldSimple", instr="PAGE"))
    text(fp, " / ")
    fp._p.append(tag("fldSimple", instr="NUMPAGES"))
    prop = d.core_properties
    prop.author = prop.last_modified_by = prop.comments = ""
    prop.title = "Thực hành bảo vệ quyết định"
    prop.subject = "12 bài tập mô phỏng P05–P16"
    return d


def page(d, key, phase, title, color=TEAL):
    top = d.add_paragraph(style="Phase")
    top.paragraph_format.page_break_before = key != "Index"
    text(top, phase, color=color)
    if key != "Index":
        text(top, "\t")
        link(top, "Mục lục", "Index")
    mark(top, key)
    d.add_paragraph(title, style="Title" if key == "Index" else "Heading 1")


def grid(d, label, widths, rows, numeric=(), height=22, size=11.5, shade=BLUE):
    t = d.add_table(rows=0, cols=len(widths))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    props = t._tbl.tblPr
    borders = tag("tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(tag(edge, val="single", sz=4, color="B2C3CE"))
    props.append(borders)
    mar = tag("tblCellMar")
    for edge in ("top", "bottom", "left", "right"):
        mar.append(tag(edge, w=45 if edge in ("top", "bottom") else 90, type="dxa"))
    props.append(mar)
    props.append(tag("tblCaption", val=label))
    widths = [Mm(WIDTH*w/sum(widths)) for w in widths]
    for col, width in zip(t.columns, widths, strict=True):
        col.width = width
    for i, row in enumerate(rows):
        r = t.add_row()
        r.height = Pt(height if i else 23)
        tr = r._tr.get_or_add_trPr()
        tr.append(tag("cantSplit"))
        if not i:
            tr.append(tag("tblHeader"))
        for j, (c, width, item) in enumerate(zip(r.cells, widths, row, strict=True)):
            c.width = width
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            fill = shade if not i else ("F0F5F8" if i%2 else "FFFFFF")
            tc = c._tc.get_or_add_tcPr()
            rule = tag("tcBorders")
            for side in ("top", "bottom"):
                rule.append(tag(side, val="single", color="859FB1" if not item else "BECED7", sz=12 if not item else 8))
            tc.append(rule)
            tc.append(tag("shd", fill=fill))
            p = c.paragraphs[0]
            p.style = "Cell"
            if j in numeric:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if isinstance(item, tuple):
                link(p, *item)
            else:
                text(p, item, size=size, color="FFFFFF" if not i else INK, bold=not i)
    return t


def lines(d, n, ht=24):
    for _ in range(n):
        p = d.add_paragraph(style="Line")
        p.paragraph_format.line_spacing = Pt(ht)
        b = tag("pBdr")
        for side in ("bottom", "between"):
            b.append(tag(side, val="single", sz=4, color="A3B4C1", space=1))
        p._p.get_or_add_pPr().append(b)


def heading(d, title):
    return d.add_paragraph(title, style="Heading 2")


def loc(name):
    return (str(PAGES[name]), name)


def front(d, cases, rubric):
    page(d, "Index", "RETAIL DECISION LAB     /     P05–P16", "Thực hành bảo vệ quyết định")
    d.add_paragraph("Chọn một bài và lấy riêng tờ đề. Ghi điều bạn biết, cách tính và lựa chọn của mình. "
                    "Chỉ nhận thêm dữ kiện khi đã chốt câu trả lời đầu tiên.")
    p = d.add_paragraph(style="Band")
    link(p, "Hướng dẫn và thang tự chấm ở trang 2", "Guide")
    text(p, ". Trong Word, dùng Ctrl và nhấp số trang để đến đúng phiếu.")
    rows = [["Bài", "Chủ đề", "Đề", "Mở sau", "Lời giải", "Số ô"]]
    for c, x in cases.items():
        rows.append([c, x["topic"], loc("Q"+c), loc("R"+c) if c in MORE else "—",
                     loc("A"+c), str(len(x["fields"]))])
    grid(d, "Đường dẫn từng phiếu", (10, 40, 9, 15, 15, 11), rows, (2,3,4,5), height=26)
    heading(d, "Chuẩn bị ba tập khi in")
    d.add_paragraph("In A4 một mặt. Phát trang 3–14 cho người làm. Người hỏi giữ riêng trang 15–18 "
                    "và phát đúng mã khi đến lượt. Dấu gạch ngang nghĩa là bài không có phiếu mở. "
                    "Cất trang 19–30 cho đến khi đã ghi xong mọi kết quả.")
    heading(d, "Đọc kết quả đúng phạm vi")
    d.add_paragraph("Đối chiếu 62 kết quả với phương án chuẩn, gồm 46 ô lúc chốt và 16 ô sau khi mở. Tự chấm phần lập luận. "
                    "Nếu chọn phương án khác, hãy giữ cả hai phép tính để giải thích chênh lệch.")
    d.add_paragraph("Đây là bài tập tình huống. Khi phỏng vấn, hãy nói rõ dữ liệu do mô phỏng tạo ra. "
                    "Không dùng kết quả làm thành tích của ngân hàng hoặc bằng chứng từng vận hành hệ thống thật.",
                    style="Instruction")

    page(d, "Guide", "HƯỚNG DẪN     /     NGƯỜI HỎI VÀ NGƯỜI TRÌNH BÀY", "Một lượt bảo vệ trong 10 phút")
    grid(d, "Nhịp thực hành", (19,81), [
        ["Thời gian", "Việc cần làm"],
        ["Phút 0–2", "Xác định ai quyết định, được biết gì tại thời điểm đó và đang so với phương án nào."],
        ["Phút 2–5", "Tính và ghi kết quả theo đơn vị trong bảng rồi chốt. Ghi giờ hoặc lưu một bản riêng. Với P09, chỉ chốt quy tắc và cách đếm."],
        ["Phút 5–8", "Mở đúng phiếu nếu có. Giữ nguyên lượt đầu. Người hỏi yêu cầu bảo vệ cả phương án đã loại."],
        ["Phút 8–10", "Đối chiếu kết quả. Giải thích một sai lệch hoặc một điều kiện khiến bạn phải dừng."],
    ], height=37)
    heading(d, "Phiếu tự chấm cho một bài")
    d.add_paragraph("Ghi điểm từng hàng sau khi trình bày. Mức gợi ý là 80/100. Phép so 62 ô số trong cả tập "
                    "chỉ kiểm tra kết quả của phương án chuẩn.")
    grid(d, "Thang tự đánh giá", (20, 65, 15), [["Nội dung", "Bằng chứng cần đưa ra", "Điểm"]] +
         [[k, why, "      / "+score] for k, (score, why) in zip(LABELS, rubric, strict=True)],
         (2,), height=40)
    p = d.add_paragraph(style="Band")
    text(p, "Bài  __________       Tổng  ______ / 100       Điều cần làm lại  ______________________", bold=True)
    heading(d, "Khi nào cần làm lại dù điểm cao?")
    d.add_paragraph("Làm lại nếu đã xem trước dữ kiện, bỏ ràng buộc, xóa hồ sơ tồn, coi cận trên là lợi ích đã thu "
                    "hoặc gán kết quả cho một đơn vị thật. Giữ câu trả lời cũ và nêu dữ kiện khiến bạn đổi ý.")
    p = d.add_paragraph(style="Instruction")
    text(p, "Tra cứu từ thư mục gốc của dự án tại ")
    link(p, "training/defense/README.md", publish.REPO+"training/defense/README.md")
    text(p, " và ")
    link(p, "docs/practice", publish.REPO+"docs/practice/index.html")
    text(p, ". Đề, phiếu bổ sung và lời giải lần lượt nằm trong questions.md, reveal.md và answers.md.")

def source_table(node):
    return [[c.text_content() for c in tr] for tr in node.xpath(".//tr")]


def prose(d, key, body):
    for el in html.fragments_fromstring(body):
        if el.tag == "div":
            grid(d, key+" data", WIDTHS[key], source_table(el),
                 range(1, len(WIDTHS[key])), height=21, size=11)
            continue
        need(el.tag == "p", "Đoạn không hỗ trợ")
        p = d.add_paragraph()
        if p._p.getprevious().tag == qn("w:tbl"):
            p.paragraph_format.space_before = Pt(6)
        if el.text:
            text(p, el.text)
        for child in el:
            s = child.text_content()
            if child.tag == "a":
                link(p, s, child.get("href"))
            elif child.tag == "strong":
                text(p, s.replace(" · ", ". "), color=BLUE, bold=True)
            else:
                need(child.tag == "code" and key.startswith("A"), "Sai vị trí ô số")
                text(p, s, color=TEAL, bold=True)
            if child.tail:
                text(p, child.tail)


def blanks(d, key, fields):
    if not fields:
        return
    grid(d, key+" blanks", (40, 27, 33),
         [["Đại lượng", "Kết quả của bạn", "Đơn vị"]] +
         [[f["label"], "", f["unit"]] for f in fields], height=25, shade=TEAL)


def question(d, c, x):
    key = "Q"+c
    page(d, key, PHASE["Q"]+"     /     "+c, x["topic"])
    p = d.add_paragraph()
    text(p, x["title"], bold=True, color=BLUE, size=13)
    prose(d, key, x["ask"])
    heading(d, "Quyết định và căn cứ")
    d.add_paragraph(x["decision"])
    lines(d, {"P09": 5, "P10": 8, "P11": 6, "P13": 6, "P14": 5, "P15": 5}.get(c, 4), 22 if c == "P16" else 24)
    if c == "P09":
        heading(d, "Nhật ký từ phút 330 đến phút 341")
        d.add_paragraph("Ghi thời điểm, sự kiện đã biết và việc bạn được phép làm tại mốc đó.")
        lines(d, 6)
    if x["lock"]:
        d.add_paragraph("Ghi kết quả đúng đơn vị. Giữ phân số nếu số thập phân không hữu hạn.",
                        style="Instruction")
        blanks(d, key, x["fields"][:x["lock"]])
    p = d.add_paragraph(style="Instruction")
    text(p, "Giờ chốt  __________     ", color=BLUE, bold=True)
    if c in MORE:
        what = "quy tắc và cách đếm" if not x["lock"] else f"quyết định và {x['lock']} ô số"
        text(p, f"Khóa {what} trước khi nhận phiếu {c} ở trang {PAGES['R'+c]}.")
    else:
        text(p, "Giữ bản đã chốt. Nêu một điều kiện khiến bạn phải dừng trước khi xem lời giải.")


def reveal(d, c, x):
    key = "R"+c
    page(d, key, PHASE["R"]+"     /     "+c, x["topic"], OCHRE)
    p = d.add_paragraph()
    text(p, f"Chỉ dùng sau khi chốt đề trang {PAGES['Q'+c]}. Giữ nguyên bản đầu.", color=OCHRE, bold=True)
    prose(d, key, x["reveal"])
    heading(d, "Tính theo phương án chuẩn")
    blanks(d, key, x["fields"][x["lock"]:])
    heading(d, "Đối chiếu với lựa chọn ban đầu")
    d.add_paragraph("Nếu chọn khác, hãy tính riêng. Bạn sẽ giữ hay đổi quyết định? Vì sao?")
    lines(d, {"P08": 13, "P09": 5, "P10": 3, "P13": 7}[c], 23)
    d.add_paragraph("Giờ hoàn tất  __________     Giữ cả hai lượt để trình bày trước khi đối chiếu lời giải.",
                    style="Instruction")


def answer(d, c, x):
    key = "A"+c
    page(d, key, PHASE["A"]+"     /     "+c, x["topic"], BLUE)
    p = d.add_paragraph(style="Band")
    link(p, f"Đề trang {PAGES['Q'+c]}", "Q"+c)
    if x["reveal"]:
        text(p, " và ")
        link(p, f"phiếu mở trang {PAGES['R'+c]}", "R"+c)
    text(p, ". Đối chiếu với phương án chuẩn, sau đó tự chấm phần lập luận.")
    grid(d, key+" results", (37, 17, 30, 16),
         [["Đại lượng", "Kết quả", "Đơn vị", "Lượt"]] +
         [[f["label"], f["answer"], f["unit"], "Chốt" if i < x["lock"] else "Mở sau"]
          for i, f in enumerate(x["fields"])], (1,), height=20, size=11.5)
    heading(d, "Giải thích từ bốn góc nhìn")
    prose(d, key, x["answer"])
    p = d.add_paragraph(style="Band")
    text(p, f"Số ô khớp  ____ / {len(x['fields'])}       Điểm tự chấm  ____ / 100       ", bold=True, color=TEAL)
    link(p, "Thang điểm trang 2", "Guide")
    d.add_paragraph("Điều tôi sẽ giải thích khác ở lần sau", style="Instruction")
    lines(d, 1 if c == "P10" else 2 if c == "P13" else 4)


def create(cases, rubric):
    d = sheet()
    front(d, cases, rubric)
    for c in CODES:
        question(d, c, cases[c])
    for c in MORE:
        reveal(d, c, cases[c])
    for c in CODES:
        answer(d, c, cases[c])
    blob, result = BytesIO(), BytesIO()
    d.save(blob)
    with ZipFile(blob) as src, ZipFile(result, "w") as dst:
        for k in sorted(src.namelist()):
            dst.writestr(ZipInfo(k, (2000, 1, 1, 0, 0, 0)), src.read(k), compress_type=ZIP_DEFLATED)
    return result.getvalue()


def audit(data, cases):
    """Read saved XML. Rebuild the numerical inputs from Word and recompute each result."""
    ns = {"w": qn("w:body")[1:].split("}")[0]}
    def xpath(el, path):
        return el.xpath(path, namespaces=ns)

    def read(el):
        return "".join(xpath(el, ".//w:t/text()"))

    with ZipFile(BytesIO(data)) as z:
        need(z.testzip() is None, "Lỗi ZIP")
        main = etree.fromstring(z.read("word/document.xml"))
        need(read(etree.fromstring(z.read("word/header1.xml"))) == manual.NOTICE, "Thiếu nhãn")
        need(xpath(etree.fromstring(z.read("word/footer1.xml")), ".//w:fldSimple/@w:instr")
             == ["PAGE", "NUMPAGES"], "Sai số trang")
        rels = etree.fromstring(z.read("word/_rels/document.xml.rels"))
        urls = {a.get("Id"):a.get("Target") for a in rels if a.get("TargetMode") == "External"}
        for u in urls.values():
            path = (ROOT / u.removeprefix(publish.REPO)).resolve()
            need(u.startswith(publish.REPO) and path.is_relative_to(ROOT) and path.is_file(), u)
        need(not xpath(main, ".//w:vanish|.//w:ins|.//w:del|.//w:drawing"), "Nội dung ẩn hoặc ảnh")
    pages, tables = {}, {}
    for el in main.find(qn("w:body")):
        starts = xpath(el, "./w:bookmarkStart/@w:name")
        if starts:
            k, = starts
            need(k not in pages, "Mốc trang trùng")
            pages[k] = []
        if el.tag == qn("w:tbl"):
            name, = xpath(el, "./w:tblPr/w:tblCaption/@w:val")
            need(name not in tables, "Trùng bảng "+name)
            if k not in ("Index", "Guide"):
                need(name.startswith(k+" "), "Nhầm bảng "+k)
            tables[name] = [[read(col) for col in xpath(row, "./w:tc")] for row in xpath(el, "./w:tr")]
        elif el.tag == qn("w:p"):
            pages[k].append(read(el))
    need(tuple(pages) == ORDER and len(tables) == 45, "Sai thứ tự hoặc số bảng")
    need(len(xpath(main, ".//w:pageBreakBefore[not(@w:val='0')]")) == 29, "Sai ngắt trang")
    for h in xpath(main, ".//w:hyperlink"):
        target = h.get(qn("w:anchor"))
        if target:
            need(target in PAGES, "Liên kết nội bộ hỏng")
            if read(h).isdigit():
                need(int(read(h)) == PAGES[target], "Sai trang liên kết")
        else:
            need(h.get(qn("r:id")) in urls, "Sai liên kết nguồn")
    def matrix(key):
        rows = tables[key+" data"][1:]
        return {row[0]: tuple(int(v) for v in row[1:]) for row in rows}

    counted = 0
    for c, x in cases.items():
        for phase, part in (("Q","ask"), ("R","reveal"), ("A","answer")):
            if not x[part]:
                continue
            k = phase+c
            words = pages[k]
            if phase == "Q":
                need(x["title"] in words and x["decision"] in words, "Thiếu đề "+c)
            for node in html.fragments_fromstring(x[part]):
                if node.tag == "div":
                    need(tables[k+" data"] == source_table(node), "Sai bảng "+k)
                else:
                    need(node.text_content().replace(" · ", ". ") in words, "Sai đoạn "+k)
            if phase != "A":
                need(not any(f["label"]+" = " in s for f in x["fields"] for s in words), "Lộ đáp án "+k)
                group = x["fields"][:x["lock"]] if phase == "Q" else x["fields"][x["lock"]:]
                blank = tables.get(k+" blanks", [[]])[1:]
                need(blank == [[f["label"], "", f["unit"]] for f in group], "Sai ô trống "+k)
                counted += len(blank)
        rows, extra = matrix("Q"+c), {}
        if c == "P09":
            rows.update(matrix("R"+c))
        if c in ("P10", "P13"):
            extra = matrix("R"+c)
        result = manual.CASES[c][2](rows, extra)
        values = tables["A"+c+" results"][1:]
        for i, ((label, number), field, row) in enumerate(zip(result.items(), x["fields"], values, strict=True)):
            value = manual.display(number)
            need(row == [label, value, field["unit"], "Chốt" if i < x["lock"] else "Mở sau"], c+" "+label)
            need(any(label+" = "+value in p for p in pages["A"+c]), "Sai lời giải "+label)
        need(all(any(p.startswith(role) for p in pages["A"+c])
                 for role in ("Kỹ thuật", "Sản phẩm", "Tài chính", "Rủi ro")), "Thiếu góc nhìn "+c)
    need(counted == 62, "Sai số ô trống")
    print("12 đề, 4 phiếu mở, 12 lời giải, 62 ô số khớp. Số bảng", len(tables))
    print("SHA-256", hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", help="Đọc lại bản Word có sẵn")
    args = parser.parse_args()
    print(manual.NOTICE)
    cases, rubric = sources()
    expected = create(cases, rubric)
    if not args.check:
        audit(expected, cases)
        FILE.write_bytes(expected)
    else:
        data = FILE.read_bytes()
        audit(data, cases)
        with ZipFile(BytesIO(data)) as a, ZipFile(BytesIO(expected)) as b:
            for part in ("document.xml", "header1.xml", "footer1.xml", "_rels/document.xml.rels"):
                need(a.read("word/"+part) == b.read("word/"+part), "Khác bản dựng ở "+part)


if __name__ == "__main__":
    main()
