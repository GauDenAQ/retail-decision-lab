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

sys.path.insert(0, str(ROOT))
from quality.adaptive.verify import verify_folder

PROJECT = "https://github.com/GauDenAQ/retail-decision-lab"
DEMO = "https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves"
URLS = {PROJECT, DEMO, PROJECT + "/blob/main/adaptive/REPORT.md"}
GROUPS = ("pricing", "deposits", "reserves", "shifts", "refill")
MODES = ("base", "shift", "reversal")
NAMES = ("P02", "P03", "P04", "P09", "P13")
TABLES = (3, 5, 6, 7, 9, 12, 13, 14)
CHARTS = (2, 4, 8, 10, 11)
SECONDS = (20, 35, 45, 40, 75, 50, 45, 40, 35, 40, 35, 35, 40, 30, 35)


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
                not re.search(
                    rb"(?:[A-Za-z]:[\\/]Users[\\/]|file:///|[A-Za-z]:\\)", raw
                ),
                f"Local path in {part}",
            )
            xml = ET.fromstring(raw)
            if part.endswith(".rels"):
                external.update(
                    node.get("Target")
                    for node in xml
                    if node.get("TargetMode") == "External"
                )
    check(external == set(allowed), "Unexpected external relationships")


def vi(n, digits=0):
    return f"{n:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


def content(tree):
    return "\n".join(n.text or "" for n in tree.findall(".//{*}t"))

def checked_bytes(path):
    return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")


def close(actual, expected, label, atol=1e-7, rtol=1e-9):
    check(isclose(actual, expected, rel_tol=rtol, abs_tol=atol), str(label))


def compare_stats(x, y, label):
    for field in ("mean", "wins", "ties", "losses"):
        close(x[field], y[field], label)
    if x["ci95"] is None or y["ci95"] is None:
        check(x["ci95"] == y["ci95"], label)
        return
    for l, r in zip(x["ci95"], y["ci95"]):
        close(l, r, label)


def evidence():
    result = verify_folder(ROOT / "adaptive")
    check(result["verified"] and result["seed_clusters"] == 500, "CSV review")
    summary = read_json("adaptive/summary.json")
    audit = read_json("quality/crosscheck/verified.json")
    issue = read_json("repair/deposits/incident.json")
    dev = read_json("repair/deposits/development.json")
    for d in (summary, audit, issue, dev):
        check(d["disclaimer"] == NOTICE, "Missing disclosure")
    check(audit["max_abs_score_error"] < 1e-7, "Score discrepancy")
    check(audit["complete"] and audit["records"] == 1500 and audit["clusters"] == 500, "Incomplete review")
    check(summary["rows"] == audit["scores"] == 8700, "Wrong score count")
    check(set(summary["studies"]) == set(audit["studies"]) == set(GROUPS), "Study set")
    for k in GROUPS:
        s, a = (t["studies"][k] for t in (summary, audit))
        check(all(s[f] == a[f] for f in ("source", "unit", "n")), k + " provenance")
        close(s["holm_p"], a["holm_p"], k + " Holm", 0, 2e-7)
        for field in ("primary", "worst"):
            compare_stats(s[field], a[field], k + field)
        for m in MODES:
            sub, independent = (t["scenarios"][m] for t in (s, a))
            check(set(sub["means"]) == set(independent["means"]), k)
            for method, mean in sub["means"].items():
                indicators = sub["indicators"][method]
                check(indicators["mean"]["violations"] == 0, k + " hard constraint")
                close(mean, independent["means"][method], k)
                close(mean, indicators["mean"]["score"], k)
                check(indicators["negative_scores"] == independent["negative_scores"][method], k)
                for ident, val in independent["indicators"][method].items():
                    close(val, indicators["mean"][ident], k + "." + ident)
                if k == "refill":
                    # Recompute the two operational counts that the crosscheck quotes as costs.
                    x = indicators["mean"]
                    close(x["trips"] * 25, x["transport_k"], "Trips")
                    close(x["shortage_bundles"] * 12, x["shortage_cost_k"], "Shortage")
                    close(-mean, x["transport_k"] + x["holding_k"] + x["shortage_cost_k"]
                          + x["terminal_cost_k"], "Cost sign")
                if method != "candidate":
                    compare_stats(sub["paired"][method], independent["paired"][method], k + m + method)
    check(issue["stage"] == "quarantined_regression" and issue["seed"] == 135912259, "Quarantine")
    check(issue["planning_objectives_only"], "Mixed results")
    failed = issue["programs"]["reference"]
    old, new = failed["original"], failed["price_join"]
    extra = audit["excluded_initial_deposits"]
    check(old["reported_gap"] == 0 and old["solver_success"] and failed["original_rejection"], "Incident")
    check(extra["rejected"] and new["objective_k"] > extra["challenger"] > extra["reference"], "Counterexample")
    close(extra["reference"], old["recomputed_k"], "Rejected result")
    close(old["bound_k"], new["objective_k"], "Bound")
    close(failed["presolve_off"]["recomputed_k"], new["objective_k"], "Repair")
    close(failed["objective_change_k"], new["objective_k"] - old["recomputed_k"], "Difference")
    check(dev["seeds"] == 30 and dev["scores_checked"] == 540, "Development set")
    check(all(dev[f] == 0 for f in ("objectives_changed", "scores_changed",
                                     "failed_original_audits", "decision_rows_changed")), "Regression")
    sample = {}
    rows = csv.DictReader(io.StringIO(checked_bytes("adaptive/observations.csv").decode("utf-8-sig")))
    for row in rows:
        check(row["seed"] != "135912259", "Excluded incident found")
        if row["study"] == "reserves":
            obs = sample.setdefault(row["seed"], {}).setdefault(row["scenario"], {})
            obs[row["method"]] = float(row["score"])
    worst_seed = min(sample, key=lambda i: fmean(
        c["candidate"] - c["reference"] for c in sample[i].values()
    ))
    check(worst_seed == "810547523", "Demo seed changed")
    return dict(disclaimer=NOTICE, studies=summary["studies"], seed=worst_seed,
                sample=sample[worst_seed], incident=failed, alternative=extra, dev={
                    "scores": dev["scores_checked"], "seeds": dev["seeds"]})


def signed(n, digits):
    return ("+" if n > 0 else "") + vi(n, digits)


def review_tables(archive, data):
    def tbl(slide):
        tree = ET.fromstring(archive.read(f"ppt/slides/slide{slide}.xml"))
        return [
            [content(cell) for cell in row.findall("{*}tc")]
            for row in tree.findall(".//{*}tbl/{*}tr")
        ][1:]

    studies = data["studies"]
    main = tbl(3)
    for i, k in enumerate(GROUPS):
        s, p = studies[k], studies[k]["primary"]
        check(main[i][0].startswith(NAMES[i]), "Row order")
        check(main[i][2:] == [
            signed(p["mean"], 2), " đến ".join(vi(x, 2) for x in p["ci95"]),
            "< 0,0001" if s["holm_p"] < .0001 else vi(s["holm_p"], 4)
        ], "Main inference " + k)
    for j, (table, source) in enumerate(((tbl(5), data["sample"]), (tbl(9), {
        m: studies["pricing"]["scenarios"][m]["means"] for m in MODES
    }))):
        vals = [[source[m][a] for a in ("reference", "candidate")] for m in MODES]
        if j == 0:
            vals.append([fmean(col) for col in zip(*vals)])
        expect = [[vi(a, 2), vi(b, 2), signed(b - a, 2)] for a, b in vals]
        check([r[1:] for r in table] == expect, "Demo or pricing table")
    issue = data["incident"]
    price = issue["price_join"]
    objectives = [issue["original"]["recomputed_k"], data["alternative"]["challenger"], price["objective_k"]]
    check([r[1] for r in tbl(6)] == [vi(x, 2) for x in objectives], "Quarantined values")
    check(vi(data["alternative"]["difference"], 2) in tbl(6)[1][2], "Feasible counterexample")
    for field in ("pairs", "priced"):
        check(vi(price["work"][field]) in tbl(7)[0][2], "Effort")
    check(vi(price["original_audit_leaves"]) in tbl(7)[1][2], "Audit count")
    inventory = studies["refill"]["scenarios"]["shift"]["indicators"]
    for row, method in zip(tbl(12), ("reference", "candidate", "simple")):
        values = inventory[method]["mean"]
        check(row[1:] == [vi(-values["score"], 2), vi(values["trips"], 2),
              vi(values["shortage_bundles"], 2), vi(100 * values["fill_rate"], 2) + "%"], "Costs + service")
    for row, k in zip(tbl(13), ("pricing", "reserves", "shifts")):
        b, s, r = [studies[k]["scenarios"][m]["paired"]["reference"]["mean"] for m in MODES]
        z = (b + r) / 2
        pct = 100 * z / (z - s)
        close(z * (1 - pct / 100) + s * pct / 100, 0.0, "Sensitivity root")
        check(0 < pct < 100 and row[1:] == [signed(z, 2), signed(s, 2), vi(pct, 2) + "%",
              "Trên mức hòa" if s > 0 else "Dưới mức hòa"], "Sensitivity")


def chart_data(studies):
    both = ("reference", "candidate")

    def at(k, m, method):
        return studies[k]["scenarios"][m]["indicators"][method]

    yield (["Biểu phí", "Tái tục", "Dự phòng", "Đổi ca", "Tiếp quỹ"],
           [[studies[k][f]["wins"] for k in GROUPS] for f in ("primary", "worst")])
    yield (["Không đệm", "Đệm 5%", "Theo vùng", "Đệm 10%"],
           [[round(100 * at("reserves", m, a)["mean"]["over_count"])
             for a in ("baseline", "reference", "candidate", "fixed_10")] for m in MODES[:2]])
    yield (["Cơ sở", "Giảm đều", "Kỳ dài mất giá"],
           [[at("deposits", m, a)["negative_scores"] for m in MODES] for a in both])
    yield (["Cơ sở", "Đến sớm", "Dồn cuối ngày"],
           [[round(at("shifts", m, a)["mean"]["on_time"], 2) for m in MODES] for a in both])
    yield (["Cầu gốc", "Cầu còn 40%", "Cầu bật tăng"],
           [[round(-at("refill", m, a)["mean"]["score"], 2) for m in MODES] for a in both])


def review_charts(ppt, studies):
    check(sum(f.endswith(".xlsx") for f in ppt.namelist()) == 5, "Workbook count")
    for index, (categories, expected) in enumerate(chart_data(studies), 1):
        chart = ET.fromstring(ppt.read(f"ppt/slides/charts/chart{index}.xml"))
        series = chart.findall(".//{*}ser")
        values = [
            [float(v.text) for v in s.findall(".//{*}val//{*}pt/{*}v")] for s in series
        ]
        check(values == expected, f"Chart {index} differs from source")
        rels = ET.fromstring(ppt.read(f"ppt/slides/charts/_rels/chart{index}.xml.rels"))
        books = [
            r.get("Target", "").lstrip("/")
            for r in rels
            if r.get("Target", "").endswith(".xlsx")
        ]
        check(len(books) == 1, "Missing chart workbook")
        with ZipFile(io.BytesIO(ppt.read(books[0]))) as xlsx:
            check_package(xlsx)
            xml = ET.fromstring(xlsx.read("xl/worksheets/sheet1.xml"))
            shared = [
                content(s) for s in ET.fromstring(xlsx.read("xl/sharedStrings.xml"))
            ]
            cells = {}
            for c in xml.findall(".//{*}c"):
                raw = c.findtext("{*}v")
                cells[c.get("r")] = shared[int(raw)] if c.get("t") == "s" else raw
            note = cells["A" + str(len(categories) + 3)]
            check(
                NOTICE in note
                and note.startswith("Source.")
                and "adaptive/summary.json" in note,
                f"Workbook {index} source",
            )
            for label, col, s, data in zip("AC", "BD", series, expected):
                check(
                    s.findtext(".//{*}tx//{*}pt/{*}v") == cells[col + "1"],
                    "Series title",
                )
                check(
                    [v.text for v in s.findall(".//{*}cat//{*}pt/{*}v")] == categories,
                    f"Chart {index} labels",
                )
                check(
                    [cells[f"{label}{j + 2}"] for j in range(len(categories))]
                    == categories,
                    f"Workbook {index} labels",
                )
                check(
                    [float(cells[f"{col}{j + 2}"]) for j in range(len(data))] == data,
                    f"Workbook {index} data",
                )
                check(
                    s.findtext(".//{*}val//{*}f")
                    == f"'Chart Data'!${col}$2:${col}${len(data) + 1}",
                    f"Workbook {index} formula",
                )


def review_notes(notes, slide):
    body = next(s for s in notes.findall(".//{*}sp") if s.find(".//{*}ph[@type='body']") is not None)
    paras = body.findall("{*}txBody/{*}p")
    words = [content(p) for p in paras]
    check(words[0] == "Notes" and "Sources" in words, f"Heading {slide}")
    j = words.index("Sources")
    check(j >= 6 and len(words) >= j + 3, f"Cue/source count {slide}")
    check(words[j - 2:j] == ["", ""], f"Blank lines {slide}")
    for h in (0, j):
        check(paras[h].find(".//{*}rPr").get("b") == "1", f"Bold heading {slide}")
        check(paras[h].find(".//{*}buChar") is None, f"Heading bullet {slide}")
    for i, paragraph in enumerate(paras):
        if i in (0, j - 2, j - 1, j):
            continue
        check(words[i] and paragraph.find(".//{*}buChar") is not None, f"Bullet {slide}")
    check(words[1].startswith(str(SECONDS[slide - 1]) + " giây. "), f"Duration {slide}")
    check(any(re.search(r"\.(md|py|json|csv)\b", t) for t in words[j + 1:]), f"Sources {slide}")
    for line in words[j + 1:]:
        if line.startswith("https:"):
            continue
        filename = re.match(r"([\w./-]+\.(?:md|py|json|csv))\b", line)
        if filename:
            check((ROOT / filename.group(1)).is_file(), f"Missing source slide {slide}")


def verify(path, data):
    with ZipFile(path) as ppt:
        check_package(ppt, URLS)
        check(sum(SECONDS) == 600, "Talk length")
        check(sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n)) for n in ppt.namelist()) == 15,
              "Unexpected slide count")
        slides = {}
        for i in range(1, 16):
            s = ET.fromstring(ppt.read(f"ppt/slides/slide{i}.xml"))
            slides[i] = text = content(s)
            notes = ET.fromstring(ppt.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            check(text.count(NOTICE) == 1 and "[object Object]" not in text, f"Disclosure {i}")
            review_notes(notes, i)
            check(len(s.findall(".//{*}tbl")) == int(i in TABLES), f"Table {i}")
            check(len(s.findall(".//{*}chart")) == int(i in CHARTS), f"Chart {i}")
            for t in s.findall(".//{*}tbl"):
                check(bool(t.findall(".//{*}tc")), "Empty table")
        check("500" in slides[3] and "1.500" in slides[3] and "8.700" in slides[14], "Sample")
        check(data["seed"] in slides[5] and "135912259" in slides[6], "Seed labels")
        check("186" in slides[6] and "540" in slides[7], "Quarantine")
        for slide, key, mode, field in (
            (2, "reserves", "primary", "mean"), (2, "reserves", "worst", "mean"),
            (11, "refill", "primary", "mean"), (9, "pricing", "primary", "mean")
        ):
            check(vi(abs(data["studies"][key][mode][field]), 2) in slides[slide], f"Callout {slide}")
        review_tables(ppt, data)
        review_charts(ppt, data["studies"])
    print(NOTICE)
    print("8700 scores, 500 seed clusters, 5 studies, t intervals and Holm rechecked")
    print("15 slides, 600s, 8 native tables, 5 native charts with matching workbooks")
    print(f"SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    checked = evidence()
    if sys.argv[1:] == ["--evidence"]:
        print(json.dumps(checked, allow_nan=False))
    else:
        verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("Adaptive_Brief.pptx"),
               checked)
