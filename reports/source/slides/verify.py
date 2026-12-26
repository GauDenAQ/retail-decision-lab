"""Review a saved presentation with only the Python standard library. No Office writes."""
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
URLS = {"https://github.com/GauDenAQ/retail-decision-lab",
        "https://gaudenaq.github.io/retail-decision-lab/"}


def check(value, why):
    if not value:
        raise ValueError(why)


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def check_package(package, allowed=()):
    external = set()
    check(not package.testzip(), "Corrupt ZIP")
    for part in package.namelist():
        check(not part.lower().endswith(".bin"), "Unexpected executable part")
        if part.endswith((".xml", ".rels")):
            raw = package.read(part)
            check(not re.search(rb"(?:[A-Za-z]:[\\/]Users[\\/]|file:///|[A-Za-z]:\\)", raw),
                  f"Local path in {part}")
            xml = ET.fromstring(raw)
            if part.endswith(".rels"):
                external.update(node.get("Target") for node in xml if node.get("TargetMode") == "External")
    check(external == set(allowed), "Unexpected external relationships")


def vi(n, digits=0):
    return f"{n:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


def content(tree):
    return "\n".join(n.text or "" for n in tree.findall(".//{*}t"))


def chart_data():
    entries = read_json("docs/catalog.json")
    scenario = entries["scenarios"][0]
    p01 = read_json("reports/evaluation.json")["projects"]["P01"]
    p04 = next(p for p in entries["projects"] if p["pid"] == "P04")
    stress = sorted((row for row in p04["snapshots"] if row["params"]["capital_each"] == 55),
                    key=lambda row: row["params"]["pd_shock"])
    return [
        [[round(scenario[k]["simulated_net"]) for k in ("repaired", "joint")]],
        [[round(p01["mean"][k]) for k in ("baseline", "greedy", "solve")]],
        [[round(row["result"]["methods"]["solve"]["realized_loss"]) for row in stress]],
        [[151, 196], [198, 167]],  # P09, seed 473, shifts of 0 and −2 hours, EDF.
    ]


def verify(path):
    with ZipFile(path) as ppt:
        check_package(ppt, URLS)
        labels = [n for n in ppt.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        check(len(labels) == 14, "Unexpected slide count")
        slides = {}
        for i in range(1, 15):
            s = ET.fromstring(ppt.read(f"ppt/slides/slide{i}.xml"))
            slides[i] = text = content(s)
            notes = ET.fromstring(ppt.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            check(text.count(NOTICE) == 1 and "[object Object]" not in text, f"Disclosure slide {i}")
            check({"Notes", "Sources"} <= set(content(notes).splitlines()), f"Notes slide {i}")
            check(len(notes.findall(".//{*}buChar")) >= 3, f"Notes bullets slide {i}")
            check(len(s.findall(".//{*}tbl")) == int(i in {3, 4, 6, 7, 9, 11, 12, 13}), f"Table {i}")
            check(len(s.findall(".//{*}chart")) == int(i in {2, 5, 8, 10}), f"Chart {i}")
        check("49,3%" in slides[2] and "80 lượt chạy" in slides[3], "Campaign and out-of-sample scope")
        for name in ("million", "ten-million"):
            scale = read_json("reports/scale/" + name + ".json")
            m, r = scale["metrics"], scale["manifest"]
            check(r["state"] == "VERIFIED" and m["violations"] == r["exit_code"] == 0,
                  "Scale evidence not verified")
            for number in (vi(m["n"]), vi(m["feasible_edges"]), vi(r["wall_s"], 1),
                           vi(r["resources"]["process_peak_MiB"], 1)):
                check(number in slides[12], "Scale comparison " + number)
        books = [n for n in ppt.namelist() if n.endswith(".xlsx")]
        check(len(books) == 4, "Expected four internal workbooks")
        for index, expected in enumerate(chart_data(), 1):
            chart = ET.fromstring(ppt.read(f"ppt/slides/charts/chart{index}.xml"))
            cache = [[float(v.text) for v in series.findall(".//{*}val//{*}pt/{*}v")]
                     for series in chart.findall(".//{*}ser")]
            check(cache == expected, f"Chart {index} differs from source")
            with ZipFile(io.BytesIO(ppt.read(books[index - 1]))) as xlsx:
                check_package(xlsx)
                xml = ET.fromstring(xlsx.read("xl/worksheets/sheet1.xml"))
                cells = {c.get("r"): c.findtext("{*}v") for c in xml.findall(".//{*}c")}
                source = cells["A" + str(len(expected[0]) + 3)]
                check(NOTICE in source and source.startswith("Source."), f"Workbook {index} source")
                for col, series in zip("BD", expected):
                    values = [float(cells[f"{col}{j + 2}"]) for j in range(len(series))]
                    check(values == series, f"Workbook {index} data")
    print(NOTICE)
    print("14 slides with notes, 8 native tables, 4 native charts with matching workbooks")
    print(f"SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "Retail_Decision_Lab.pptx")
