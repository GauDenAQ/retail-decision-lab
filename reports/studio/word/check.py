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

from build import (DISCLAIMER, GITHUB, ORDER, ROOT, SITE, TARGET, change, ci, figures,
                   metrics, num, probability, require, runs, tally, verify_evidence)

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
TITLES = ("Decision Studio", "P08.", "P04.", "P09.", "P10.", "P10 mở rộng.",
          "P13.", "P01 + P07.", "Cách kiểm chứng", "Đề xuất vòng thử")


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
                        require(n.get("Target") in (GITHUB, SITE+"studio/"), "External content")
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


def check_text(doc):
    links = {r.target_ref for r in doc.part.rels.values() if r.is_external}
    require(links == {GITHUB, SITE+"studio/"}, "Links")
    require(doc.sections[0].header.paragraphs[0].text == DISCLAIMER, "Notice")
    require(len(doc.tables) == 8 and len(doc.inline_shapes) == 2, "Document inventory")
    require(sum(bool(p.paragraph_format.page_break_before) for p in doc.paragraphs) == 9,
            "Page breaks")
    text = "\n".join(p.text for p in doc.paragraphs)
    tables = [[[cell.text for cell in row.cells] for row in table.rows] for table in doc.tables]
    for key, row in zip(ORDER, tables[0][1:], strict=True):
        d = 3 if key in ("coordination","portfolio") else 2
        require(row[1:] == [change(key,digits=d), ci(key,digits=d), probability(key), tally(key)],
                ("Headline row", key))
    for ix, method in enumerate(("baseline","reference","candidate"),1):
        for i, key, d in ((1,"portfolio",3),(3,"retention",2),(5,"coordination",2)):
            base = metrics(key,method=method)
            shock = metrics(key,"shift",method=method)
            fields = ([base[x] for x in ("fee","profit","cvar","score")]+[shock["score"]]
                      if key == "portfolio" else [base["forecast"],base["score"],shock["score"],
                      shock["harmful" if key == "retention" else "calls"]])
            require(tables[i][ix][1:] == [num(x,d) for x in fields], key)
    for ix, method in enumerate(("reference","adaptive_edf","candidate"),1):
        base, shock = metrics("queueing",method=method), metrics("queueing","shift",method)
        require(tables[2][ix][1:] == [num(x) for x in (base["score"],shock["score"],
                shock["moved_staff"],shock["long_wait_count"])], "Queue")
    for j,(scene, method) in enumerate((("base","reference"),("base","candidate"),
                                         ("shift","reference"),("shift","candidate")), 1):
        row = metrics("inventory",scene,method)
        data = [row[k] for k in ("transport_k","holding_k","shortage_cost_k","terminal_cost_k")]
        require([r[j] for r in tables[4][1:]] == [num(x) for x in [*data,sum(data)]], "P13")
    case = min(runs("coordination"),key=lambda r:float(r["delta"]))
    require(case["seed"] in text and num(float(case["delta"]),4) in text,"Case study")
    issue = str(tables[6])
    require(all(word in issue for word in ("1905665684","87","173","mip_abs_gap=0")), "Incident")
    require("nghiên cứu khám phá" in text.lower() and "ngoài 1.200" in text, "Discovery labels")
    for path in set(re.findall(r"(?:studies|evidence|pilots)/[\w./-]+\.(?:md|csv|json|py|sha256)", text)):
        require((ROOT/path).is_file(), path)


def check_render(path):
    pages = [s.strip() for s in path.read_text(encoding="utf8").split("\f") if s.strip()]
    require(len(pages) == 10, "Page count")
    for i,(p,title) in enumerate(zip(pages,TITLES),1):
        compact = " ".join(p.split())
        require(compact.startswith(DISCLAIMER+" "+title) and compact.endswith(f"Trang {i}"), i)
        require("�" not in compact and "Error!" not in compact, "Broken field")
        require(path.with_name(f"{path.stem}-{i:02d}.png").is_file(), "Missing page")
    print("Word pagination, headers, footers, titles and PNG inventory checked on 10 pages")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-text", type=Path)
    args = parser.parse_args()
    verify_evidence()
    blob = TARGET.read_bytes()
    check_package(blob)
    charts(blob)
    check_text(Document(BytesIO(blob)))
    if args.render_text:
        check_render(args.render_text)
    print(f"1200 records, 8 tables, 2 native charts, 2 embedded workbooks, personal fields empty")
    print("sha256",sha256(blob).hexdigest())


if __name__ == "__main__":
    main()
