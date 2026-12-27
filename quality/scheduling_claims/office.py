"""Inspect delivered OOXML, including relationships, cached points, xlsx cells and notes."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .measure import MEASURED, NOTICE, ROOT, add, require

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
DOC = "reports/scheduling/word/Scheduling_Review.docx"
PPT = "reports/scheduling/slides/Scheduling_Brief.pptx"


def xml(package, name):
    return ET.fromstring(package.read(name))


def path_in_package(archive, name, link):
    folder, part = posixpath.split(name)
    return resolve(xml(archive, posixpath.join(folder, "_rels", part + ".rels")), folder, link)


def resolve(rels, base, identifier):
    entries = [r for r in rels if r.get("Id") == identifier]
    require(len(entries) == 1 and entries[0].get("TargetMode") != "External", "Liên kết nội bộ")
    return posixpath.normpath(posixpath.join(base, entries[0].get("Target"))).lstrip("/")


def text(node):
    return "".join(t.text or "" for t in node.findall(".//{*}t"))


def paragraphs(node):
    return "\n".join(text(p) for p in node.findall(".//{*}p"))


def tables(node):
    return [[[text(c) for c in row.findall("{*}tc")] for row in tbl.findall("{*}tr")]
            for tbl in node.findall(".//{*}tbl")]


def workbook(archive, chart, node):
    part = path_in_package(archive, chart, node.find(".//{*}externalData").get(RID))
    with ZipFile(BytesIO(archive.read(part))) as book:
        base = "xl/workbook.xml"
        sheet, = xml(book, base).findall(".//{*}sheet")
        name = sheet.get("name")
        target = path_in_package(book, base, sheet.get(RID))
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = [text(x) for x in xml(book, "xl/sharedStrings.xml")]
        cells = {}
        for cell in xml(book, target).findall(".//{*}c"):
            kind, v = cell.get("t", "n"), cell.findtext("{*}v")
            if kind == "inlineStr":
                v = text(cell)
            elif kind == "s":
                v = shared[int(v)]
            if v is not None:
                require(cell.find("{*}f") is None, "Bảng phải dùng giá trị đã chốt")
                add(cells, cell.get("r"), Decimal(v) if kind == "n" else v)
        require(any(NOTICE in str(x) for x in cells.values()), "Thiếu nhãn mô phỏng trong .xlsx")
        return name, cells


def cached(block, formula, size):
    require(block.findtext(".//{*}f", "").replace("'", "") == formula, "Sai tham chiếu " + formula)
    count = int(block.find(".//{*}ptCount").get("val"))
    points = {}
    for item in block.findall(".//{*}pt"):
        add(points, int(item.get("idx")), item.findtext("{*}v"))
    require(count == size and set(points) == set(range(size)), "Thiếu điểm ở " + formula)
    return [points[i] for i in range(size)]



def specs(groups, times):
    hits = {"Chiến dịch (30 đề)": groups["campaign"]["hits"], "Dựng tay (33 đề)": groups["constructed"]["hits"]}
    records = {"4 lịch còn mở ở chuẩn": times["open"], "56 lịch còn lại": times["previously_closed"]}
    elapsed = {label: {k: round(1000*r[field]) for k, r in records.items()}
               for label, field in (("Chuẩn", "ordinary_s"), ("Kiểm giá trước rồi tìm", "screen30_s"))}
    planning = {v: round(groups["campaign"]["seconds"][v], 3) for v in MEASURED}
    comparison = {"Kiểm chuẩn": round(times["open"]["ordinary_s"], 3),
                  "Kiểm giá trước": round(times["open"]["screen30_s"], 3)}
    return ({"Bộ lập lịch": hits, "Nhóm lịch": elapsed},
            {"Bộ lập lịch": {"Thời gian lập lịch (giây)": planning},
             "Chế độ kiểm": {"Thời gian kiểm chứng (giây)": comparison}})


def inspect_chart(archive, parent, link, expected):
    path = path_in_package(archive, parent, link.get(RID))
    tree = xml(archive, path)
    name, cells = workbook(archive, path, tree)
    label = cells["A1"]
    require(label in expected, path + " · nhãn trục")
    spec = expected[label]
    if label == "Nhóm lịch":
        require(any("mili giây" in str(x) for x in cells.values()), "Đơn vị mili giây trong bảng nhúng")
    low = Decimal(tree.find(".//{*}valAx/{*}scaling/{*}min").get("val"))
    high = Decimal(tree.find(".//{*}valAx/{*}scaling/{*}max").get("val"))
    require(low == 0, path + " · trục không bắt đầu từ 0")
    labels = tree.find(".//{*}dLbls")
    require(labels.find("{*}showVal").get("val") == "1" and
            re.fullmatch(r"0(?:\.0+)?", labels.find("{*}numFmt").get("formatCode")),
            path + " · nhãn số")
    found = {}
    for pos, series in enumerate(tree.findall(".//{*}ser"), 1):
        col = chr(ord("A")+pos)
        title = cached(series.find("{*}tx"), f"{name}!${col}$1", 1)[0]
        require(title == cells[col+"1"] and title in spec, path + " · nhóm hoặc đơn vị")
        size = len(spec[title])
        cats = cached(series.find("{*}cat"), f"{name}!$A$2:$A${size+1}", size)
        vals = cached(series.find("{*}val"), f"{name}!${col}$2:${col}${size+1}", size)
        values = {}
        for k, (category, value) in enumerate(zip(cats, vals), start=2):
            require(category == cells[f"A{k}"], path + " · nhãn nhóm")
            address = f"{col}{k}"
            number = Decimal(value)
            require(low <= number <= high and number == cells[address], path + " · XLSX " + address)
            add(values, category, number)
        add(found, title, values)
    require(found == spec, path + " · số liệu từ gốc")
    return label


def extract(groups, times, root=ROOT, *, word_file=None, slides_file=None):
    word, ppt = specs(groups, times)
    with ZipFile(word_file or root / DOC) as package:
        main = "word/document.xml"
        doc = xml(package, main)
        headers = doc.findall(".//{*}headerReference")
        require(headers and all(NOTICE in text(xml(package, path_in_package(package, main, h.get(RID))))
                                for h in headers), "Nhãn Word")
        seen = [inspect_chart(package, main, link, word) for link in doc.findall(".//{*}chart")]
        require(sorted(seen) == sorted(word), "Biểu đồ Word")
        body, rows = paragraphs(doc), tables(doc)
    slides, notes, grid, seen = {}, {}, [], []
    with ZipFile(slides_file or root / PPT) as package:
        main = "ppt/presentation.xml"
        for i, part in enumerate(xml(package, main).findall(".//{*}sldId"), 1):
            path = path_in_package(package, main, part.get(RID))
            slide = xml(package, path)
            require(slide.get("show", "1") not in {"0", "false"}, "Trang trình chiếu ẩn")
            slides[i] = paragraphs(slide)
            require(NOTICE in slides[i], f"Nhãn slide {i}")
            folder, filename = posixpath.split(path)
            rels = xml(package, posixpath.join(folder, "_rels", filename + ".rels"))
            rid, = [link.get("Id") for link in rels if link.get("Type").endswith("/notesSlide")]
            notes[i] = paragraphs(xml(package, resolve(rels, folder, rid)))
            grid.extend(tables(slide))
            for link in slide.findall(".//{*}chart"):
                name = inspect_chart(package, path, link, ppt)
                require(("v2" if name == "Bộ lập lịch" else "56 lịch") in slides[i], f"Sai biểu đồ slide {i}")
                seen.append(name)
        require(sorted(seen) == sorted(ppt), "Biểu đồ PowerPoint")
    require(len(slides) == 10 and len(rows) == 8 and len(grid) == 4, "Số trang trình chiếu hoặc bảng")
    return body, rows, slides, notes, grid
