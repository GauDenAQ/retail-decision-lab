"""Review a saved presentation with only the Python standard library. No Office writes."""

import csv
import hashlib
import io
import json
from math import atan, cos, fsum, gamma, isclose, pi, sqrt
import re
from statistics import fmean, stdev
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
URLS = {
    "https://github.com/GauDenAQ/retail-decision-lab",
    "https://gaudenaq.github.io/retail-decision-lab/studio/",
    "https://gaudenaq.github.io/retail-decision-lab/studio/sandbox/",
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


GROUPS = ("capital", "portfolio", "queueing", "retention", "inventory", "coordination")


def checked_bytes(path):
    return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")


def p_t99(deltas):
    """Independent two-sided t p-value for exactly 100 pairs, using Simpson integration."""
    # With t = sqrt(df) tan(theta), both tails are proportional to
    # integral_a^(pi/2) cos(theta)^(df-1) dtheta. Here df = 99.
    t = 10 * abs(fmean(deltas)) / stdev(deltas)
    start = atan(t / sqrt(99))
    steps = 2048
    h = (pi / 2 - start) / steps
    tail = (
        fsum(
            (1 if i in (0, steps) else 2 if i % 2 == 0 else 4)
            * cos(start + h * i) ** 98
            for i in range(steps + 1)
        )
        * h
        / 3
    )
    return 2 * tail * gamma(50) / (gamma(49.5) * sqrt(pi))


def input_pairs(rows):
    """Pair by study and seed. A shared seed need not imply equal input hashes."""
    paired = {}
    for row in rows:
        key = row["study"], int(row["seed"])
        phase, digest = row["scenario"], row["input_hash"]
        slot = paired.setdefault(key, {})
        check(key[0] in GROUPS and phase in ("base", "shift") and phase not in slot,
              "Invalid or duplicate pair member")
        check(re.fullmatch("[0-9a-f]{64}", digest), "Invalid input hash")
        slot[phase] = digest
    check(len(paired) == 600 and all(len(p) == 2 for p in paired.values()), "Incomplete pairs")
    matches = {key: sum(pair["base"] == pair["shift"]
                        for (group, _), pair in paired.items() if group == key)
               for key in GROUPS}
    expected = {k: 0 if k in ("queueing", "coordination") else 100 for k in GROUPS}
    check(matches == expected, "Unexpected input pairing")
    matched = sum(matches.values())
    return dict(seeds=len(paired), matched=matched, changed=len(paired)-matched)


def evidence():
    summary = read_json("evidence/summary.json")
    check(
        summary["rows"] == 1200 and summary["disclaimer"] == NOTICE, "Wrong assessment"
    )
    check(set(summary["studies"]) == set(GROUPS), "Study set changed")
    plan = read_json("evidence/confirmation-plan.json")
    commitment = (ROOT / "studies/plan-v2.sha256").read_text(encoding="utf8").split()[0]
    check(
        hashlib.sha256(checked_bytes("evidence/confirmation-plan.json")).hexdigest()
        == commitment,
        "Wrong plan version",
    )
    check(set(plan) == set(GROUPS), "Wrong plan keys")
    check(len({s for seeds in plan.values() for s in seeds}) == 600, "Not disjoint")
    frozen = read_json("evidence/freeze.json")
    raw = checked_bytes("evidence/paired.csv")
    check(
        hashlib.sha256(raw).hexdigest() == summary["paired_sha256"],
        "Changed observations",
    )
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    check(len(rows) == 1200, "Expected 1200 observations")

    def close(x, y):
        return isclose(x, y, rel_tol=1e-9, abs_tol=1e-8)

    probabilities = {}
    for key in GROUPS:
        study = summary["studies"][key]
        check(study["code_hash"] == frozen[key]["code_hash"], key + " version")
        check(len(plan[key]) == 100, key + " count")
        for mode in ("base", "shift"):
            stats = study["summary"][mode]
            local = [r for r in rows if r["study"] == key and r["scenario"] == mode]
            check(
                [int(r["seed"]) for r in local] == plan[key] == stats["seeds"],
                key + " seed order",
            )
            check(
                stats["violations"] == 0
                and all(
                    int(r["n"]) == stats["n"] and r["code_hash"] == study["code_hash"]
                    for r in local
                ),
                key + " mismatched inputs",
            )
            for method in ("baseline", "reference", "candidate"):
                scores = [float(r[method]) for r in local]
                check(
                    close(fmean(scores), stats["means"][method]["score"]),
                    key + " scores",
                )
                if method == "candidate":
                    continue
                diff = [float(r["candidate"]) - float(r[method]) for r in local]
                if method == "reference":
                    check(
                        all(close(d, float(r["delta"])) for d, r in zip(diff, local)),
                        key + " raw delta",
                    )
                p = stats["paired"][method]
                check(
                    p["n"] == 100
                    and close(fmean(diff), p["mean"])
                    and close(stdev(diff), p["sd"]),
                    key + " mean and SD",
                )
                counts = [
                    sum(x > 1e-8 for x in diff),
                    sum(abs(x) <= 1e-8 for x in diff),
                    sum(x < -1e-8 for x in diff),
                ]
                check(
                    counts == [p[k] for k in ("wins", "ties", "losses")],
                    key + " counts",
                )
                if stdev(diff) == 0:
                    check(
                        p["ci95"] is None and p["p_two_sided"] is None,
                        key + " constant series",
                    )
                else:
                    width = 1.9842169515086827 * stdev(diff) / 10
                    check(
                        close(p["ci95"][0], fmean(diff) - width)
                        and close(p["ci95"][1], fmean(diff) + width),
                        key + " t interval",
                    )
                    check(
                        isclose(p_t99(diff), p["p_two_sided"], rel_tol=2e-7, abs_tol=0),
                        key + " two-sided p",
                    )
        probabilities[key] = study["summary"]["base"]["paired"]["reference"][
            "p_two_sided"
        ]
    previous = 0.0
    for i, key in enumerate(
        sorted(
            probabilities,
            key=lambda k: 1 if probabilities[k] is None else probabilities[k],
        )
    ):
        p = probabilities[key]
        adjusted = summary["studies"][key]["holm_p"]
        if p is None:
            check(adjusted is None, "Unexpected Holm value")
        else:
            previous = max(previous, min(1.0, (6 - i) * p))
            check(
                isclose(adjusted, previous, rel_tol=1e-10, abs_tol=0), "Holm correction"
            )
    return dict(disclaimer=NOTICE, studies=summary["studies"], rows=rows, pairing=input_pairs(rows))


METHODS = ("baseline", "reference", "candidate")
MODES = ("base", "shift")
TYPES = ("P04", "P08", "P09", "P10", "P13", "P01+P07")


def signed(n, digits):
    return ("+" if n > 0 else "") + vi(n, digits)


def review_tables(archive, studies, rows):
    def tbl(slide):
        tree = ET.fromstring(archive.read(f"ppt/slides/slide{slide}.xml"))
        return [
            [content(cell) for cell in row.findall("{*}tc")]
            for row in tree.findall(".//{*}tbl/{*}tr")
        ][1:]

    main, both = tbl(4), tbl(5)
    check(len(main) == len(both) == 6, "All decisions must be visible")
    for index, (key, digits) in enumerate(zip(GROUPS, (2, 3, 2, 2, 2, 3))):
        study = studies[key]
        base, shift = (study["summary"][m]["paired"] for m in MODES)
        p = study["holm_p"]
        name = main[index][0].replace(" ", "")
        check(
            name.startswith(TYPES[index]) and both[index][0] == main[index][0],
            "Decision label",
        )
        check(
            main[index][2:]
            == [
                signed(base["reference"]["mean"], digits),
                " đến ".join(vi(x, digits) for x in base["reference"]["ci95"]),
                "< 0,001" if p < 0.001 else vi(p, 4),
            ],
            key + " primary inference",
        )
        check(
            both[index][2:]
            == [
                signed(q[m]["mean"], digits)
                for q, m in (
                    (base, "baseline"),
                    (shift, "baseline"),
                    (shift, "reference"),
                )
            ],
            key + " comparisons",
        )
    q, i = (studies[k]["summary"] for k in ("queueing", "inventory"))
    checks = [
        [
            vi(q[mode]["means"][m][f], 2)
            for mode in MODES
            for f in ("on_time", "long_wait_count")
        ]
        for m in ("baseline", "reference", "adaptive_edf", "candidate")
    ]
    check([r[1:] for r in tbl(8)] == checks, "Queue comparison")
    checks = [
        [
            fmt
            for mode in MODES
            for fmt in (
                vi(-i[mode]["means"][m]["score"] / 1000, 2),
                vi(i[mode]["means"][m]["fill_rate"] * 100, 2) + "%",
            )
        ]
        for m in METHODS
    ]
    check([r[1:] for r in tbl(10)] == checks, "Inventory cost and service")
    cases = []
    for key in ("capital", "retention", "inventory"):
        row = min(
            (r for r in rows if r["study"] == key and r["scenario"] == "shift"),
            key=lambda r: float(r["delta"]),
        )
        cases.append(
            [row["seed"]]
            + [vi(float(row[c]), 2) for c in ("reference", "candidate", "delta")]
        )
    check([r[1:] for r in tbl(12)] == cases, "Extreme case selection or values")


def chart_data(studies):
    def means(k, m):
        return studies[k]["summary"][m]["means"]

    def compare(k, field, scale=1):
        return [[round(scale * means(k, m)[a][field]) for a in METHODS] for m in MODES]

    yield (
        list(TYPES),
        [
            [studies[k]["summary"][mode]["paired"]["reference"]["wins"] for k in GROUPS]
            for mode in MODES
        ],
    )
    yield (
        ["Không giữ đệm", "Đệm 5%", "Theo kịch bản"],
        compare("capital", "over_count", 100),
    )
    yield (
        ["Chia đều", "LP có phạt CVaR", "Mô hình nhân tố"],
        [
            [round(means("portfolio", "base")[a][field]) for a in METHODS]
            for field in ("profit", "penalty")
        ],
    )
    yield (
        ["Theo nguy cơ", "Ba hồi quy", "Hiệu chỉnh AIPW"],
        compare("retention", "unprofitable"),
    )
    yield (
        ["Sửa lịch riêng", "Chọn lịch tốt hơn", "Giải liên thông"],
        compare("coordination", "score"),
    )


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
                and "evidence/summary.json" in note,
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


def verify(path, data):
    with ZipFile(path) as ppt:
        check_package(ppt, URLS)
        check(
            sum(
                bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
                for n in ppt.namelist()
            )
            == 15,
            "Unexpected slide count",
        )
        slides = {}
        for i in range(1, 16):
            s = ET.fromstring(ppt.read(f"ppt/slides/slide{i}.xml"))
            slides[i] = text = content(s)
            notes = ET.fromstring(ppt.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            check(
                text.count(NOTICE) == 1 and "[object Object]" not in text,
                f"Disclosure slide {i}",
            )
            check(
                {"Notes", "Sources"} <= set(content(notes).splitlines()),
                f"Notes slide {i}",
            )
            check(len(notes.findall(".//{*}buChar")) >= 3, f"Notes bullets slide {i}")
            check(
                len(s.findall(".//{*}tbl")) == int(i in {3, 4, 5, 8, 10, 12, 13, 14}),
                f"Table {i}",
            )
            check(
                len(s.findall(".//{*}chart")) == int(i in {2, 6, 7, 9, 11}),
                f"Chart {i}",
            )
            combined = text + "\n" + content(notes)
            check("600 bộ dữ liệu" not in combined and "được chấm hai lần" not in combined,
                  f"Conflated seeds and datasets on slide {i}")
            if i == 3:
                pairing = data["pairing"]
                check("Mỗi nghiên cứu dùng 100 hạt giống" in text
                      and "Mỗi hạt tạo một cặp tình huống" in text
                      and f"{pairing['seeds']} hạt, tương ứng {vi(len(data['rows']))} lượt chấm" in text,
                      "Sampling plan")
                check(f"{pairing['matched']} cặp trùng dấu đầu vào và {pairing['changed']} cặp khác dấu"
                      in content(notes) and "input_hash" in content(notes)
                      and "P09 thay giờ hồ sơ đến" in content(notes)
                      and "P01 và P07 thay số chuyên viên từ 40 xuống 4" in content(notes),
                      "Pairing explanation")
        review_tables(ppt, data["studies"], data["rows"])
        review_charts(ppt, data["studies"])
    print(NOTICE)
    print(
        "1200 observations, 600 paired seeds, 6 studies, intervals, t tests and Holm rechecked"
    )
    print("Input hashes across scenarios:", data["pairing"])
    print("15 slides with notes, 8 native tables, 5 charts with matching workbooks")
    print(f"SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    data = evidence()
    if sys.argv[1:] == ["--evidence"]:
        print(json.dumps(data, allow_nan=False))
    else:
        verify(
            Path(sys.argv[1])
            if len(sys.argv) > 1
            else ROOT / "reports/studio/Decision_Studio.pptx",
            data,
        )
