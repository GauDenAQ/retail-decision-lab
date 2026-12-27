"""Read only the approved exercise data and Office parts, never execute JavaScript."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from training.defense import manual, publish

ROOT = Path(__file__).resolve().parents[2]
WORD = ROOT / "reports/practice/word/Defense_Workbook.docx"
DECK = ROOT / "reports/practice/slides/Defense_Brief.pptx"
JS_HASH = "4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6"
NOTICE = manual.NOTICE
CODES = tuple(f"P{i:02}" for i in range(5, 17))
OPEN = {"P08": 4, "P09": 0, "P10": 2, "P13": 4}
PAGES = ["Index", "Guide"] + ["Q"+c for c in CODES] + ["R"+c for c in OPEN] + ["A"+c for c in CODES]
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def equal(actual, expected, where):
    if actual != expected:
        raise ValueError(f"{where} • nhận {str(actual)[:160]!r}, cần {str(expected)[:160]!r}")


def data():
    raw = publish.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
    equal(sha256(raw).hexdigest(), JS_HASH, "Phiên bản exercises.js")
    require(raw == publish.javascript(), "Markdown, phép tính và exercises.js không đồng bộ")
    obj = json.loads(raw.removeprefix(b"const WORKBOOK = ").removesuffix(b";\n"))
    equal(obj["notice"], NOTICE, "Nhãn mô phỏng")
    cases = obj["problems"]
    equal(tuple(cases), CODES, "Mã bài")
    equal({c:x["lock"] for c,x in cases.items() if x["reveal"]}, OPEN, "Mốc khóa")
    equal(sum(len(x["fields"]) for x in cases.values()), 62, "Ô số")
    equal(sum(x["lock"] for x in cases.values()), 46, "Ô chốt")
    return cases


def package(blob):
    z = ZipFile(BytesIO(blob))
    require(len(set(z.namelist())) == len(z.namelist()), "ZIP trùng đường dẫn")
    require(z.testzip() is None, "Lỗi CRC")
    return z


def xml(z, part):
    return ET.fromstring(z.read(part))


def refs(z, part, kind):
    base, leaf = posixpath.split(part)
    rel = xml(z, posixpath.join(base, "_rels", leaf+".rels"))
    equal(len({r.get("Id") for r in rel}), len(rel), "Trùng mã quan hệ "+part)
    out = {}
    for r in rel:
        if r.attrib["Type"].endswith("/"+kind):
            t = r.attrib["Target"]
            if kind == "hyperlink":
                require(t.startswith(publish.REPO), "Nguồn ngoài kho")
                dest = (ROOT / t[len(publish.REPO):]).resolve()
                require(dest.is_relative_to(ROOT) and dest.is_file(), "Sai tệp nguồn "+t)
            else:
                equal(r.get("TargetMode", "Internal"), "Internal", part)
                t = posixpath.normpath(posixpath.join(base, t)).lstrip("/")
                require(t in z.namelist(), "Thiếu đích "+t)
            out[r.attrib["Id"]] = t
    return out


def one(z, part, kind):
    links = refs(z, part, kind)
    equal(len(links), 1, part+" "+kind)
    return next(iter(links.values()))


def txt(el, ns=W):
    return "".join(t.text or "" for t in el.iter(ns+"t"))


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def fragment(cases, c, part):
    return ET.fromstring("<root>"+cases[c][part]+"</root>")


def matrix(grid):
    return {row[0]:tuple(map(int, row[1:])) for row in grid[1:]}


def source_table(el):
    return [["".join(cell.itertext()) for cell in r] for r in el.findall(".//tr")]


def rubric():
    raw = (manual.HERE/"README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| ([^|]+) \|$", raw, re.M)
    equal([int(k) for k,_ in rows], [20,30,20,15,15], "Thang tự chấm")
    require("80/100" in raw, "Mức gợi ý đổi")
    return rows


def word(blob, cases):
    part = "word/document.xml"
    pages, tables, inputs, scores, jumps = {}, {}, {}, {}, []
    with package(blob) as z:
        equal(one(z, "", "officeDocument"), part, "Đích Word")
        main = xml(z, part)
        equal(txt(xml(z, one(z, part, "header"))), NOTICE, "Đầu trang")
        footer = xml(z, one(z, part, "footer"))
        equal([f.get(W+"instr") for f in footer.iter(W+"fldSimple")], ["PAGE","NUMPAGES"], "Số trang")
        links = refs(z, part, "hyperlink")
    for name in ("ins", "del", "vanish", "fldSimple", "instrText", "altChunk", "drawing"):
        require(main.find(".//"+W+name) is None, "Word có phần lạ "+name)
    key = None
    for el in main.find(W+"body"):
        start = el.find(W+"bookmarkStart")
        br = el.find("./{*}pPr/{*}pageBreakBefore")
        if start is not None:
            key = start.attrib[W+"name"]
            require(key not in pages and key in PAGES, f"Word trùng hoặc sai phiếu {key}")
            pages[key] = []
            require(br is not None and (br.get(W+"val") != "0") == (key != "Index"), "Ngắt "+key)
        else:
            require(br is None, "Thừa ngắt trang Word")
        if el.tag == W+"p":
            pages[key].append(txt(el))
        elif el.tag == W+"tbl":
            label = el.find("./{*}tblPr/{*}tblCaption").attrib[W+"val"]
            require(label not in tables and (key in PAGES[:2] or label.startswith(key+" ")), label)
            rows = [[txt(cell) for cell in r.findall(W+"tc")] for r in el.findall(W+"tr")]
            tables[label] = rows
            pages[key].append(("table", label))
        else:
            equal(el.tag, W+"sectPr", "Word có khối lạ")
        for anchor in el.iter(W+"hyperlink"):
            dest = anchor.get(W+"anchor")
            if dest:
                require(dest in PAGES, "Đích nội bộ "+dest)
                if txt(anchor).isdigit():
                    equal(int(txt(anchor)), PAGES.index(dest)+1, "Trang liên kết")
            else:
                dest = links[anchor.attrib[RID]]
            jumps.append((key, txt(anchor), dest))
    equal(list(pages), PAGES, "Thứ tự phiếu")
    equal(len(tables), 45, "Số bảng Word")
    index = tables["Đường dẫn từng phiếu"]
    equal(index[1:], [[c, x["topic"], str(i+3), str(PAGES.index("R"+c)+1) if c in OPEN else "—",
                       str(i+19), str(len(x["fields"]))] for i,(c,x) in enumerate(cases.items())], "Định tuyến")
    for row, (top, label) in zip(tables["Thang tự đánh giá"][1:], rubric(), strict=True):
        equal(row[1:], [label, "      / "+top], "Tự chấm")
    for c,x in cases.items():
        for prefix, source in (("Q", "ask"), ("R","reveal"), ("A","answer")):
            if not x[source]:
                continue
            key = prefix+c
            blocks = pages[key]
            require(x["topic"] in blocks, key+" chủ đề")
            if prefix == "Q":
                require(x["title"] in blocks and x["decision"] in blocks, key+" quyết định")
            for node in fragment(cases,c,source):
                if node.tag == "p":
                    require("".join(node.itertext()).replace(" · ", ". ") in blocks, key+" sai văn bản")
                else:
                    grid = tables[key+" data"]
                    equal(grid, source_table(node), key+" sai dữ kiện hoặc đơn vị")
                    inputs[key] = matrix(grid)
            if prefix != "A":
                fields = x["fields"][:x["lock"]] if prefix=="Q" else x["fields"][x["lock"]:]
                expect = [["Đại lượng","Kết quả của bạn","Đơn vị"]]+[[f["label"],"",f["unit"]] for f in fields]
                equal(tables.get(key+" blanks"), expect if fields else None, key+" sai ô trống")
                require(not any(f["label"]+" = " in p for p in blocks for f in x["fields"]), key+" lộ số")
        # Re-evaluate from the actual grid, including the three second-stage tables.
        rows, after = inputs["Q"+c], inputs.get("R"+c,{})
        if c == "P09":
            rows, after = rows | after, {}
        result = manual.CASES[c][2](rows, after)
        values = tables["A"+c+" results"]
        equal(values[0], ["Đại lượng","Kết quả","Đơn vị","Lượt"], c+" cột kết quả")
        for i, ((label,n), field, record) in enumerate(zip(result.items(), x["fields"], values[1:], strict=True)):
            value = manual.display(n)
            equal((label, value), (field["label"],field["answer"]), c+" phép tính")
            equal(record, [label,value,field["unit"],"Chốt" if i<x["lock"] else "Mở sau"], c+" "+label)
        scores[c] = tuple(Fraction(row[1].replace(",", ".")) for row in values[1:])
    from .pins import WORD_TEXT
    equal(digest([pages, jumps, list(tables.items())]), WORD_TEXT, "Word thay đổi ngoài các phép kiểm")
    return inputs, scores
