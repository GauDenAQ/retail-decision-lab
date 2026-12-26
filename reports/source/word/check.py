"""Cross-check published figures and verify that selected corruptions are rejected."""

import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document

import build


def ensure(predicate, message):
    if not predicate:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout", type=Path, help="Optional UTF-8 output from pdftotext -layout")
    args = parser.parse_args()
    ev, _, _ = build.load()
    buf = (build.ROOT / "reports/Retail_Decision_Lab.docx").read_bytes()
    doc = Document(BytesIO(buf))
    ensure(len(doc.tables) == 6, "Expected six tables")
    ensure(doc.sections[0].header.paragraphs[0].text == build.DISCLAIMER, "Missing notice")
    with ZipFile(BytesIO(buf)) as z:
        ensure(z.testzip() is None, "Invalid ZIP data")
        blob = b"".join(z.read(n) for n in z.namelist())
        for token in (b"file://", b"localhost", b"AppData", b"python-docx"):
            ensure(token not in blob, f"Inspect package for {token}")
    if args.layout:
        pages = [p for p in args.layout.read_text(encoding="utf-8").split("\f") if p.strip()]
        ensure(len(pages) == 5, "Inspect layout change")
        ensure(all(build.DISCLAIMER in p for p in pages), "Missing notice in rendered pages")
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
    for label, row in zip(("million", "ten-million"), doc.tables[-1].rows[1:], strict=True):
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
            line = next(s for s in pages[-1].splitlines() if s.strip().startswith(expected[0]))
            ensure(line.split() == expected, f"Rendered measurements in {label}")
            for keyword in ("FEASIBLE", "50 mã", "6 nhóm", "10.000 khách"):
                ensure(keyword in " ".join(pages[-1].split()), keyword)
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
    print("Checked 48 scores, 8 measurements and four input errors. Rendered layout:", bool(args.layout))


if __name__ == "__main__":
    main()
