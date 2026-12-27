"""Read back the rendered deck's native text, notes, tables and chart data."""
import io
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

FOLDER = Path(__file__).resolve().parent
stage = Path(sys.argv[1]) if len(sys.argv) > 1 else None
folder = stage / "output" if stage else FOLDER
deck = folder / "Shift_Brief.pptx"
m = json.loads((folder / "manifest.json").read_bytes())
if stage:
    drafted = json.loads((stage / "content.json").read_bytes())
    assert sha256(deck.read_bytes()).hexdigest() == json.loads(
        (stage / "validation.json").read_bytes())["finalSha256"]

for rel, digest in m["sources_sha256_lf"].items():
    payload = (FOLDER.parents[2] / rel).read_bytes()
    assert sha256(payload if rel.endswith(".zip") else payload.replace(b"\r\n", b"\n")).hexdigest() == digest, rel


def strings(node):
    return "".join(t.text or "" for t in node.findall(".//{*}t"))


def privacy(z):
    for f in z.namelist():
        if f.endswith((".xml", ".rels")):
            raw = z.read(f)
            assert not re.search(rb'(?i)[a-z]:[\\/](?:Users|Full Project)|file:///|TargetMode="External"', raw), f


with ZipFile(deck) as zipfile:
    privacy(zipfile)
    assert len(m["slides"]) == len([x for x in zipfile.namelist() if re.fullmatch(
        r"ppt/slides/slide\d+\.xml", x)]) == 16
    charts = tables = cells = 0
    for item in m["slides"]:
        i = item["page"]
        slide = ET.fromstring(zipfile.read(f"ppt/slides/slide{i}.xml"))
        text = strings(slide)
        for value in [item["title"], item["subtitle"], m["notice"], *item["annotations"]]:
            assert value.replace("\n", "") in text, (i, value)
        ns = ET.fromstring(zipfile.read(f"ppt/notesSlides/notesSlide{i}.xml"))
        body = next(node for node in ns.findall(".//{*}sp") if node.find(
            ".//{*}ph[@type='body']") is not None)
        paras = body.findall(".//{*}p")
        notes = list(map(strings, paras))
        j = notes.index("Sources")
        assert notes[0] == "Notes" and notes[j-2:j] == ["", ""]
        assert notes[j+1:] == item["sources"] and j > 3
        assert all(paras[k].find(".//{*}rPr[@b='1']") is not None for k in (0, j))
        assert all(p.find(".//{*}buChar") is not None for p in paras[1:j-2] + paras[j+1:])
        if stage:
            assert notes[1:j-2] == drafted["content"][i-1]["cues"]
        if i == 6:
            assert all(term in strings(body) for term in ("19730", "reference", "screen", "2.037.058"))
        if i == 12:
            assert "2,045229642132703" in strings(body) and "xấp xỉ 2,04523" in text
        rows = [[[strings(c) for c in r.findall("{*}tc")] for r in t.findall("{*}tr")]
                for t in slide.findall(".//{*}tbl")]
        assert rows == item["tables"], i
        tables += len(rows)
        cells += sum(len(r) for t in rows for r in t)
        assert len(slide.findall(".//{*}chart")) == len(item["charts"])
        for chart in item["charts"]:
            charts += 1
            area = ET.fromstring(zipfile.read(f"ppt/slides/charts/chart{charts}.xml"))
            series = area.findall(".//{*}ser")
            assert len(series) == len(chart["series"])
            for node, src in zip(series, chart["series"]):
                assert node.find("{*}tx//{*}v").text == src["name"]
                assert [t.text for t in node.findall("{*}cat//{*}v")] == chart["categories"]
                assert [float(t.text) for t in node.findall("{*}val//{*}v")] == src["values"]
            suffix = charts if charts > 1 else ""
            with ZipFile(io.BytesIO(zipfile.read(f"ppt/slides/charts/embeddings/package{suffix}.xlsx"))) as book:
                privacy(book)
                sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
                lookup = [strings(n) for n in ET.fromstring(book.read("xl/sharedStrings.xml"))]
                saved = {c.get("r"): c.find("{*}v").text for c in sheet.findall(".//{*}c")
                         if c.find("{*}v") is not None}
                for index, series in enumerate(chart["series"]):
                    x, y = chr(65+2*index), chr(66+2*index)
                    for k, label in enumerate(chart["categories"], 2):
                        assert lookup[int(saved[x+str(k)])] == label
                        assert float(saved[y+str(k)]) == series["values"][k-2]
                assert saved["A" + str(len(chart["categories"])+3)] == (
                    "Nguồn từ " + chart["source"] + "\n" + m["notice"])
    assert tables == 9 and charts == 3
    print(m["notice"])
    print("16 slides and notes,", tables, "tables,", cells, "cells,", charts, "charts and workbooks.")
    print("SHA-256", sha256(deck.read_bytes()).hexdigest())
