"""Read the actual deliverable, the archived inputs and, optionally, its Word render."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile

from docx import Document
from lxml import etree as ET
from openpyxl import load_workbook


from build import TARGET, TITLES, figures, compose, LAB, DESK
from evidence import verify
from layout import DISCLAIMER, num, require, ROOT

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
def check_package(blob):
    with ZipFile(BytesIO(blob)) as z:
        require(z.testzip() is None, "ZIP checksum")
        for name in z.namelist():
            if name.endswith((".xml", ".rels")):
                part = ET.fromstring(z.read(name))
                for n in part.iter():
                    if ET.QName(n).localname in ("creator", "lastModifiedBy", "Company", "Manager"):
                        require(not n.text, "Unexpected identity")
                    if n.get("TargetMode") == "External":
                        require(n.get("Type","").endswith("/hyperlink") and
                                n.get("Target") in (LAB,DESK), "External data dependency")
                require(b"file:///" not in z.read(name) and b"\\Users\\" not in z.read(name),
                        "Local path")
            require("comments" not in name.lower() and "vba" not in name.lower(), "Extraneous content")


def charts(blob):
    with ZipFile(BytesIO(blob)) as z:
        for i, (title, source, labels, groups, values, *_) in figures().items():
            xlsx = z.read(f"word/embeddings/chart{i}.xlsx")
            check_package(xlsx)
            book = load_workbook(BytesIO(xlsx), read_only=True)
            ws = book["Data"]
            xml = ET.fromstring(z.read(f"word/charts/chart{i}.xml"))
            rel = ET.fromstring(z.read(f"word/charts/_rels/chart{i}.xml.rels"))[0]
            require(rel.get("Id") == "rId1" and rel.get("Target") == f"../embeddings/chart{i}.xlsx",
                    "Embedded workbook relationship")
            require(xml.find(C+"externalData").get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") == "rId1",
                "Unlinked chart data")
            require(xml.find(C+"roundedCorners").get("val") == "0", "Corners")
            for node in (xml, xml.find(".//"+C+"plotArea")):
                require(node.find(C+"spPr/"+A+"ln/"+A+"noFill") is not None, "Border")
            series = xml.findall(".//"+C+"ser")
            require(len(series) == len(values), "Wrong series count")
            for j, ser in enumerate(series):
                col = "$" + "BCD"[j]
                for tag, expected in (("tx", [groups[j]]), ("cat", labels), ("val", values[j])):
                    node = ser.find(C+tag)
                    ref = node.find(".//"+C+"f").text
                    target = col if tag != "cat" else "$A"
                    address = target+"$1" if tag == "tx" else (
                        target+"$2:"+target+"$"+str(len(labels)+1))
                    require(ref == "Data!" + address, ref)
                    cells = [ws.cell(row=1 if tag == "tx" else m+2,
                                     column=1 if tag == "cat" else j+2).value
                             for m in range(len(expected))]
                    cached = [n.text for n in node.findall(".//"+C+"v")]
                    if tag == "val":
                        cached = [float(x) for x in cached]
                    require(cells == expected == cached, (i, ref, cells, cached, expected))
            first = len(labels) + 3
            require([ws.cell(row=r,column=1).value for r in range(first,first+3)] ==
                    [title, source, DISCLAIMER], "Embedded source")
            book.close()


def normalize(value):
    return " ".join(value.split())


def check_text(doc):
    headings = [p.text for p in doc.paragraphs if p.style.name in ("Heading 1", "Title")]
    require(headings == TITLES, headings)
    require(len(doc.tables) == 10 and len(doc.inline_shapes) == 2, "Missing exhibit")
    require(doc.sections[0].header.paragraphs[0].text == DISCLAIMER, "Header")
    require('instr="PAGE"' in doc.sections[0].footer._element.xml, "Footer")
    require(len(doc.sections) == 1, "Mixed section settings")
    rows = [[[c.text for c in row.cells] for row in t.rows[1:]] for t in doc.tables]
    require([len(z) for z in rows] == [3,6,6,6,3,4,4,2,4,4], "Missing row")
    require([r[1] for r in rows[0]] == ["−3.561,31","+6.995,57","+17.552,44"], "Sensitivity")
    require(rows[1][-1] == ["Tính phí khi xếp","322","1.319.946","1.419.722","1.900",
                           "1.417.822"], "Selected plan")
    require(rows[2][1] == ["Đổi đề xuất","KH0007","P03, gọi NV02","P03, SMS","200"], "Channel")
    require(rows[2][3] == ["Hủy bắt buộc","KH0156","P04, gọi NV01","Không có","0"], "Blocked example")
    require([r[-1] for r in rows[3]] == ["−3.378","−11.800","+8.422","+26.797","+45.874",
                                        "−7.277"], "Rehearsal arithmetic")
    require(rows[4][1][-1] == "2.900" and rows[4][2][-1] == "5.000", "Toy")
    require(rows[5][3][1:] == ["80%","1","6%","100"], "Combined change")
    require(doc.tables[5].rows[0].cells[3].text == "Bị chặn" and
            rows[5][1][1:] == ["100%","0","10%","100"], "Blocked denominator")
    require(all(rows[page][row][0] == "Chặn liên hệ" for page,row in ((5,1),(6,1),(7,0))),
            "Scenario label")
    require([int(r[-1]) for r in rows[6]] == [27,47,29,35], "Reversals")
    require(rows[7][0][1:] == ["−2.562,40","−762,40","+1.037,60"], "Zero crossing")
    for t in doc.tables:
        require(t.rows[0]._tr.xpath("./w:trPr/w:tblHeader"), "Table header not repeated")
        require(all(row._tr.xpath("./w:trPr/w:cantSplit") for row in t.rows), "Split row")
        require(abs(sum(c.width.inches for c in t.columns)-6.5) < .002, "Width mismatch")
    text = " ".join(p.text for p in doc.paragraphs)
    for token in ("60 mã bị chặn liên hệ. Trong số này, 52 khách đã đồng ý từ đầu và 8 khách chưa đồng ý",
                  "Trong 60 mã bị chặn, chỉ 16 mã có lịch phải hủy",
                  "44 mã không có lịch cũ, gồm 36 khách đã đồng ý từ đầu và 8 khách chưa đồng ý",
                  "Tỷ lệ bị chặn tính trên cả danh mục, kể cả khách chưa đồng ý từ đầu"):
        require(token in text, "Consent text")
    full = text + " " + " ".join(c.text for t in doc.tables for row in t.rows for c in row.cells)
    require(not re.search(r"rút (?:quyền|đồng ý)", full, re.I), "Misleading withdrawal claim")
    for token in ("+3.274,73", "+10.716,41", "0,0003188", "138/400", "33,73%",
                  "100 danh mục", "Python 3.10", "FEASIBLE", "5/400", "48 đồng", "NV07",
                  "6.141,67", "7.641,02", "Tạm dừng", "Bàn điều phối", "−210.886"):
        require(token in text, token)
    require(not re.search(r"[\ufffd\u200b]|https?://|[A-Z]:\\|3\.13\b", text), "Damaged or unsafe")
    links = {a.target_ref for a in doc.part.rels.values() if a.is_external}
    require(links == {DESK, LAB}, "Unexpected link or broken navigation")


def check_render(path, doc, digest):
    pages = [normalize(p) for p in path.read_text(encoding="utf-8").split("\f") if p.strip()]
    require(len(pages) == 10, "Unexpected page count")
    require(path.with_suffix(".sha256").read_text(encoding="utf-8-sig").strip() == digest,
            "Render does not match current DOCX")
    for i, (title, text) in enumerate(zip(TITLES, pages, strict=True), 1):
        require(text.startswith(DISCLAIMER + " " + title), ("Heading", i))
        require(text.endswith(f"Trang {i} / 10"), ("Footer", i))
        require("\ufffd" not in text, "Missing glyph")
        png = path.with_name(f"{path.stem}-{i:02}.png")
        image = png.read_bytes()
        require(image[:8] == b"\x89PNG\r\n\x1a\n" and len(image) > 40_000, png.name)
    page = -1
    for p in doc.paragraphs:
        if p.style.name in ("Heading 1", "Title"):
            page += 1
        if p.text:
            require(normalize(p.text) in pages[page], ("Text flow", page+1, p.text[:60]))
    raw = path.with_suffix(".raw.txt").read_text(encoding="utf-8")
    cells = [normalize(p) for p in raw.split("\f") if p.strip()]
    require(len(cells) == len(pages), "Missing table page")
    for i,t in enumerate(doc.tables):
        for row in t.rows:
            for cell in row.cells:
                require(normalize(cell.text) in cells[i], ("Cell",i+1,cell.text))
    for token in ("33","53","71","65","40","27","47","29","35","Thắng","Hòa","Thua","Chặn liên hệ"):
        require(token in pages[6], ("Chart 1",token))
    for token in ("-3561","1717","6996","12274","17552"):
        require(token in pages[7], ("Chart 2",token))
    print("Word export checked: 10 pages, 10 headers, 10 footers, chart labels and full body.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-text", type=Path)
    args = ap.parse_args()
    verify()
    blob = TARGET.read_bytes()
    digest = sha256(blob).hexdigest()
    check_package(blob)
    charts(blob)
    doc = Document(BytesIO(blob))
    check_text(doc)
    require(blob == compose(), "Source and output differ")
    if args.render_text:
        check_render(args.render_text, doc, digest)
    print(DISCLAIMER)
    print("2400 rows, 10 tables, 2 native charts, 2 embedded workbooks, identity fields blank.")
    print("sha256", digest)


if __name__ == "__main__":
    main()
