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


from build import TARGET, TITLES, figures, weight_rows
from evidence import DEV, KEYS, QA, SCENES, STUDIES, verify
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
                        raise ValueError("External content")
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
    require(len(doc.tables) == 11 and len(doc.inline_shapes) == 2, "Missing exhibit")
    require(doc.sections[0].header.paragraphs[0].text == DISCLAIMER, "Header")
    require('instr="PAGE"' in doc.sections[0].footer._element.xml, "Footer")
    require(len(doc.sections) == 1, "Mixed section settings")
    rows = [[[c.text for c in row.cells] for row in t.rows[1:]] for t in doc.tables]
    for i, k in enumerate(KEYS):
        d = STUDIES[k]
        p = d["primary"]
        line = rows[0][i]
        require(line[0].startswith(KEYS[k]) and line[1] == num(p["mean"], 2, True), line)
        require(line[2] == " đến ".join(num(a) for a in p["ci95"]), line)
        require(line[3] == f'{p["wins"]}/{p["ties"]}/{p["losses"]}', line)
        cells = rows[1][i]
        require(cells[0] == KEYS[k] and cells[4] == num(d["worst"]["mean"], 2, True), cells)
        for j, c in enumerate(SCENES):
            a = d["scenarios"][c]
            values = a["means"]
            diff = values["candidate"] - values["reference"]
            require(cells[j+1] == num(diff, 2, True), cells)
            if i < 2:
                require(rows[2+i][j][1:] == [num(values["candidate"]), num(values["reference"]),
                        num(diff, 2, True), str(a["negative_scores"]["candidate"])], (k,c))
            if k == "refill":
                require(rows[7][j][1:4] == [num(-values["candidate"]), num(-values["reference"]),
                        num(diff)], (k,c))
    require(rows[9] == list(weight_rows()), "Weight sensitivity")
    require(rows[10][0] == [num(float(DEV[k]), 2, k=="delta")
                            for k in ("baseline","reference","candidate","delta")], "Demo scores")
    for t in doc.tables:
        require(t.rows[0]._tr.xpath("./w:trPr/w:tblHeader"), "Table header not repeated")
        require(all(row._tr.xpath("./w:trPr/w:cantSplit") for row in t.rows), "Split row")
        require(abs(sum(c.width.inches for c in t.columns)-6.5) < .002, "Width mismatch")
    paras = " ".join(p.text for p in doc.paragraphs)
    for text in ["python -m pilots.round1.diagnose",
                 "python -m workbench.revision run pricing --seed 4601 --scenario shift --out runs/p02-4601",
                 "python -m workbench.revision verify --archive adaptive-1500.zip",
                 "Tắt bước rút gọn", "186 lượt", "phí", "Holm", "1.500", "8.700", "43 trên 100",
                 num(QA["excluded_initial_deposits"]["difference"]), num(float(DEV["oracle"]))]:
        require(text in paras, text)
    require(not re.search(r"[\ufffd\u200b]|https?://|[A-Z]:\\\\", paras), "Unsafe or damaged text")


def check_render(path, doc):
    pages = [normalize(p) for p in path.read_text(encoding="utf-8").split("\f") if p.strip()]
    require(len(pages) == 10, "Unexpected page count")
    for i, (title, text) in enumerate(zip(TITLES, pages, strict=True), 1):
        require(text.startswith(DISCLAIMER + " " + title), ("Heading", i))
        require(text.endswith(f"Trang {i} / 10"), ("Footer", i))
        require("\ufffd" not in text, "Missing glyph")
        png = path.with_name(f"{path.stem}-{i:02}.png")
        require(png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", png.name)
    page = -1
    for p in doc.paragraphs:
        if p.style.name in ("Heading 1", "Title"):
            page += 1
        if p.text:
            require(normalize(p.text) in pages[page], ("Text flow", page+1, p.text[:50]))
    print("Word export checked, 10 distinct pages, 10 headers, 10 footers and 10 PNG files")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-text", type=Path)
    args = parser.parse_args()
    checked = verify()
    blob = TARGET.read_bytes()
    check_package(blob)
    charts(blob)
    doc = Document(BytesIO(blob))
    check_text(doc)
    if args.render_text:
        check_render(args.render_text, doc)
    print(DISCLAIMER)
    print(f"{checked} score rows, 11 tables, 2 native charts, 2 embedded workbooks, identity fields blank")
    print("sha256", sha256(blob).hexdigest())


if __name__ == "__main__":
    main()
