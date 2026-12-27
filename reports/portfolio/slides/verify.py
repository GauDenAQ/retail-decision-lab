"""Read-only review of the slides, source arithmetic, OOXML links, chart workbooks and notes."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import posixpath
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from evidence import HERE, NOTICE, output, verify as require

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def view(z, part):
    return ET.fromstring(z.read(part))


def text(element):
    return "".join(t.text or "" for t in element.findall(".//{*}t"))


def linked(z, part, kind, ident=None):
    directory, filename = posixpath.split(part)
    rels = view(z, f"{directory}/_rels/{filename}.rels")
    rows = [r for r in rels if r.attrib["Type"].endswith("/" + kind)
            and (ident is None or r.attrib["Id"] == ident)]
    require(len(rows) == 1, f"{part} liên kết {kind}")
    return posixpath.normpath(posixpath.join(directory, rows[0].attrib["Target"])).lstrip("/")


def internal(z):
    require(z.testzip() is None and len(set(z.namelist())) == len(z.namelist()), "ZIP")
    for k in z.namelist():
        if k.endswith(".rels"):
            require(all(t.get("TargetMode", "Internal") == "Internal" for t in view(z, k)),
                    "Liên kết ngoài " + k)


def inspect_book(blob, spec):
    labels, values = spec["labels"], spec["values"]
    expected = {"A1": spec["category"], "B1": spec["name"]}
    for i, (label, number) in enumerate(zip(labels, values, strict=True), 2):
        expected[f"A{i}"], expected[f"B{i}"] = label, str(number)
    for i, field in enumerate(("Nguồn dữ liệu", spec["source"], NOTICE), len(labels) + 3):
        expected[f"A{i}"] = field
    with ZipFile(BytesIO(blob)) as wb:
        internal(wb)
        sheets = view(wb, "xl/workbook.xml").findall(".//{*}sheet")
        require([s.get("name") for s in sheets] == ["Chart Data"], "Tên trang tính")
        part = linked(wb, "xl/workbook.xml", "worksheet", sheets[0].attrib[RID])
        strings = [text(item) for item in view(wb, "xl/sharedStrings.xml")]
        cells = {}
        for cell in view(wb, part).findall(".//{*}c"):
            address, kind = cell.attrib["r"], cell.get("t", "n")
            require(address not in cells and cell.find("{*}f") is None, part + " " + address)
            v = cell.findtext("{*}v")
            if kind == "s":
                v = strings[int(v)]
            elif kind == "inlineStr":
                v = text(cell)
            else:
                require(kind == "n", "Excel " + address)
            cells[address] = v
        require(cells == expected, "Dữ liệu hoặc nguồn Excel " + spec["name"])


def inspect_chart(z, part, spec, data):
    chart = view(z, part)
    series = chart.findall(".//{*}ser")
    require(len(series) == 1 and spec["values"] == data, "Dữ liệu tính lại " + part)
    final = len(data) + 1
    for role, formula, values in (("tx", "$B$1", [spec["name"]]),
                                  ("cat", f"$A$2:$A${final}", spec["labels"]),
                                  ("val", f"$B$2:$B${final}", [str(v) for v in data])):
        field = series[0].find("{*}" + role)
        pts = field.findall(".//{*}pt")
        require(field.findtext(".//{*}f") == "'Chart Data'!" + formula
                and [int(p.get("idx")) for p in pts] == list(range(len(values)))
                and [p.findtext("{*}v") for p in pts] == values, f"Biểu đồ {part} {role}")
    eid = chart.find("{*}externalData").attrib[RID]
    book = linked(z, part, "package", eid)
    inspect_book(z.read(book), spec)
    return book


def inspect_note(note, spec, sources):
    points = spec["cues"]
    references = spec["sources"]
    paragraphs = note.findall(".//{*}p")
    expected = ["Notes", *points, "", "", "Sources", *references]
    require(points and references and [text(p) for p in paragraphs[:len(expected)]] == expected
            and all(not text(p) for p in paragraphs[len(expected):]), f"Ghi chú {spec['page']}")
    require(all(s.split(" (")[0] in sources for s in references), "Đường dẫn nguồn")
    for i, line in enumerate(expected):
        if i in (0, 3 + len(points)):
            require(paragraphs[i].find(".//{*}rPr").get("b") == "1", line)
        elif line:
            require(paragraphs[i].find(".//{*}buChar") is not None, "Danh sách trong ghi chú")


def vn(x, n=0, sign=False):
    value = f"{abs(x):,.{n}f}".translate(str.maketrans({",": ".", ".": ","}))
    return ("−" if x < 0 else "+" if sign and x > 0 else "") + value


def tables_from(data):
    # Compute independently of the Node presentation writer. Labels are checked separately.
    r, p, s, a = (data[k] for k in ("appointments", "portfolio", "scale", "atm"))
    costs = p["cost"]
    fields = [(s[k + "0"], s[k + "1"]) for k in "lug"]
    return {
        2: (1, [[str(v) for v in row] for row in p["signs"]]),
        4: (1, [[vn(r["gain"], 2, True), vn(r["lo"], 2, True), "Cận dưới > 0"],
                [vn(r["bad"], 3, True), vn(r["hi"], 3, True), "Cận trên ≤ 0"]]),
        6: (0, [[vn(row["size"]), str(row["n"]) + (" ca kiểm định" if i == 0 else " ca thử tải"),
                 vn(row["gain"], 7) + "%", vn(row["gap"], 4) + "%"]
                for i, row in enumerate(s["stages"])]),
        7: (1, [[vn(old), vn(new), vn(new - old, sign=True)] for old, new in fields]),
        9: (1, [[vn(x, 1), vn(costs[1] - x, 1, True) if costs[1] != x else "0"] for x in costs]),
        10: (1, [[str(x) for x in line] for line in zip(*a["attained"], strict=True)]),
    }


def check(package_bytes, saved, data):
    require(saved["notice"] == NOTICE and saved["evidence"] == data, "Nguồn hoặc kết quả")
    require(saved["deck_sha256"] == sha256(package_bytes).hexdigest(), "SHA-256 PowerPoint")
    pages = saved["pages"]
    duration = sum(p["seconds"] for p in pages)
    require(duration == saved["duration_seconds"] and 480 <= duration <= 720, "Thời lượng")
    from_files = data["normalized_sha256_lf"]
    refs = set()
    charts = {5: data["appointments"]["chart"], 8: data["scale"]["chart"],
              11: [row[5] for row in data["atm"]["ledger"][9:]]}
    tables = tables_from(data)
    masters, books, parts = [], set(), set()
    cells = 0
    with ZipFile(BytesIO(package_bytes)) as z:
        internal(z)
        root = "ppt/presentation.xml"
        sequence = view(z, root).findall(".//{*}sldId")
        names = z.namelist()
        require(len(sequence) == len(pages) == 12 and
                sum(k.startswith("ppt/slides/slide") and k.endswith(".xml") for k in names) == 12,
                "Số trang")
        for i, (node, spec) in enumerate(zip(sequence, pages), 1):
            part = linked(z, root, "slide", node.attrib[RID])
            slide = view(z, part)
            layout = linked(z, part, "slideLayout")
            mast = linked(z, layout, "slideMaster")
            masters.append(mast)
            require(i == spec["page"] and text(view(z, mast)).count(NOTICE) == 1
                    and slide.get("showMasterSp", "1") == view(z, layout).get("showMasterSp", "1") == "1",
                    f"Trang {i} và thông báo")
            shapes = slide.findall(".//{*}sp")
            expected = [spec["title"], spec["subtitle"], *spec["text"]]
            require([text(x) for x in shapes] == [s.replace("\n", "") for s in expected],
                    f"Nội dung trang {i}")
            inspect_note(view(z, linked(z, part, "notesSlide")), spec, from_files)
            refs.update(ref.split(" (")[0] for ref in spec["sources"])
            found = []
            for table in slide.findall(".//{*}tbl"):
                grid = [[text(c) for c in row.findall("{*}tc")] for row in table.findall("{*}tr")]
                found.append(grid)
                cells += sum(len(row) for row in grid)
            require(found == spec["tables"] and len(found) == int(i in tables), f"Bảng trang {i}")
            if found:
                start, payload = tables[i]
                require([r[start:] for r in found[0][1:]] == payload, f"Số tính lại trang {i}")
            plotted = slide.findall(".//{*}chart")
            require(len(plotted) == len(spec["charts"]) == int(i in charts), f"Biểu đồ trang {i}")
            if plotted:
                chart = linked(z, part, "chart", plotted[0].attrib[RID])
                parts.add(chart)
                spec_plot = spec["charts"][0]
                require(spec_plot["source"].split(" (")[0] in from_files, f"Nguồn biểu đồ {i}")
                books.add(inspect_chart(z, chart, spec_plot, charts[i]))
        require(masters[0] != masters[1] and len(set(masters[1:])) == 1, "Mẫu dùng chung")
        require(cells == 88 and len(books) == len(parts) == 3 and
                {p for p in names if p.endswith(".xlsx")} == books and
                {p for p in names if "/charts/chart" in p and p.endswith(".xml")} == parts, "Số bảng")
    return dict(notice=NOTICE, slides=len(pages), seconds=duration, tables=len(tables),
                cells=cells, charts=len(parts), books=len(books), files=len(from_files),
                cited_files=len(refs), sha256=saved["deck_sha256"])


def verify(folder):
    package = (folder / "Portfolio_Brief.pptx").read_bytes()
    metadata = json.loads((folder / "manifest.json").read_bytes())
    return check(package, metadata, output())


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("verify.py [folder]")
    print(json.dumps(verify(Path(sys.argv[1]) if sys.argv[1:] else HERE), ensure_ascii=False))
