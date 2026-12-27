"""Word layout shared with the preceding Studio edition. No dependency on the old report."""

from docx.oxml import parse_xml
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from xml.sax.saxutils import escape, quoteattr
import json
import math
from pathlib import Path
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
        ("Normal", 12, 0, 7),
        ("Title", 19, 0, 11),
        ("Heading 1", 16, 12, 8),
        ("Heading 2", 13, 11, 6),
        ("Header", 10, 0, 0),
        ("Footer", 10, 0, 0),
    ]:
        style = doc.styles[name]
        heading = name in ("Title", "Heading 1", "Heading 2")
        font(style, size, heading, "17466A" if name == "Heading 2" else "000000")
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing, fmt.widow_control = 1.13 if name == "Normal" else 1.1, True
        fmt.keep_with_next = fmt.keep_together = heading
        for b in style.element.xpath("./w:pPr/w:pBdr/w:bottom"):
            b.set(qn("w:val"), "nil")
    head = sec.header.paragraphs[0]
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    head.add_run(DISCLAIMER)
    font(head.runs[0],10,color="3A505F")
    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot.add_run("Retail Decision Lab      /      Điều phối lại 2.2      /      Trang ")
    foot._p.append(tag("fldSimple", instr="PAGE"))
    foot.add_run(" / ")
    foot._p.append(tag("fldSimple", instr="NUMPAGES"))
    props = doc.core_properties
    props.author = props.last_modified_by = props.comments = ""
    props.title = "Điều phối lại trước khi thực hiện"
    props.subject = "Kết quả mô phỏng, đối soát lịch và bài thực hành"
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
            font(run, 12, color="164F7F")
            link.append(node)
            para._p.append(link)
        else:
            para.add_run(piece)
    return para


def table(doc, headers, data, widths, numeric, label, size=11.5, padding=96):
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
            fmt.keep_with_next = (i == 0)
            fmt.keep_together = True
            if j in numeric:
                para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = para.add_run(str(value))
            font(run, size, not i, "FFFFFF" if not i else "000000")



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



def require(ok, message):
    if not ok:
        raise ValueError(message)


def chart(doc, figures, index, height=2.25):
    title, source, labels, groups, data, ymin, ymax, step, fmt = figures()[index]
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Tình huống" if index == 1 else "Phí so với giả định", *groups])
    for i, label in enumerate(labels):
        ws.append([label, *[values[i] for values in data]])
    ws.append([])
    ws.append([title])
    ws.append([source])
    ws.append([DISCLAIMER])
    for row in ws:
        for cell in row:
            cell.font = Font(name=FONT, size=12, bold=cell.row == 1)
            if cell.row == 1:
                cell.alignment = Alignment(horizontal="center")
            if cell.column > 1 and cell.value is not None and cell.row > 1:
                cell.number_format = fmt
    for k in "ABCD":
        ws.column_dimensions[k].width = 34
    for rr in range(len(labels)+3, len(labels)+6):
        ws.merge_cells(f"A{rr}:D{rr}")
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
    legend = (f'<c:legend><c:legendPos val="b"/><c:layout/><c:overlay val="0"/>{style}</c:legend>'
              if len(groups)>1 else "")
    xml = f"""<c:chartSpace {ns}><c:lang val="vi-VN"/><c:roundedCorners val="0"/>
    <c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/><c:barChart>
    <c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>
    {''.join(blocks)}
    <c:dLbls><c:numFmt formatCode="0" sourceLinked="0"/>{style}<c:dLblPos val="outEnd"/>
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
    <c:majorUnit val="{step}"/></c:valAx>{blank}</c:plotArea>{legend}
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
