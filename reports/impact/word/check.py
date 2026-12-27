"""Offline inspection of the Word package and, optionally, the text of its Word render."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile

from docx import Document
from lxml import etree
from openpyxl import load_workbook

import build as report
from evidence import NOTICE, require

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REVIEWED = "54f99ee7c6dc9402b5813af9fc45042691c0718b391e81fd2118fa41734f23af"


def scan(package, allowed):
    require(package.testzip() is None, "CRC")
    seen = []
    for name in package.namelist():
        require(not name.endswith((".bin", ".exe", ".vba", ".emf", ".jpeg", ".png")), name)
        if not name.endswith((".xml", ".rels")):
            continue
        raw = package.read(name)
        require(not re.search(rb"(?i)file:/{2}|\b[A-Z]:[\\/]|\\\\[^\\]+\\|[\w.+-]+@[\w.-]+\.\w+",raw), name)
        for e in etree.fromstring(raw).iter():
            if etree.QName(e).localname in {"creator","lastModifiedBy","Company","Manager","author"}:
                require(not e.text, "Identity")
            if e.get("TargetMode") == "External":
                require(e.get("Type","").endswith("/hyperlink"), "External relationship")
                seen.append(e.get("Target"))
    require(Counter(seen) == Counter(allowed), "Unexpected external target")


def check_chart(package, i):
    title, source, labels, names, values, *other = report.figures()[i]
    part = f"word/charts/chart{i}.xml"
    xml = etree.fromstring(package.read(part))
    rel, = etree.fromstring(package.read(f"word/charts/_rels/chart{i}.xml.rels"))
    require(rel.get("Target") == f"../embeddings/chart{i}.xlsx" and
            rel.get("Id") == xml.find(C+"externalData").get(R+"id"), "Workbook relationship")
    data = package.read(f"word/embeddings/chart{i}.xlsx")
    with ZipFile(BytesIO(data)) as book:
        scan(book, [])
    workbook = load_workbook(BytesIO(data))
    require(workbook.sheetnames == ["Data"], "Sheet")
    ws = workbook.active
    for col, (item, label, points) in enumerate(zip(xml.findall(".//"+C+"ser"), names, values, strict=True), 2):
        key = "$" + chr(64+col)
        for field, expected, row, column in (("tx",[label],1,col),("cat",labels,2,1),("val",points,2,col)):
            node = item.find(C+field)
            letter = "$A" if field == "cat" else key
            cell = letter+"$1" if row == 1 else f"{letter}$2:{letter}${len(labels)+1}"
            require(node.find(".//"+C+"f").text == "Data!"+cell, cell)
            cached = [v.text for v in node.findall(".//"+C+"v")]
            if field == "val":
                cached = list(map(float,cached))
            observed = [ws.cell(row+k,column).value for k in range(len(expected))]
            require(observed == expected == cached, (i,field))
    require([ws.cell(len(labels)+k,1).value for k in (3,4,5)] == [title,source,NOTICE], "Chart sources")
    workbook.close()


def check_document(blob):
    with ZipFile(BytesIO(blob)) as package:
        scan(package,report.LINKS.values())
        require(etree.fromstring(package.read("docProps/app.xml")).find("{*}Pages").text == "12", "Pages")
        for i in (1,2):
            check_chart(package,i)
    doc = Document(BytesIO(blob))
    titles = [p.text for p in doc.paragraphs if p.style.name in {"Title","Heading 1"}]
    require(len(titles) == 12 and len(doc.inline_shapes) == 2 and len(doc.sections) == 1, "Structure")
    require(doc.sections[0].header.paragraphs[0].text == NOTICE, "Notice")
    require("NUMPAGES" in doc.sections[0].footer._element.xml, "Pagination")
    rows = []
    for t in doc.tables:
        require(t.rows[0]._tr.xpath("./w:trPr/w:tblHeader"), "Header")
        require(all(row._tr.xpath("./w:trPr/w:cantSplit") for row in t.rows), "Split")
        require(abs(sum(c.width.inches for c in t.columns)-6.5) < .002, "Width")
        rows.append([[c.text for c in r.cells] for r in t.rows[1:]])
    require([len(v) for v in rows] == [3,3,3,3,5,4,6,3,2,3,3,5,2,4], "Table counts")
    require([v[1] for v in rows[0]] == ["−66,85","−94,41 đến −39,30","−411,36 đến +150,40"], "Primary")
    require([v[1] for v in rows[5]] == ["−66,85","−78,96","−56,15","−130,48"], "Estimators")
    require(rows[6][3] == ["1","1","8,85%","808","558"], "Worked example")
    require(rows[11][0] == ["T","3.072.000","3.072.000","9.868.596","13.228.660","−4.399.432"], "Demo")
    return titles


def check_render(txt, blob, titles):
    require(txt.with_suffix(".docx").read_bytes() == blob, "Copy mismatch")
    pages = [" ".join(v.split()) for v in txt.read_text(encoding="utf8").split("\f") if v.strip()]
    for i,(page,title) in enumerate(zip(pages,titles,strict=True),1):
        require(page.startswith(NOTICE+" "+title), (i,"heading"))
        require(page.endswith(f"Trang {i} / 12"), (i,"footer"))
        require("\ufffd" not in page and len(page)>850, (i,"page content"))
    for i in (1,2):
        values = report.figures()[i][4]
        numbers = Counter(pages[i+5].split())
        require(all(numbers[k]>=v for k,v in Counter(str(round(x)) for row in values for x in row).items()),
                f"Chart labels {i}")
    for i,needle in ((1,"−94,41 đến −39,30"),(5,"−411,36"),(10,"13.228.660"),(11,"2,84 × 10⁻¹⁴"),
                     (10,"python -m impact.web"),(10,"3.076.000"),(10,"1.621 đồng"),(10,"11.417 đồng"),
                     (11,"Lượt kiểm trên Ubuntu"),(11,"level cùng lệch 1,11 × 10⁻¹⁶"),
                     (11,"81.687 trên 1.590.684"),(11,"2,22 × 10⁻¹⁶"),(11,"Mọi lựa chọn đều khớp")):
        require(needle in pages[i-1],needle)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("--render-text", type=Path)
    args = cli.parse_args()
    print(NOTICE)
    data = report.OUTPUT.read_bytes()
    titles = check_document(data)
    require(sha256(data).hexdigest() == REVIEWED, "Different from reviewed file")
    require(data == report.compose(), "Regeneration differs")
    if args.render_text:
        check_render(args.render_text,data,titles)
    print("OK", REVIEWED, "12 sections, 14 tables, 2 editable charts, 5 links",
          "Word render verified" if args.render_text else "package only")
