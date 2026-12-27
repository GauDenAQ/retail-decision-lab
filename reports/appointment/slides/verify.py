"""Đọc bản trình chiếu và các nguồn đã ghi dấu. Không chạy thử nghiệm."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def require(condition, where):
    if not condition:
        raise ValueError(f"Không khớp tại {where}")


def txt(element):
    return "".join(t.text or "" for t in element.findall(".//{*}t"))


def verify(folder):
    data = json.loads((folder / "manifest.json").read_bytes())
    ppt = folder / "Appointment_Brief.pptx"
    require(data["notice"] == NOTICE, "notice")
    require(sha256(ppt.read_bytes()).hexdigest() == data["deck_sha256"], ppt.name)
    files = data["normalized_sha256_lf"]
    require(len(files) == 10, "sources")
    for name, digest in files.items():
        p = (ROOT / name).resolve()
        require(any(p.is_relative_to(ROOT / base) for base in (
            "reports/appointment/trial", "reports/appointment/incident",
            "research/appointment_trial", "quality/appointment_review")), name)
        require(sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest, name)
    require(len(data["pages"]) == 14, "pages")
    charts = []
    tables = cells = 0
    with ZipFile(ppt) as package:
        names = package.namelist()
        require(package.testzip() is None, "PPTX")
        require(sum(p.startswith("ppt/slides/slide") and p.endswith(".xml") for p in names) == 14, "slides")
        masters = [p for p in names if p.startswith("ppt/slideMasters/slideMaster") and p.endswith(".xml")]
        require(sum(NOTICE in txt(ET.fromstring(package.read(k))) for k in masters) == 2, "masters")
        for i, p in enumerate(data["pages"], 1):
            slide = ET.fromstring(package.read(f"ppt/slides/slide{i}.xml"))
            note = ET.fromstring(package.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            require(i == p["page"] and p["title"].replace("\n", "") in txt(slide)
                    and p["subtitle"] in txt(slide), i)
            require(p["sources"] and all(ref in txt(note) for ref in p["sources"]), i)
            found = []
            for table in slide.findall(".//{*}tbl"):
                rows = [[txt(c) for c in row.findall("{*}tc")] for row in table.findall("{*}tr")]
                found.append(rows)
                tables += 1
                cells += sum(len(r) for r in rows)
            require(found == p["tables"], i)
            require(len(slide.findall(".//{*}chart")) == len(p["charts"]), i)
            charts.extend(p["charts"])
        parts = sorted(k for k in names if "/charts/chart" in k and k.endswith(".xml"))
        books = [k for k in names if k.endswith(".xlsx")]
        require((tables, cells, len(charts), len(parts), len(books)) == (9, 171, 2, 2, 2), "counts")
        for part, chart in zip(parts, charts):
            xml = ET.fromstring(package.read(part))
            require([int(v.text) for v in xml.findall(".//{*}val//{*}pt/{*}v")] == chart["values"], part)
            require([v.text for v in xml.findall(".//{*}cat//{*}pt/{*}v")] == chart["labels"], part)
        pending = {chart["source"]: chart["values"] for chart in charts}
        for part in books:
            with ZipFile(BytesIO(package.read(part))) as wb:
                sheet = ET.fromstring(wb.read("xl/worksheets/sheet1.xml"))
                require(NOTICE in txt(sheet), part)
                source = next(k for k in pending if k in txt(sheet))
                values = [int(c.find("{*}v").text) for c in sheet.findall(".//{*}c")
                          if c.get("r", "").startswith("B") and c.get("r") != "B1"]
                require(values == pending.pop(source), part)
    print(json.dumps({"notice": NOTICE, "slides": 14, "tables": tables, "cells": cells,
                      "charts": len(charts), "sources": len(files),
                      "sha256": data["deck_sha256"]}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("verify.py [folder]")
    verify(Path(sys.argv[1]) if len(sys.argv) == 2 else HERE)
