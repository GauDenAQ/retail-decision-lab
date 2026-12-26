"""Cross-check published figures and verify that selected corruptions are rejected."""

import argparse
import csv
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from statistics import fmean
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document

import build


def ensure(predicate, message):
    if not predicate:
        raise ValueError(message)


def check_appendix(doc, rendered):
    source = build.ROOT / "reports/extended/summary.csv"
    with source.open(encoding="utf-8-sig") as fd:
        summary = {r["project"]: r for r in csv.DictReader(fd)}
    ensure(len(summary) == 4, "Expected four additional projects")
    evidence = {pid: build.read(item["evidence"]) for pid, item in summary.items()}
    for pid, row in zip(sorted(summary), doc.tables[-1].rows[1:], strict=True):
        facts = summary[pid]
        expected = [
            build.num(float(facts["comparator_mean"])),
            build.num(float(facts["solve"])),
            build.num(float(facts["delta"]), signed=True),
            " / ".join(facts[k] for k in ("wins", "ties", "losses")),
        ]
        ensure(pid in row.cells[0].text, pid)
        ensure([c.text for c in row.cells[1:]] == expected, pid)
        if rendered:
            line = next(t for t in rendered.splitlines() if t.strip().startswith(pid + " "))
            ensure(all(value in line for value in expected[:3]), pid)
            ensure("".join(line.split()).endswith(expected[3].replace(" ", "")), pid)

    def avg(pid, method, key):
        return fmean(row["methods"][method][key] for row in evidence[pid]["runs"])

    def details(pid, text):
        start = text.index(pid + ". ")
        next_id = f"P{int(pid[1:]) + 1}. "
        end = text.index(next_id) if next_id in text else len(text)
        return text[start:end]

    expected = {
        "P13": ["cả năm lượt", build.num(-float(summary["P13"]["delta"]), 1)],
        "P14": [build.num(float(summary["P14"][key])) for key in ("lower", "upper")],
        "P15": [build.num(avg("P15", method, key), 1)
                for method in ("planned", "solve") for key in ("missed", "false_alerts")],
        "P16": [build.num(avg("P16", method, "delay_loss")) for method in ("baseline", "solve")],
    }
    texts = [" ".join(para.text for para in doc.paragraphs)]
    if rendered:
        texts.append(" ".join(rendered.split()))
    for text in texts:
        ensure(all(s in text for s in ("80 lượt", "20 lượt", "lên 100")), "Check run counts")
        for pid, items in expected.items():
            ensure(all(s in details(pid, text) for s in items), f"Check interpretation of {pid}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout", type=Path, help="Optional UTF-8 output from pdftotext -layout")
    args = parser.parse_args()
    ev, _, _ = build.load()
    buf = (build.ROOT / "reports/Retail_Decision_Lab.docx").read_bytes()
    doc = Document(BytesIO(buf))
    ensure(len(doc.tables) == 7, "Expected seven tables")
    ensure(not doc.core_properties.author and not doc.core_properties.last_modified_by, "Author")
    ensure(doc.sections[0].header.paragraphs[0].text == build.DISCLAIMER, "Missing notice")
    with ZipFile(BytesIO(buf)) as z:
        ensure(z.testzip() is None, "Invalid ZIP data")
        blob = b"".join(z.read(n) for n in z.namelist())
        for token in (b"file://", b"localhost", b"AppData", b"python-docx"):
            ensure(token not in blob, f"Inspect package for {token}")
    if args.layout:
        pages = [p for p in args.layout.read_text(encoding="utf-8").split("\f") if p.strip()]
        ensure(len(pages) == 6, "Inspect layout change")
        ensure(all(build.DISCLAIMER in p for p in pages), "Missing notice in rendered pages")
    check_appendix(doc, pages[5] if args.layout else None)
    for pid, row in zip(build.PROJECTS, doc.tables[1].rows[1:], strict=True):
        scores = ev[pid]["mean"]
        high = max(v for k, v in scores.items() if k != "solve")
        expected = [
            build.num(scores["baseline"]),
            build.num(high),
            build.num(scores["solve"]),
            build.num(scores["solve"] - high, signed=True),
        ]
        ensure(pid in row.cells[0].text, pid)
        ensure([c.text for c in row.cells[1:]] == expected, pid)
        if args.layout:
            line = next(s for s in pages[1].splitlines() if s.strip().startswith(pid))
            ensure(all(x in line for x in expected), f"Rendered data mismatch in {pid}")
    for label, row in zip(("million", "ten-million"), doc.tables[5].rows[1:], strict=True):
        stream = build.read(f"reports/scale/{label}.json")
        manifest, metrics = stream["manifest"], stream["metrics"]
        blocks = metrics["blocks"]
        ensure(stream["replayed"] == [0, blocks // 2 - 1, blocks - 1], f"Check replay for {label}")
        ensure(metrics["n"] == manifest["config"]["n"], f"Customer count in {label}")
        expected = [
            build.num(metrics["n"], 0), build.num(blocks, 0),
            build.num(manifest["wall_s"], 4),
            build.num(manifest["resources"]["process_peak_MiB"]),
        ]
        ensure([c.text for c in row.cells] == expected, label)
        if args.layout:
            line = next(s for s in pages[4].splitlines() if s.strip().startswith(expected[0]))
            ensure(line.split() == expected, f"Rendered measurements in {label}")
            for keyword in ("FEASIBLE", "50 mã", "6 nhóm", "10.000 khách"):
                ensure(keyword in " ".join(pages[4].split()), keyword)
    old = build.read
    data = old("reports/evaluation.json")
    for name in ("mean", "seed", "violation", "version"):
        bad = deepcopy(data)
        p = bad["projects"]["P07"]
        if name == "mean":
            p["mean"]["solve"] += 10
        elif name == "seed":
            p["runs"][0]["seed"] = -1
        elif name == "violation":
            p["runs"][0]["violations"] = 1
        else:
            p["code_hash"] = "unrelated"
        with patch.object(build, "read", lambda f: bad if f == "reports/evaluation.json" else old(f)):
            try:
                build.load()
            except ValueError:
                continue
            raise AssertionError(f"Accepted corruption in {name}")
    extension = old("reports/extended/P15.json")
    extension["runs"][0]["methods"]["solve"]["kpi"] += 1
    with patch.object(build, "read", lambda f: extension if f == "reports/extended/P15.json" else old(f)):
        try:
            build.load_extended()
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted inconsistent extension summary")
    print("Checked 16 models, 8 measurements and five input errors. Rendered layout:", bool(args.layout))


if __name__ == "__main__":
    main()
