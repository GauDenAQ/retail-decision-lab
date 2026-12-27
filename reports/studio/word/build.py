"""Create the Vietnamese decision memo. Run from a document-only Python environment."""

import csv
import hashlib
from docx.oxml import parse_xml
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from openpyxl import Workbook
from openpyxl.styles import Font
from xml.sax.saxutils import escape, quoteattr
import json
import math
from pathlib import Path
from statistics import fmean, stdev, median
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from io import BytesIO

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor
from docx.text.run import Run
from lxml import etree

ROOT = Path(__file__).resolve().parents[3]
GITHUB = "https://github.com/GauDenAQ/retail-decision-lab"
SITE = "https://gaudenaq.github.io/retail-decision-lab/"
FONT = "Times New Roman"
DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def num(x, digits=2, signed=False):
    if not math.isfinite(x):
        raise ValueError("Expected a finite score")
    prefix = "+" if signed and round(x, digits) > 0 else ""
    value = f"{round(x, digits) or 0:,.{digits}f}"
    return prefix + value.translate(str.maketrans(",.-", ".,−"))


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def tag(name, **attrs):
    node = OxmlElement("w:" + name)
    for key, value in attrs.items():
        node.set(qn("w:" + key), str(value))
    return node


def font(style, size, bold=False, color="000000"):
    f = style.font
    f.name, f.size, f.bold = FONT, Pt(size), bold
    f.color.rgb = RGBColor.from_string(color)
    props = style.element.get_or_add_rPr()
    node = props.find(qn("w:rFonts"))
    for attr in list(node.attrib):
        if "theme" in attr.lower():
            del node.attrib[attr]
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        node.set(qn("w:" + attr), FONT)


def template():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = Inches(1)
    sec.left_margin = sec.right_margin = Inches(1)
    sec.header_distance = sec.footer_distance = Inches(0.5)
    for name, size, before, after in [
        ("Normal", 12, 0, 6),
        ("Title", 18, 0, 10),
        ("Heading 1", 15, 12, 6),
        ("Heading 2", 13, 9, 5),
        ("Header", 10, 0, 0),
        ("Footer", 10, 0, 0),
    ]:
        style = doc.styles[name]
        heading = name in ("Title", "Heading 1", "Heading 2")
        font(style, size, heading)
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing, fmt.widow_control = 1.1, True
        fmt.keep_with_next = fmt.keep_together = heading
        for b in style.element.xpath("./w:pPr/w:pBdr/w:bottom"):
            b.set(qn("w:val"), "nil")
    head = sec.header.paragraphs[0]
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    head.add_run(DISCLAIMER)
    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot.add_run("Retail Decision Lab      /      Decision Studio      /      Trang ")
    foot._p.append(tag("fldSimple", instr="PAGE"))
    props = doc.core_properties
    props.author = props.last_modified_by = props.comments = ""
    props.title = "Retail Decision Lab – Decision Studio"
    props.subject = "Thẩm định thử nghiệm ngoại tuyến trong ngân hàng bán lẻ"
    return doc


def paragraph(doc, *pieces, keep=False):
    para = doc.add_paragraph()
    previous = para._p.getprevious()
    if previous is not None and previous.tag == qn("w:tbl"):
        para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.keep_with_next = keep
    para.paragraph_format.keep_together = True
    for piece in pieces:
        if isinstance(piece, tuple):
            label, url = piece
            rid = para.part.relate_to(url, RT.HYPERLINK, is_external=True)
            link = tag("hyperlink")
            link.set(qn("r:id"), rid)
            node = tag("r")
            run = Run(node, para)
            run.text = label
            run.underline = True
            font(run, 12, color="174A73")
            link.append(node)
            para._p.append(link)
        else:
            para.add_run(piece)
    return para


def table(doc, headers, data, widths, numeric, label, size=11.5, padding=66):
    if not math.isclose(sum(widths), 6.5):
        raise ValueError(f"Check table dimensions in {label}")
    grid = doc.add_table(rows=0, cols=len(headers))
    grid.alignment = WD_TABLE_ALIGNMENT.CENTER
    grid.autofit = False
    props = grid._tbl.tblPr
    props.append(tag("tblCaption", val=label))
    borders = tag("tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(tag(name, val="single", sz=4, color="D9D9D9"))
    props.append(borders)
    margin = tag("tblCellMar")
    for name in ("top", "bottom", "left", "right"):
        margin.append(tag(name, w=padding if name in ("top", "bottom") else 85, type="dxa"))
    props.append(margin)
    for col, width in zip(grid.columns, widths):
        col.width = Inches(width)
    for i, values in enumerate([headers, *data]):
        if len(values) != len(widths):
            raise ValueError(f"Check column count in {label}")
        row = grid.add_row()
        tr = row._tr.get_or_add_trPr()
        tr.append(tag("cantSplit"))
        if not i:
            tr.append(tag("tblHeader"))
        for j, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(
                tag("shd", fill="17466A" if not i else ("F1F5F8" if i % 2 == 0 else "FFFFFF"))
            )
            para = cell.paragraphs[0]
            fmt = para.paragraph_format
            fmt.space_after = fmt.space_before = Pt(0)
            fmt.line_spacing = 1.0
            fmt.keep_with_next = i < len(data)
            fmt.keep_together = True
            if j in numeric:
                para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = para.add_run(str(value))
            font(run, size, not i, "FFFFFF" if not i else "000000")



TARGET = ROOT / "reports/studio/Decision_Studio.docx"
EXPECTED = {
    "evidence/summary.json": "be4247dd00a91fb9973f30d338c3c7c1dcb909281c4204eb276f53f3a969e434",
    "evidence/paired.csv": "5c0c730f6f777f2589d5d0b1adaabf50ec520e8fe5613d36ad1038fe9afaa55a",
    "evidence/REPORT.md": "b50eaf8f9fa0f5865758f904b95fc85fe6cd789292417b8a0364df0d261f86d4",
    "pilots/retention/summary.json": "05866d1b2e7c66b3b4f6d093febdedd7813e0b165585cbe7fdf0e55235cbbbc4",
    "evidence/round1/failure.json": "998a21c4ab401ff11acc98cdd2c489cd784c691d0d3eeadcecb07d7dfa4f776e",
}
S = read("evidence/summary.json")
PILOT = read("pilots/retention/summary.json")["scenarios"]
FAILED = read("evidence/round1/failure.json")
ORDER = ["portfolio", "retention", "inventory", "queueing", "capital", "coordination"]
with (ROOT / "evidence/paired.csv").open(encoding="utf-8-sig", newline="") as f:
    ROWS = list(csv.DictReader(f))


def require(ok, note):
    if not ok:
        raise ValueError(note)


def sample(key, scene="base"):
    return S["studies"][key]["summary"][scene]


def delta(key, scene="base", against="reference"):
    return sample(key, scene)["paired"][against]


def metrics(key, scene="base", method="candidate"):
    return sample(key, scene)["means"][method]


def runs(key, scene="base"):
    return [r for r in ROWS if r["study"] == key and r["scenario"] == scene]


def close(x, y):
    require(math.isclose(x, y, rel_tol=1e-8, abs_tol=1e-7), (x, y))


def verify_evidence():
    for path, digest in EXPECTED.items():
        content = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(content).hexdigest() == digest, "Recheck narrative for " + path)
    require(S["paired_sha256"] == EXPECTED["evidence/paired.csv"], "CSV does not match")
    require(S["disclaimer"] == DISCLAIMER and S["rows"] == len(ROWS) == 1200, "Evidence")
    plan = read("evidence/confirmation-plan.json")
    old = read("evidence/round1/confirmation-plan.json")
    require(len({s for v in plan.values() for s in v}) == 600, "Overlapping seeds")
    require(FAILED["checked"] == 173 and old["coordination"][86] == 1905665684, "Incident")
    require(set(old["coordination"]).isdisjoint(plan["coordination"]), "Replacement")
    for key in ORDER:
        if key != "coordination":
            require(old[key] == plan[key], "Unexpected change in frozen seeds")
        for scene in ("base", "shift"):
            cases = runs(key, scene)
            a = sample(key, scene)
            require(sorted(int(r["seed"]) for r in cases) == sorted(a["seeds"]) ==
                    sorted(plan[key]) and len(cases) == 100, (key, scene))
            require(a["violations"] == 0 and all(int(r["n"]) == a["n"] and
                    r["code_hash"] == S["studies"][key]["code_hash"] for r in cases), "Audit")
            for method in ("candidate", "reference", "baseline"):
                close(fmean(float(r[method]) for r in cases), metrics(key, scene, method)["score"])
            for method in ("reference", "baseline"):
                ds = [float(r["candidate"]) - float(r[method]) for r in cases]
                if method == "reference":
                    for diff, row in zip(ds, cases):
                        close(diff, float(row["delta"]))
                b = delta(key, scene, method)
                close(fmean(ds), b["mean"])
                close(median(ds), b["median"])
                close(stdev(ds), b["sd"])
                for sign, bound in zip((-1, 1), b["ci95"]):
                    close(fmean(ds) + sign * 1.9842169515 * stdev(ds) / 10, bound)
                w, l = sum(d > 1e-8 for d in ds), sum(d < -1e-8 for d in ds)
                require((w, 100-w-l, l) == (b["wins"], b["ties"], b["losses"]), "Count")
    floor = 0
    for i, k in enumerate(sorted(ORDER, key=lambda k: delta(k)["p_two_sided"])):
        floor = min(1, max(floor, (6-i) * delta(k)["p_two_sided"]))
        require(math.isclose(floor, S["studies"][k]["holm_p"], rel_tol=1e-10), "Holm " + k)


def clean(content):
    """Remove personal properties and volatile ZIP times, also inside workbooks."""
    archive = BytesIO()
    with ZipFile(content) as src, ZipFile(archive, "w", compression=ZIP_DEFLATED) as out:
        for name in src.namelist():
            if name == "docProps/thumbnail.jpeg":
                continue
            blob = src.read(name)
            if name in ("docProps/core.xml", "word/settings.xml", "word/document.xml", "_rels/.rels"):
                root = etree.fromstring(blob)
                for node in list(root.iter()):
                    local = etree.QName(node).localname
                    if local in ("created", "modified", "creator", "lastModifiedBy", "rsids"):
                        node.getparent().remove(node)
                    elif local == "Relationship" and node.get("Type", "").endswith("/thumbnail"):
                        node.getparent().remove(node)
                    else:
                        for key in list(node.attrib):
                            if etree.QName(key).localname.startswith("rsid"):
                                del node.attrib[key]
                blob = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            out.writestr(ZipInfo(name), blob, compress_type=ZIP_DEFLATED)
    return archive.getvalue()


def page(doc, title):
    p = doc.add_heading(title, level=1)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.page_break_before = True


def sub(doc, title):
    doc.add_heading(title, level=2)


def caption(doc, s, lead=False, size=10.5):
    p = paragraph(doc, s, keep=lead)
    p.paragraph_format.space_after = Pt(4)
    font(p.runs[0], size, lead, "17466A" if lead else "3A505F")
    return p


def ci(key, scene="base", digits=2):
    lo, hi = delta(key, scene)["ci95"]
    return f"[{num(lo, digits)} – {num(hi, digits)}]"


def change(key, scene="base", digits=2, against="reference"):
    return num(delta(key, scene, against)["mean"], digits, True)


def tally(key, scene="base"):
    b = delta(key, scene)
    return " / ".join(str(b[k]) for k in ("wins", "ties", "losses"))


def probability(key):
    x = S["studies"][key]["holm_p"]
    return "< 0,001" if x < .001 else num(x, 5 if key == "capital" else 3)



def figures():
    over = [[round(100*metrics("capital", s, m)["over_count"]) for s in ("base","shift")]
            for m in ("baseline", "reference", "candidate")]
    pilot = [[round(PILOT[s]["methods"][m]["total"])
              for s in ("stable", "decline", "reversal")] for m in ("immediate", "lower95")]
    return {
        1: ("Số lần vượt tổng vốn sau quyết định trong 100 lượt",
            "evidence/summary.json / capital / means / over_count × 100",
            ["Cơ sở", "Xác suất dùng tăng 10%"], ["Không đệm cố định", "Đệm 5%", "Nhiều kịch bản"],
            over, 0, 100, 20, "0"),
        2: ("Giá trị ròng kỳ vọng hai đợt, nghìn đồng",
            "pilots/retention/summary.json / methods / total",
            ["Ổn định", "Suy giảm", "Đảo sau thử"], ["Làm ngay", "Thử rồi xét cận 95%"],
            pilot, -20000, 40000, 20000, "0"),
    }


def chart(doc, index, height=2.25):
    title, source, labels, groups, data, ymin, ymax, step, fmt = figures()[index]
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Kịch bản", *groups])
    for i, label in enumerate(labels):
        ws.append([label, *[values[i] for values in data]])
    ws.append([])
    ws.append([title])
    ws.append([source])
    ws.append([DISCLAIMER])
    for row in ws:
        for cell in row:
            cell.font = Font(name=FONT, size=12, bold=cell.row == 1)
            if cell.column > 1 and cell.value is not None and cell.row > 1:
                cell.number_format = fmt
    for k in "ABCD":
        ws.column_dimensions[k].width = 26
    stream = BytesIO()
    wb.save(stream)
    package = doc.part.package
    xlsx = Part(PackURI(f"/word/embeddings/chart{index}.xlsx"),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                clean(stream), package)
    uri = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    ns = (f'xmlns:c="{uri}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
    blank = '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
    style = (f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1100">'
             f'<a:solidFill><a:srgbClr val="203442"/></a:solidFill><a:latin typeface="{FONT}"/>'
             '</a:defRPr></a:pPr><a:endParaRPr lang="vi-VN"/></a:p></c:txPr>')

    def cache(col, seq, numbers=False, header=False):
        kind = "num" if numbers else "str"
        addr = f"Data!{col}$1" if header else f"Data!{col}$2:{col}$" + str(len(labels)+1)
        code = f"<c:formatCode>{fmt}</c:formatCode>" if numbers else ""
        pts = "".join(f'<c:pt idx="{i}"><c:v>{escape(str(x))}</c:v></c:pt>' for i,x in enumerate(seq))
        return (f'<c:{kind}Ref><c:f>{addr}</c:f><c:{kind}Cache>{code}'
                f'<c:ptCount val="{len(seq)}"/>{pts}</c:{kind}Cache></c:{kind}Ref>')

    blocks = []
    for j, key in enumerate(groups):
        col = "$" + "BCD"[j]
        color = ("17466A", "007C75", "B95522")[j]
        blocks.append(f"""<c:ser><c:idx val="{j}"/><c:order val="{j}"/>
        <c:tx>{cache(col, [key], header=True)}</c:tx>
        <c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>
        <a:ln><a:noFill/></a:ln></c:spPr><c:invertIfNegative val="0"/>
        <c:cat>{cache("$A",labels)}</c:cat><c:val>{cache(col,data[j],True)}</c:val></c:ser>""")
    xml = f"""<c:chartSpace {ns}><c:lang val="vi-VN"/><c:roundedCorners val="0"/>
    <c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/><c:barChart>
    <c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>
    {''.join(blocks)}
    <c:dLbls><c:numFmt formatCode="{fmt}" sourceLinked="0"/>{style}<c:dLblPos val="outEnd"/>
    <c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>
    <c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>
    <c:gapWidth val="75"/><c:overlap val="0"/><c:axId val="1"/><c:axId val="2"/></c:barChart>
    <c:catAx><c:axId val="1"/><c:scaling><c:orientation val="minMax"/></c:scaling>
    <c:delete val="0"/><c:axPos val="b"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/>
    <c:tickLblPos val="low"/><c:spPr><a:ln w="10000"><a:solidFill>
    <a:srgbClr val="788A93"/></a:solidFill></a:ln></c:spPr>{style}
    <c:crossAx val="2"/><c:crosses val="autoZero"/><c:auto val="1"/>
    <c:lblAlgn val="ctr"/><c:lblOffset val="80"/></c:catAx>
    <c:valAx><c:axId val="2"/><c:scaling><c:orientation val="minMax"/>
    <c:max val="{ymax}"/><c:min val="{ymin}"/></c:scaling><c:delete val="0"/><c:axPos val="l"/>
    <c:majorGridlines><c:spPr><a:ln w="6000"><a:solidFill>
    <a:srgbClr val="DAE3E7"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>
    <c:numFmt formatCode="0" sourceLinked="0"/><c:majorTickMark val="none"/>
    <c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>{blank}{style}
    <c:crossAx val="1"/><c:crosses val="autoZero"/><c:crossBetween val="between"/>
    <c:majorUnit val="{step}"/></c:valAx>{blank}</c:plotArea><c:legend>
    <c:legendPos val="b"/><c:layout/><c:overlay val="0"/>{style}</c:legend>
    <c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>{blank}
    <c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>"""
    blob = etree.tostring(etree.fromstring(xml.encode()), encoding="UTF-8", xml_declaration=True)
    part = Part(PackURI(f"/word/charts/chart{index}.xml"),
                "application/vnd.openxmlformats-officedocument.drawingml.chart+xml", blob, package)
    require(part.relate_to(xlsx, RT.PACKAGE) == "rId1", "Workbook relationship")
    rid = doc.part.relate_to(part, RT.CHART)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run()._r.append(parse_xml(f"""<w:drawing {ns}
      xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
      xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
      <wp:inline distT="0" distB="0" distL="0" distR="0">
      <wp:extent cx="{Inches(6.45)}" cy="{Inches(height)}"/>
      <wp:docPr id="{index}" name="Biểu đồ {index}" descr={quoteattr(title)}/>
      <a:graphic><a:graphicData uri="{uri}"><c:chart r:id="{rid}"/></a:graphicData>
      </a:graphic></wp:inline></w:drawing>"""))



def intro(doc):
    doc.add_paragraph("Decision Studio", "Title")
    doc.add_heading("Ba phương án đáng thử thêm trên dữ liệu giả lập", level=1)
    paragraph(doc, "Ưu tiên P08 để kiểm tra cách định giá rủi ro. Với P10 và P13, hãy thử lại "
              "khi hỗ trợ mất tác dụng hoặc nhu cầu giảm. Cả ba đều hơn đối chứng chính "
              "ở điều kiện cơ sở, nhưng lợi ích phụ thuộc vào tình huống và cách tính điểm.")
    sub(doc, "Sáu quyết định trong 1.200 lượt mô phỏng")
    caption(doc, "Bảng 1. Phương án mới trừ đối chứng chính, trung bình 100 cặp ở điều kiện cơ sở", True)
    names = ["P08  Danh mục", "P10  Giữ chân", "P13  Tồn quỹ",
             "P09  Xếp ca", "P04  Vốn", "P01 + P07"]
    rows = []
    for k, name in zip(ORDER, names):
        digits = 3 if k in ("coordination", "portfolio") else 2
        rows.append([name, change(k, digits=digits), ci(k, digits=digits), probability(k), tally(k)])
    table(doc, ["Quyết định", "Chênh TB", "Khoảng 95%", "p Holm", "Thắng/hòa/thua"],
          rows, [1.31, 1.03, 1.83, .95, 1.38], {1,2,3,4}, "Chênh lệch cơ sở so với đối chứng chính")
    caption(doc, "Chênh TB là chênh lệch trung bình. "
            "P08 dùng triệu đồng quy đổi mỗi năm, P09 dùng hồ sơ đúng hạn mỗi ngày. "
            "Các hàng khác dùng nghìn đồng mỗi kỳ, với độ dài kỳ ghi tại từng bài.")
    paragraph(doc, "Mỗi cặp so sánh dùng cùng đầu vào cho phương án mới và đối chứng đã chọn trước. "
              "Chênh lệch dương có lợi. P13 đổi dấu chi phí để khoản tiết kiệm hiện dương. "
              "Mỗi hàng có thước đo riêng nên không cộng các kết quả.")
    sub(doc, "Khi nào nên giữ phương án cũ?")
    paragraph(doc, "P09 làm giảm số hồ sơ đúng hạn ở cơ sở, với p sau hiệu chỉnh dưới 0,001. "
              "Trong kịch bản hồ sơ đến sớm, quyền chuyển ca đem lại lợi thế lớn. "
              "Cần tách việc đổi lịch khỏi cách chọn hồ sơ tiếp theo.")
    paragraph(doc, "P04 và bài liên thông P01 + P07 chưa cho thấy lợi thế rõ sau hiệu chỉnh "
              "sáu phép so sánh chính ở mức 5%. Khoảng 95% trong bảng tính riêng từng hàng. "
              "Các phép thử khi điều kiện thay đổi chỉ giúp nhận diện điểm yếu.")
    sub(doc, "Cách đọc báo cáo")
    paragraph(doc, "Trang 2–4 phân tích danh mục, vốn và xếp ca. Trang 5–6 tách giá trị giữ chân "
              "khỏi nguy cơ phản tác dụng. Trang 7–8 xét tồn quỹ và điều phối liên thông.")
    caption(doc, "Nguồn trong kho mã gồm evidence/REPORT.md, evidence/paired.csv và "
            "evidence/summary.json. Cách kiểm chứng ở trang 9, bài tập và địa chỉ học ở trang 10.")


def portfolio(doc):
    page(doc, "P08. Giảm lỗ ở những tình huống xấu nhất")
    k = "portfolio"
    a, b = metrics(k), metrics(k, method="reference")
    paragraph(doc, f"Điểm danh mục tăng trung bình {num(delta(k)['mean'],3)} triệu đồng quy đổi mỗi năm "
              f"dù lợi nhuận sau phí giảm {num(b['profit'] - a['profit'],3)} triệu. "
              "Lợi thế đến từ mức lỗ thấp hơn trong nhóm kịch bản bất lợi. "
              "Vì vậy hội đồng cần xem cả hai chỉ tiêu trước khi chọn cách phân bổ.")
    sub(doc, "CVaR đo điều gì?")
    paragraph(doc, "Sau khi chốt 24 tỷ trọng, bộ chấm sinh 1.200 mức lỗ mới. "
              "CVaR 95% là trung bình 60 mức lỗ lớn nhất trong tập này. "
              "Điểm bằng lợi nhuận sau phí trừ 0,45 lần CVaR. Hệ số 0,45 thể hiện mức "
              "coi trọng rủi ro do nhóm mô phỏng đặt trước.")
    caption(doc, "Bảng 2. Giá trị bình quân trên quỹ 10.000 triệu đồng, đơn vị triệu đồng mỗi năm", True)
    rows = []
    for m, name in zip(("baseline","reference","candidate"),("Chia đều¹","Tối ưu CVaR","Phòng vệ")):
        x = metrics(k,method=m)
        rows.append([name, num(x["fee"],3), num(x["profit"],3), num(x["cvar"],3),
                     num(x["score"],3), num(metrics(k,"shift",m)["score"],3)])
    table(doc, ["Phân bổ", "Phí", "Lãi sau phí", "CVaR", "Điểm gốc", "Điểm sốc"],
          rows, [1.40,.67,1.2,1,1.1,1.13], {1,2,3,4,5}, "Danh mục cơ sở và cú sốc chung")
    caption(doc, "¹ Nếu chia đều vi phạm giới hạn lịch sử, mô hình sửa tỷ trọng ít nhất có thể. "
            "Phí 0,38% tính trên phần vốn dịch chuyển. Chỉ cột cuối dùng kịch bản sốc.")
    paragraph(doc, f"Ở cơ sở, phòng vệ giảm CVaR được {num(b['cvar']-a['cvar'],3)} triệu so với "
              f"đối chứng. Nhân với 0,45, phần phạt giảm {num(b['penalty']-a['penalty'],3)} triệu. "
              "Phép tính dùng lãi đã trừ phí để tránh trừ phí hai lần.")
    sub(doc, "Khi nhiều khoản cùng chịu một cú sốc")
    paragraph(doc, "Đối chứng tối ưu CVaR trực tiếp trên 800 quan sát lịch sử. "
              "Phương án mới ước lượng nhân tố chung rồi xét hai mức phụ thuộc. "
              "Nó chọn tỷ trọng tối đa hóa lợi thế so với chia đều ở mức bất lợi hơn.")
    paragraph(doc, f"Khi hệ số phương sai chung tăng từ 0,60 lên 0,90, điểm phòng vệ cao hơn "
              f"đối chứng {num(delta(k,'shift')['mean'],3)} nhưng chỉ hơn chia đều "
              f"{num(delta(k,'shift','baseline')['mean'],3)} triệu. "
              "Cần giữ cả hai mốc so sánh để biết mô hình phức tạp thêm mang lại bao nhiêu.")
    sub(doc, "Bài kiểm tra cho người thẩm định")
    penalty = (b["profit"]-a["profit"])/(b["cvar"]-a["cvar"])
    paragraph(doc, f"Nếu giữ nguyên tỷ trọng, hai điểm trung bình ở cơ sở bằng nhau khi hệ số "
              f"phạt xấp xỉ {num(penalty,3)}. Lấy phần lãi giảm chia cho phần CVaR giảm để kiểm tra. "
              "Mốc này có thể đổi nếu giải lại bài toán theo hệ số mới.")
    caption(doc, "Tra cứu studies/portfolio/PROTOCOL.md và trường portfolio trong evidence/summary.json.")


def capital(doc):
    k = "capital"
    page(doc, "P04. Dự phòng bao nhiêu vốn là đủ?")
    paragraph(doc, f"Trên {num(sample(k)['n'],0)} hồ sơ, chính sách nhiều kịch bản hơn phương án "
              f"giữ đệm 5% ở {delta(k)['wins']}/100 lần. Lợi thế trung bình "
              f"{change(k, digits=3)} nghìn đồng trong 12 tháng vẫn chưa đủ để đề nghị bỏ mức đệm.")
    paragraph(doc, "Mô hình so sánh giữ nguyên, tăng hạn mức hoặc chuyển xem xét. "
              "Điểm trừ 2% vốn chờ khỏi thu ròng sau tổn thất kỳ vọng, rồi trừ phần lớn hơn "
              "giữa mức vượt trần tổng và tổng mức vượt từng vùng. Kế hoạch đúng giới hạn "
              "vẫn có thể thiếu vốn sau biến động.")
    caption(doc, "Hình 1. Số lượt vượt trần vốn tổng sau khi chốt kế hoạch, trên 100 lượt", True)
    chart(doc, 1, 2.5)
    caption(doc, "Nguồn từ evidence/summary.json, mục capital, chỉ số over_count. "
            "Cú sốc nhân xác suất sử dụng vốn với 1,10 và giới hạn kết quả ở 1.")
    paragraph(doc, "Đệm 5% giữ vốn ở cấp tổng và từng vùng. Khi xác suất sử dụng tăng, "
              "phương án nhiều kịch bản vượt trần tổng ở 46 lượt, nhiều hơn sáu lượt so với "
              "đệm cố định. Số lần vượt và số tiền vượt đo hai rủi ro khác nhau.")
    sub(doc, "Vì sao khoảng 95% trên 0 vẫn chưa đủ?")
    paragraph(doc, f"Khoảng riêng của P04 là {ci(k, digits=3)} nghìn đồng, với p hai phía "
              f"{num(delta(k)['p_two_sided'],5)}. Khi xét cả sáu phép chính, Holm nâng p lên "
              f"{probability(k)}, cao hơn ngưỡng 0,05. Hai phép đánh giá có phạm vi sai số khác nhau.")
    paragraph(doc, f"Khi xác suất sử dụng tăng, phương án mới thắng {delta(k,'shift')['wins']} lần "
              f"nhưng chênh lệch trung bình còn {change(k,'shift')} nghìn đồng. "
              "Các lần thua lớn có thể lấn át nhiều lần thắng nhỏ. "
              "Nên kiểm tra mức vượt theo vùng trước khi thay giả định phạt.")
    caption(doc, "Cách chấm và ví dụ hai vùng trong studies/capital/PROTOCOL.md.")



def queue(doc):
    k = "queueing"
    page(doc, "P09. Khi nào đổi giờ vào ca có ích?")
    paragraph(doc, f"Ngày thường, phương án mới giảm {num(-delta(k)['mean'])} hồ sơ đúng hạn "
              f"mỗi ngày, khoảng 95% của chênh lệch là {ci(k)}. Mức giảm có ý nghĩa thống kê "
              "sau hiệu chỉnh Holm trong mô phỏng. Không nên thay lịch mặc định chỉ vì kết quả tốt "
              "khi hồ sơ đến sớm.")
    sub(doc, "Hai quyết định của trưởng ca")
    paragraph(doc, "Mỗi ngày có 750 hồ sơ và 68 người, mỗi người làm 360 phút. "
              "Ở phút 30, trưởng ca dùng số hồ sơ đã đến để quyết định chuyển tối đa sáu tổ "
              "bốn người từ giờ vào ca ở phút 240 sang phút 60. Tổ đến sớm cũng rời sớm.")
    paragraph(doc, "Khi một người rảnh, quy tắc EDF chọn hồ sơ có hạn gần nhất. "
              "Quy tắc mới ưu tiên hồ sơ đã chờ cộng dồn ít nhất 90 phút, sau đó chọn việc "
              "còn kịp hạn. Mục tiêu là tránh để một số hồ sơ chờ quá lâu.")
    caption(doc, "Bảng 3. Kết quả mỗi ngày khi chỉ thay lịch hoặc thay cả cách chọn việc", True)
    rows = []
    for m, name in [("reference","Lịch cũ và EDF"), ("adaptive_edf","Đổi ca và EDF"),
                    ("candidate","Đổi ca và ưu tiên chờ")]:
        b, s = metrics(k, method=m), metrics(k, "shift", m)
        rows.append([name, num(b["score"]), num(s["score"]), num(s["moved_staff"]),
                     num(s["long_wait_count"])])
    table(doc, ["Phương án", "Đúng hạn\nngày thường", "Đúng hạn\nđến sớm",
                "Đổi ca¹\n(người)", "Chờ lâu¹\n(hồ sơ)"],
          rows,[2.03,1.26,1.12,.99,1.1],{1,2,3,4},"Hiệu quả tách lịch khỏi quy tắc phục vụ")
    caption(doc, "¹ Hai cột cuối dành cho ngày đến sớm. Chờ lâu nghĩa là trên 120 phút. "
            "Giờ đến dịch sớm hai giờ và chặn ở giờ đầu ngày, hạn được tính lại.")
    sub(doc, "Tác dụng của từng thay đổi")
    a, b = metrics(k,"shift","adaptive_edf"), metrics(k,"shift")
    paragraph(doc, f"Khi hồ sơ đến sớm, giữ EDF và đổi ca giúp thêm "
              f"{num(a['score']-metrics(k,'shift','reference')['score'])} hồ sơ đúng hạn. "
              f"Đổi tiếp quy tắc ưu tiên làm mất {num(a['score']-b['score'])} hồ sơ đúng hạn "
              f"nhưng giảm số chờ lâu từ {num(a['long_wait_count'])} xuống {num(b['long_wait_count'],0)}.")
    paragraph(doc, "Ngày thường không có ai chuyển ca. Tỷ lệ đúng hạn của việc dài giảm từ "
              f"{num(metrics(k,method='reference')['long_jobs_on_time_pct'])}% xuống "
              f"{num(metrics(k)['long_jobs_on_time_pct'])}%. Cần kiểm tra cả nhóm này và chi phí "
              "báo đổi ca gấp trước khi đánh giá lợi ích.")
    sub(doc, "Thử một quy tắc đơn giản hơn")
    t = metrics(k,"shift","trigger")
    paragraph(doc, f"Nếu số hồ sơ đến trước phút 30 ít nhất gấp đôi dự báo, chuyển 20 người và "
              f"giữ EDF. Trong kịch bản đến sớm, cách này đạt {num(t['score'])} hồ sơ đúng hạn, "
              f"nhưng còn {num(t['long_wait_count'])} hồ sơ chờ lâu mỗi ngày.")
    caption(doc, "Tra cứu studies/queueing/PROTOCOL.md và mục queueing trong evidence/summary.json.")


def retention(doc):
    k = "retention"
    page(doc, "P10. Ai sẽ có lợi từ hỗ trợ?")
    paragraph(doc, "Người dễ rời bỏ có thể vẫn rời đi dù nhận hỗ trợ. Mô hình so xác suất "
              "duy trì hoạt động ở cả ngày 60 và 90 khi được hướng dẫn, được hẹn hỗ trợ "
              "hoặc không can thiệp. Mỗi lượt có 5.000 hồ sơ và tối đa 650 liên hệ.")
    sub(doc, "Ước lượng bền vững kép (DR)")
    paragraph(doc, "Thử nghiệm lịch sử phân ngẫu nhiên 7.200 hồ sơ vào ba nhánh. "
              "Mỗi lần, mô hình học trên bốn phần và dự báo phần thứ năm. "
              "Với nhánh đã quan sát, lấy dự báo cộng ba lần sai số giữa nhãn và dự báo. "
              "Hệ số ba là nghịch đảo xác suất vào nhánh. Hai nhánh còn lại giữ dự báo.")
    paragraph(doc, "Mô hình hồi quy tiếp trên các điểm đã hiệu chỉnh, rồi chọn những hỗ trợ có "
              "lãi dự kiến cao nhất sau phí. Đây là cách kết hợp dự báo với xác suất phân nhánh. "
              "Nó vẫn phụ thuộc vào việc tác động lịch sử còn phù hợp với đợt mới.")
    caption(doc, "Bảng 4. Lãi tăng thêm kỳ vọng sau phí, nghìn đồng trong 90 ngày", True)
    rows = []
    for m, name in [("baseline","Xếp nguy cơ rời bỏ"), ("reference","Ba hồi quy gốc"),
                    ("candidate","Hiệu chỉnh DR")]:
        b, s = metrics(k, method=m), metrics(k, "shift", m)
        rows.append([name, num(b["forecast"]), num(b["score"]), num(s["score"]), num(s["harmful"])])
    table(doc,["Phương án","Dự báo","Cơ sở","Suy giảm","Bất lợi¹"],rows,
          [1.94,1.2,1.12,1.24,1],{1,2,3,4},"Giữ chân và nguy cơ phản tác dụng")
    caption(doc, "¹ Số liên hệ trung bình làm giảm xác suất duy trì khi tác động suy yếu. "
            "Bộ chấm dùng xác suất ẩn của mô phỏng. Mô hình chỉ nhận dữ liệu trước quyết định.")
    sub(doc, "Khi hỗ trợ đảo chiều")
    losses = sum(float(r["candidate"])<0 for r in runs(k,"shift"))
    paragraph(doc, f"Ở cơ sở, phương án mới hơn đối chứng {num(delta(k)['mean'])} nghìn đồng. "
              "Khi logarit của tỷ số giữa xác suất duy trì và xác suất rời bỏ giảm 0,8 ở hai nhánh hỗ trợ, "
              f"phương án mới lỗ {losses}/100 lượt. Chênh so với đối chứng có khoảng 95% "
              f"{ci(k,'shift')} nghìn đồng. Cần đối chiếu cả lựa chọn không hỗ trợ, có giá trị 0.")
    paragraph(doc, f"So với không hỗ trợ, số hồ sơ duy trì hoạt động tăng thêm kỳ vọng đổi từ "
              f"{num(metrics(k)['expected_sustained_gain'],2,True)} ở cơ sở sang "
              f"{num(metrics(k,'shift')['expected_sustained_gain'])} khi suy giảm. Số liên hệ "
              f"bất lợi tăng từ {num(metrics(k)['harmful'])} lên {num(metrics(k,'shift')['harmful'])}.")
    paragraph(doc, "Lợi thế ở cơ sở có thể đến từ nhiều thay đổi cùng lúc. "
              "Trên tập phát triển riêng, hồi quy gốc dùng đủ nhãn còn hơn DR trung bình "
              "41,62 nghìn đồng. Cần so lại với cùng số nhãn trước khi quy lợi ích cho DR.")
    caption(doc, "Tra cứu studies/retention/README.md và mục retention trong evidence/summary.json.")


def pilot(doc):
    page(doc, "P10 mở rộng. Thử nhỏ có tránh được lỗ?")
    paragraph(doc, "Nghiên cứu khám phá RDL-29 dùng 30 hạt phát triển riêng, chưa có xác nhận "
              "độc lập và nằm ngoài 1.200 lượt ở trang 1. Thử nhỏ đã phát hiện suy giảm kéo dài, "
              "nhưng vẫn dẫn đến lỗ khi tác động đảo chiều ngay sau thử.")
    sub(doc, "Chỉ xem kết quả một lần")
    paragraph(doc, "Trong 2.000 hồ sơ giả lập, chọn tối đa 260 hồ sơ theo chính sách đã chốt. "
              "Ghép cặp theo độ quen kênh số và loại hỗ trợ rồi phân ngẫu nhiên trong cặp. "
              "Đến ngày 95, chỉ mở rộng khi cận dưới một phía 95% xấp xỉ của lãi ròng lớn hơn 0. "
              "Đợt kế tiếp có 10.000 hồ sơ khác, tối đa 1.300 liên hệ.")
    caption(doc, "Hình 2. Lãi ròng kỳ vọng gộp hai đợt, nghìn đồng. Không hỗ trợ có giá trị 0.", True)
    chart(doc, 2, 2.55)
    caption(doc, "Nguồn từ pilots/retention/summary.json, trung bình trên 30 hạt. Cả hai cách "
            "đều trừ phí liên hệ. Phương án thử còn chịu phí tổ chức 250 nghìn đồng mỗi lượt.")
    sub(doc, "Khi tín hiệu cũ không còn đúng")
    decline = PILOT["decline"]["methods"]["lower95"]
    flip = PILOT["reversal"]["methods"]["lower95"]
    paragraph(doc, "Nếu tác động đã giảm từ đầu, quy tắc dừng mở rộng cả 30 lần. "
              f"Riêng đợt thử vẫn lỗ {num(-decline['pilot']['score'])} nghìn đồng và có trung bình "
              f"{num(decline['pilot']['harmful'])} liên hệ làm giảm xác suất duy trì hoạt động.")
    paragraph(doc, "Khi tác động chỉ đảo sau thử, tín hiệu ban đầu giống hệt lúc ổn định. "
              f"Đợt sau được mở {flip['any_open']}/30 lần, cả {flip['opened_negative']} lần đều lỗ. "
              "Cận thống kê của đợt trước không dự báo được thay đổi đột ngột giữa hai đợt.")
    g = PILOT["uneven"]["methods"]["lower95"]["later"]["groups"][0]
    paragraph(doc, "Nếu chỉ nhóm ít quen kênh số gặp bất lợi, quy tắc chung vẫn mở rộng. "
              f"Gộp 30 lượt ở đợt sau, {num(g['harmful'],0)}/{num(g['contacts'],0)} liên hệ "
              "trong nhóm này làm giảm xác suất duy trì. Phải xem riêng kết quả từng nhóm.")
    caption(doc, "Bảng đủ bốn tình huống, gồm tác động khác nhau theo nhóm, ở pilots/retention/README.md.")



def inventory(doc):
    k = "inventory"
    page(doc, "P13. Tiết kiệm hôm nay, dư quỹ khi cầu giảm")
    paragraph(doc, "Lịch bổ sung quỹ cho 180 máy được chốt trong 14 ngày, tối đa 604 chuyến. "
              "Mô hình dùng 42 ngày lịch sử có dữ liệu thiếu và dựng 128 đường nhu cầu. "
              "Đối chứng chính cộng hai bó vào mức dự báo, có giới hạn theo sức chứa.")
    sub(doc, "Tiền tiết kiệm đến từ đâu?")
    names = [("transport_k","Vận chuyển"), ("holding_k","Giữ quỹ"), ("shortage_cost_k","Thiếu khi rút"),
             ("terminal_cost_k","Hụt mục tiêu cuối kỳ"), ("score","Tổng chi phí")]
    rows = []
    for field, desc in names:
        sign = -1 if field == "score" else 1
        values = [sign * metrics(k, s, m)[field] for s in ("base","shift") for m in ("reference","candidate")]
        rows.append([desc, *[num(x) for x in values]])
    caption(doc, "Bảng 5. Chi phí bình quân của 14 ngày, nghìn đồng. Chi phí thấp hơn có lợi.", True)
    table(doc, ["Khoản chi", "Đối chứng\ncơ sở", "Lịch mới\ncơ sở", "Đối chứng\ncầu giảm", "Lịch mới\ncầu giảm"],
          rows,[1.9,1.15,1.15,1.15,1.15],{1,2,3,4},"Bốn thành phần chi phí tồn quỹ")
    caption(doc, "Nguồn từ evidence/summary.json, mục inventory. Mức cầu giảm đặt cường độ "
            "sinh nhu cầu bằng 60% mức gốc. Số bó rút thực tế vẫn biến động.")
    b, s = metrics(k), metrics(k,method="reference")
    paragraph(doc, f"Ở cơ sở, phí giữ tăng {num(b['holding_k'] - s['holding_k'])} nghìn đồng, "
              f"nhưng số bó thiếu khi rút giảm từ {num(s['shortage_bundles'])} còn "
              f"{num(b['shortage_bundles'])}. Phí vận chuyển không đổi. Tổng chi phí giảm "
              f"{num(delta(k)['mean'])} nghìn đồng, với {delta(k)['wins']}/100 lần tiết kiệm.")
    paragraph(doc, "Mỗi chuyến tốn 25 nghìn đồng. Giữ một bó thêm một ngày tốn 1 nghìn, "
              "còn thiếu một bó khi rút bị phạt 12 nghìn. Hụt mục tiêu cuối kỳ cũng bị phạt "
              "12 nghìn mỗi bó và được ghi riêng để tránh đếm trùng số bó thiếu khi rút.")
    sub(doc, "Giữ nguyên lịch khi nhu cầu đổi")
    paragraph(doc, f"Khi cầu giảm, lịch mới đắt hơn đối chứng {num(-delta(k,'shift')['mean'])} "
              f"nghìn đồng và thua {delta(k,'shift')['losses']}/100 lần. Giảm thiếu hụt không còn "
              "bù được phí giữ thêm. Trong cùng tình huống, lịch dự báo gốc chỉ tốn "
              f"{num(-metrics(k,'shift','baseline')['score'])} nghìn đồng.")
    paragraph(doc, "Lần thử tiếp theo nên thêm nhiều mức giảm cầu, giữ riêng ngày thiếu dữ liệu "
              "và thử chi phí giữ quỹ cao hơn. Theo dõi số bó thiếu cùng với tổng chi phí để "
              "phát hiện phương án giảm chi nhờ giảm phục vụ.")
    caption(doc, "Quy tắc phí và cách tách lịch sử khỏi tương lai ở studies/inventory/PROTOCOL.md.")


def coordination(doc):
    k = "coordination"
    page(doc, "P01 + P07. Ghép đề xuất với người xử lý")
    paragraph(doc, "Trên 1.000 hồ sơ, mỗi khách có thể xuất hiện trong danh sách gói phí, "
              "tiền gửi hoặc yêu cầu xem xét hạn mức. Bộ điều phối chọn kênh và người phù hợp "
              "trong quỹ thời gian. Với hạn mức, hệ thống chỉ chuyển yêu cầu xem xét.")
    sub(doc, "Lợi thế phụ thuộc vào mốc so sánh")
    paragraph(doc, "Cách đơn giản sửa các danh sách bộ phận sau khi loại trùng. Đối chứng chính "
              "chọn lịch có dự báo tốt hơn giữa cách này và ba vòng phản hồi. Phương án mới "
              "giải bài toán quy hoạch nguyên, giữ đối chứng làm phương án dự phòng.")
    rows = []
    for m, name in [("baseline","Sửa danh sách"),("reference","Đối chứng chính"),("candidate","Tối ưu liên thông")]:
        b, s = metrics(k,method=m), metrics(k,"shift",m)
        rows.append([name, num(b["forecast"]), num(b["score"]), num(s["score"]), num(s["calls"])])
    caption(doc, "Bảng 6. Thu ròng trong 30 ngày, nghìn đồng. Cột cuối đếm cuộc gọi.", True)
    table(doc, ["Điều phối", "Dự báo\n40 người", "Kết quả\n40 người", "Kết quả\n4 người", "Cuộc gọi\n4 người"],
          rows,[1.93,1.2,1.19,1.13,1.05],{1,2,3,4},"Thu ròng và công suất liên thông")
    caption(doc, "Bộ điều phối biết danh sách trực trước quyết định. Mức 4 người là phép thử "
            "cực đoan đã chốt thay mức 12 người trong giai đoạn phát triển.")
    paragraph(doc, f"Với 40 người, tối ưu liên thông hơn cách đơn giản "
              f"{num(delta(k,against='baseline')['mean'],3)} nghìn đồng, nhưng chỉ hơn đối chứng "
              f"chính {num(delta(k)['mean'],3)} nghìn đồng. Với p Holm {probability(k)}, "
              "chưa đủ bằng chứng để thay cách điều phối hiện có.")
    paragraph(doc, f"Khi thiếu người, lịch mới dùng trung bình {num(metrics(k,'shift')['minutes'])} "
              f"phút so với {num(metrics(k,'shift','reference')['minutes'])} phút ở đối chứng. "
              "Cả hai đều không có xung đột. Ít cuộc gọi hơn không nhất thiết tốn ít phút hơn.")
    sub(doc, "Xem lại lần thua lớn nhất ở cơ sở")
    row = min(runs(k), key=lambda r: float(r["delta"]))
    paragraph(doc, f"Ở hạt {row['seed']}, phương án mới đạt {num(float(row['candidate']),4)}, "
              f"đối chứng đạt {num(float(row['reference']),4)} nghìn đồng. Chênh lệch "
              f"{num(float(row['delta']),4)} cho thấy tăng dự báo không bảo đảm tăng thu sau biến động.")
    paragraph(doc, f"Khi chỉ có bốn người, lợi thế trung bình là {change(k,'shift',3)} nghìn đồng, "
              f"khoảng 95% {ci(k,'shift',3)}. Đây là phân tích phụ. Cần thử thêm các mức tải trung gian "
              "trước khi cân nhắc chi phí điều phối.")
    caption(doc, "Tra cứu hàng coordination, base trong evidence/paired.csv và studies/coordination/PROTOCOL.md.")


def methods(doc):
    page(doc, "Cách kiểm chứng và biên bản dừng ở cặp 87")
    paragraph(doc, "Sáu bài có 600 hạt ngẫu nhiên riêng. Mỗi hạt sinh hai lượt tương ứng với "
              "điều kiện cơ sở và điều kiện thay đổi. Hai lượt cùng hạt có liên hệ, nên không "
              "được tính thành hai mẫu độc lập. Cả 1.200 bản ghi giữ lại đều qua kiểm tra "
              "ràng buộc khi lập kế hoạch.")
    sub(doc, "Từ từng cặp đến một kết luận")
    paragraph(doc, "Với mỗi hạt, lấy điểm mới trừ điểm đối chứng chính. Giá trị tuyệt đối không "
              "quá 10⁻⁸ được tính là hòa. Lấy trung bình 100 chênh lệch, rồi cộng và trừ "
              "1,984 lần độ lệch chuẩn mẫu chia cho 10 để có khoảng t 95% riêng cho từng bài.")
    paragraph(doc, "Holm xếp sáu giá trị p hai phía ở cơ sở từ nhỏ đến lớn, lần lượt nhân với 6, "
              "5, 4, 3, 2, 1, giữ mức cao nhất đã gặp và chặn tại 1. Kết quả giới hạn nguy cơ "
              "kết luận sai ít nhất một lần trong nhóm phép thử theo giả định thống kê.")
    sub(doc, "Vì sao phải loại cả đợt liên thông đầu tiên?")
    table(doc, ["Mốc kiểm", "Phát hiện và cách xử lý"], [
        ("Dừng ở cặp 87", "Ở hạt 1905665684 khi thiếu người, HiGHS báo trạng thái 0. "
         "Cận trên trừ điểm dự báo là 7,0132 × 10⁻⁷, vượt dung sai 10⁻⁷. Bộ kiểm dừng với mã 1."),
        ("Tái hiện", "Đặt thêm mip_abs_gap=0 bên cạnh mip_rel_gap=0. Cận và dự báo trùng nhau, "
         "toàn bộ lựa chọn giữ nguyên. Bộ kiểm giữ nguyên dung sai."),
        ("Thay cả tập", f"Loại {FAILED['checked']} lượt liên thông dở dang. Chốt 100 hạt mới "
         "tách rời rồi chạy đủ 200 lượt. Giữ 1.000 lượt của năm bài còn lại.")],
          [1.37,5.13],set(),"Biên bản kiểm tra vòng đầu")
    paragraph(doc, "Bằng chứng dừng được lưu riêng. Ca lỗi đã trở thành kiểm thử hồi quy "
              "trong studies/coordination/test_coordination.py. Kế hoạch thay thế được ghi "
              "trước khi mở tập mới để tránh chọn riêng những lượt có lợi.")
    caption(doc, "Đối chiếu evidence/round1/README.md, evidence/round1/failure.json và studies/plan-v2.sha256.")
    sub(doc, "Giới hạn của việc kiểm")
    paragraph(doc, "Bộ kiểm đọc quyết định, tính lại điểm và rà ràng buộc độc lập với bộ giải. "
              "Kết quả chỉ xác nhận tính nhất quán trong thế giới giả lập. Chất lượng dữ liệu, "
              "giá trị thực tế và khả năng vận hành cần những phép đo riêng.")
    caption(doc, "Quy ước tại studies/CONTRACT.md. Môi trường chấm dùng Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3.")


def training(doc):
    page(doc, "Đề xuất vòng thử tiếp theo và hướng dẫn học")
    paragraph(doc, "Đề xuất một vòng thử ngoại tuyến trên dữ liệu giả lập mới. Mục tiêu là tìm "
              "giới hạn của từng quyết định, chưa nối hệ thống giao dịch, chuyển tiền, phê duyệt "
              "hạn mức hoặc liên hệ người thật.")
    sub(doc, "Phạm vi đề nghị hội đồng xem xét")
    table(doc, ["Phụ trách", "Việc cần thử", "Điều kiện để xem xét tiếp"], [
        ("Rủi ro\nP08, P04", "Thay mức phạt rủi ro, phí giao dịch và mức sử dụng vốn.",
         "Đối chiếu lợi nhuận, CVaR và số lần vượt vốn từng vùng."),
        ("Sản phẩm\nP10", "So DR với hồi quy cùng số nhãn. Tách nhóm ít quen kênh số.",
         "Giữ mốc không hỗ trợ. Báo riêng phản tác dụng và chi phí thử."),
        ("Vận hành\nP09, P13", "Thử giờ đến, nhu cầu và chi phí đổi ca ở nhiều mức.",
         "Đo việc dài, chờ quá 120 phút và thiếu quỹ cùng chỉ tiêu chính."),
        ("Kỹ thuật\nP01 + P07", "Tăng dần số chuyên viên từ mức thiếu người. Lưu nhật ký chọn kênh.",
         "Không trùng hồ sơ, không vượt giờ và tái hiện được ca lỗi 87.")],
          [1.24,2.51,2.75],set(),"Các thử nghiệm tiếp theo và điều kiện xem xét")
    paragraph(doc, "Trước khi chạy, chốt đối chứng, mức cải thiện đáng quan tâm và tiêu chí dừng. "
              "Nếu phát hiện dùng dữ liệu tương lai, sai chi phí hoặc vi phạm ràng buộc cứng, "
              "dừng và lưu bản ghi để tái hiện. Mọi thay đổi sau khi xem kết quả cần tập mới.")
    sub(doc, "Bài tập tái lập từ thư mục gốc")
    paragraph(doc, "Mở evidence/paired.csv, lọc queueing và base. Tính trung bình cột delta, "
              "đếm số lần thắng, hòa, thua rồi đối chiếu trang 1. Thử thay reference bằng baseline "
              "và giải thích vì sao đổi mốc so sánh có thể làm đổi dấu kết luận.")
    paragraph(doc, "Trong môi trường đã cài theo requirements.lock, dùng lệnh sau để kiểm bảng.")
    caption(doc, "python -m workbench.publication verify", True, 11.5)
    paragraph(doc, "Nếu có gói quyết định cùng phiên bản, dùng lệnh kiểm từng bản ghi.")
    caption(doc, "python -m workbench.publication verify --archive decisions-1200.zip", True, 11.5)
    sub(doc, "Địa chỉ học và tra cứu")
    paragraph(doc, ("github.com/GauDenAQ/retail-decision-lab", GITHUB),
              " chứa mã nguồn dự án. Bắt đầu từ README.md và giao thức từng bài trong thư mục studies.")
    paragraph(doc, "Địa chỉ dự kiến của ", ("Decision Studio", SITE+"studio/"), " trên web")
    caption(doc, SITE+"studio/")


def main():
    verify_evidence()
    doc = template()
    for section in (intro, portfolio, capital, queue, retention, pilot, inventory,
                    coordination, methods, training):
        section(doc)
    stream = BytesIO()
    doc.save(stream)
    blob = clean(stream)
    reopened = Document(BytesIO(blob))
    require(len(reopened.inline_shapes) == 2 and len(reopened.tables) == 8, "Missing content")
    TARGET.write_bytes(blob)
    print(f"{TARGET.name} {len(blob)} bytes {hashlib.sha256(blob).hexdigest()}")


if __name__ == "__main__":
    main()

