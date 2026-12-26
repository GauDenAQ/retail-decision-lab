"""Review a saved presentation with only the Python standard library. No Office writes."""

import csv
import hashlib
import io
import json
from math import isclose
import re
from statistics import fmean
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
URLS = {
    "https://github.com/GauDenAQ/retail-decision-lab",
    "https://gaudenaq.github.io/retail-decision-lab/",
    "https://gaudenaq.github.io/retail-decision-lab/#results",
}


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
            check(
                not re.search(rb"(?:[A-Za-z]:[\\/]Users[\\/]|file:///|[A-Za-z]:\\)", raw),
                f"Local path in {part}",
            )
            xml = ET.fromstring(raw)
            if part.endswith(".rels"):
                external.update(
                    node.get("Target") for node in xml if node.get("TargetMode") == "External"
                )
    check(external == set(allowed), "Unexpected external relationships")


def vi(n, digits=0):
    return f"{n:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


def content(tree):
    return "\n".join(n.text or "" for n in tree.findall(".//{*}t"))


def mean_row(report, method, key="kpi"):
    return fmean(run["methods"][method][key] for run in report["runs"])


def appendix_data():
    with (ROOT / "reports/extended/summary.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    identifiers = ["P13", "P14", "P15", "P16"]
    check([row["project"] for row in rows] == identifiers, "Extension comparison order")
    check(
        [row["comparator"] for row in rows] == ["buffered", "baseline", "planned", "baseline"],
        "Check comparator names in the appendix",
    )
    by_id = {}
    for row in rows:
        pid = row["project"]
        report = read_json(f"reports/extended/{pid}.json")
        check(
            report["state"] == "VERIFIED" and report["code_hash"] == row["version"],
            "Invalid assessment version for " + pid,
        )
        check(row["notice"] == NOTICE and len(report["runs"]) == 5, "Missing observations " + pid)
        check(
            all(
                run["violations"] == 0 and run["meta"]["n"] == int(row["n"])
                for run in report["runs"]
            ),
            "Invalid trial " + pid,
        )
        check(
            [r["meta"]["seed"] for r in report["runs"]] == list(map(int, row["seeds"].split())),
            "Seed mismatch " + pid,
        )
        comp = row["comparator"]
        paired = report["paired"][comp]
        delta = mean_row(report, "solve") - mean_row(report, comp)
        for k, v in (
            ("lower", paired["ci95"][0]),
            ("upper", paired["ci95"][1]),
            ("delta", delta),
            ("baseline", mean_row(report, "baseline")),
            ("solve", mean_row(report, "solve")),
            ("comparator_mean", mean_row(report, comp)),
        ):
            check(isclose(float(row[k]), v, abs_tol=1e-8), "Incorrect comparison in " + pid)
        by_id[pid] = report
    return by_id


def check_appendix(ppt, slides, ext):
    check("80 lượt" in slides[15] and "20 lượt" in slides[15], "Separate evaluation samples")
    check(
        "16 bài" in slides[15] and b"/#results" in ppt.read("ppt/slides/_rels/slide15.xml.rels"),
        "Link to the results page",
    )
    for pid, method in zip(ext, ["buffered", "baseline", "planned", "baseline"]):
        stats = ext[pid]["paired"][method]
        units = 1000 if pid == "P13" else 1
        interval = " đến ".join(vi(value / units, 2) for value in stats["ci95"])
        check(
            pid in slides[15]
            and interval in slides[15]
            and vi(stats["mean"] / units, 2) in slides[15],
            "Missing paired estimate " + pid,
        )
    p13 = ext["P13"]
    for key in ("baseline", "buffered"):
        check(vi(abs(p13["paired"][key]["mean"]) / 1000, 2) in slides[16], "P13 comparison")
    for key in ("solve", "buffered"):
        check(vi(mean_row(p13, key, "shortage_bundles"), 1) in slides[16], "P13 service quality")
    check(
        p13["paired"]["baseline"]["wins"] == p13["paired"]["buffered"]["losses"] == 5,
        "P13 reversal",
    )
    p14 = ext["P14"]["paired"]["baseline"]
    check(p14["ci95"][0] < 0 < p14["ci95"][1] and "bất định" in slides[15], "P14 uncertainty")
    tables = ET.fromstring(ppt.read("ppt/slides/slide17.xml")).findall(".//{*}tbl")
    for table, pid, fields, methods, decimals in (
        (tables[0], "P15", ("true_alerts", "false_alerts", "missed"), ("planned", "solve"), 1),
        (tables[1], "P16", ("benefit", "spend", "kpi"), ("baseline", "solve"), 2),
    ):
        rows = table.findall("{*}tr")[1:]
        check(len(rows) == len(fields), "Unexpected appendix row count " + pid)
        for element, field in zip(rows, fields):
            cells = [content(cell) for cell in element.findall("{*}tc")[1:]]
            values = [vi(mean_row(ext[pid], m, field), decimals) for m in methods]
            check(cells == values, "Incorrect measure " + pid + "/" + field)
    check(vi(mean_row(ext["P15"], "solve", "missed_ineligible"), 1) in slides[17], "P15 exclusions")
    check(vi(mean_row(ext["P16"], "solve", "delay_loss"), 2) in slides[17], "P16 benefit delay")


def chart_data(ext):
    entries = read_json("docs/catalog.json")
    scenario = entries["scenarios"][0]
    p01 = read_json("reports/evaluation.json")["projects"]["P01"]
    p04 = next(p for p in entries["projects"] if p["pid"] == "P04")
    stress = sorted(
        (row for row in p04["snapshots"] if row["params"]["capital_each"] == 55),
        key=lambda row: row["params"]["pd_shock"],
    )
    return [
        [[round(scenario[k]["simulated_net"]) for k in ("repaired", "joint")]],
        [[round(p01["mean"][k]) for k in ("baseline", "greedy", "solve")]],
        [[round(row["result"]["methods"]["solve"]["realized_loss"]) for row in stress]],
        [[151, 196], [198, 167]],  # P09, seed 473, shifts of 0 and −2 hours, EDF.
        [[round(-mean_row(ext["P13"], k)) for k in ("baseline", "solve", "buffered")]],
    ]


def verify(path):
    with ZipFile(path) as ppt:
        check_package(ppt, URLS)
        labels = [n for n in ppt.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        check(len(labels) == 17, "Unexpected slide count")
        slides = {}
        for i in range(1, 18):
            s = ET.fromstring(ppt.read(f"ppt/slides/slide{i}.xml"))
            slides[i] = text = content(s)
            notes = ET.fromstring(ppt.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            check(
                text.count(NOTICE) == 1 and "[object Object]" not in text, f"Disclosure slide {i}"
            )
            check({"Notes", "Sources"} <= set(content(notes).splitlines()), f"Notes slide {i}")
            check(len(notes.findall(".//{*}buChar")) >= 3, f"Notes bullets slide {i}")
            expected_tables = 2 if i == 17 else int(i in {3, 4, 6, 7, 9, 11, 12, 13, 15})
            check(len(s.findall(".//{*}tbl")) == expected_tables, f"Table {i}")
            check(len(s.findall(".//{*}chart")) == int(i in {2, 5, 8, 10, 16}), f"Chart {i}")
        check(
            "49,3%" in slides[2] and "80 lượt chạy" in slides[3], "Campaign and out-of-sample scope"
        )
        ext = appendix_data()
        check_appendix(ppt, slides, ext)
        for name in ("million", "ten-million"):
            scale = read_json("reports/scale/" + name + ".json")
            m, r = scale["metrics"], scale["manifest"]
            check(
                r["state"] == "VERIFIED" and m["violations"] == r["exit_code"] == 0,
                "Scale evidence not verified",
            )
            for number in (
                vi(m["n"]),
                vi(m["feasible_edges"]),
                vi(r["wall_s"], 1),
                vi(r["resources"]["process_peak_MiB"], 1),
            ):
                check(number in slides[12], "Scale comparison " + number)
        books = [n for n in ppt.namelist() if n.endswith(".xlsx")]
        check(len(books) == 5, "Expected five internal workbooks")
        for index, expected in enumerate(chart_data(ext), 1):
            chart = ET.fromstring(ppt.read(f"ppt/slides/charts/chart{index}.xml"))
            cache = [
                [float(v.text) for v in series.findall(".//{*}val//{*}pt/{*}v")]
                for series in chart.findall(".//{*}ser")
            ]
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
    print("17 slides with notes, 11 native tables, 5 native charts with matching workbooks")
    print(f"SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    verify(
        Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "Retail_Decision_Lab.pptx"
    )
