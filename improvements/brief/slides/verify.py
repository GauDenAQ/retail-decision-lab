"""Check the distributed presentation without requiring PowerPoint or a slide runtime."""

from io import BytesIO
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from check_evidence import NOTICE, check_atm, check_receipts, check_roster, check_service, load

DECK = Path(__file__).with_name("Decision_Review.pptx")
DURATIONS = (25, 45, 55, 55, 45, 45, 45, 60, 45)


def vi(value, digits=0):
    return f"{value:,.{digits}f}".translate(str.maketrans(".,-", ",.−"))


def words(element):
    return "".join(node.text or "" for node in element.findall(".//{*}t"))


def check_notes(package, index, duration):
    tree = ET.fromstring(package.read(f"ppt/notesSlides/notesSlide{index}.xml"))
    body = next(node for node in tree.findall(".//{*}sp")
                if node.find(".//{*}ph[@type='body']") is not None)
    paras = body.findall(".//{*}p")
    labels = list(map(words, paras))
    assert labels[0] == "Notes" and labels[1].startswith(str(duration) + " giây.")
    split = labels.index("Sources")
    assert labels[split-2:split] == ["", ""] and split + 1 < len(labels)
    assert "improvements/" in " ".join(labels[split+1:])
    for paragraph, text in zip(paras, labels):
        if text in ("Notes", "Sources"):
            assert paragraph.find(".//{*}rPr").get("b") == "1"
        elif text:
            assert paragraph.find(".//{*}buChar") is not None


def check_workbooks(package):
    books = [k for k in package.namelist() if k.endswith(".xlsx")]
    assert len(books) == 2
    for filename, expected in zip(books, [[2811, 882], [21, 24, 13, 15, 32, 32]]):
        with ZipFile(BytesIO(package.read(filename))) as book:
            assert book.testzip() is None
            sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            assert NOTICE in words(sheet) and "Source: Retail Decision Lab" in words(sheet)
            values = [int(node.text) for node in sheet.findall(".//{*}c[@t='n']/{*}v")]
            assert values == expected
            assert not any("externalLinks" in name for name in book.namelist())


def check_tables(tables):
    assert set(tables) == {3, 4, 5, 6, 8}
    service = load("service/evidence/causal/summary.json")["groups"]
    for row, (scene, rule) in zip(tables[3], [("known", "idle"), ("mixed", "idle"), ("mixed", "causal")]):
        data = service[scene]["methods"][rule]
        assert row[2:] == ["+" + vi(data["net"]["mean"], 2),
                           vi(data["new_bad"]), vi(data["lost"]), vi(data["wait_longer"])]
    receipts = load("receipts/evidence/summary.json")["results"]["peak"]
    for row, rule in zip(tables[4], ["ref", "near", "single", "forced"]):
        data = receipts[rule]
        assert row[1:] == [vi(data["rates"]["20"]["minutes"], 2), vi(data["wrong"])]
    regular = load("roster/confirmation.json")["groups"]["equal"]
    for row, metric in zip(tables[5], ["score", "on_time", "tail", "repeat_pending"]):
        assert row[1:] == [vi(regular[rule]["means"][metric], 2) for rule in ("guard110", "proposed")]
    repair = load("roster/repair_confirmation.json")["groups"]["equal"]
    for row, rule in zip(tables[6], ["proposed", "repair120", "repair240"]):
        assert row[1:] == [vi(repair[rule]["means"][k], 3) for k in ("repeat_pending", "on_time", "score")]
    stock = load("atm/reserve_stock.json")["summary"]
    for row, scene in zip(tables[8], ("shift", "late", "ramp", "unseen")):
        lo, hi = stock["stock_75"][scene], stock["stock_100"][scene]
        assert row[1:] == [vi(hi["passed"]) + "/32", vi(lo["passed"]) + "/32",
                           vi(lo["saved_k"], 2), vi(lo["delta_decile"] * 100, 3)]


def check_deck(path):
    tables = {}
    with ZipFile(path) as package:
        assert package.testzip() is None
        assert len([k for k in package.namelist() if re.fullmatch(r"ppt/slides/slide[0-9]+[.]xml", k)]) == 9
        for key in package.namelist():
            if key.endswith(".rels"):
                for rel in ET.fromstring(package.read(key)):
                    assert rel.get("TargetMode") != "External"
        for index, duration in enumerate(DURATIONS, start=1):
            slide = ET.fromstring(package.read(f"ppt/slides/slide{index}.xml"))
            assert words(slide).count(NOTICE) == 1
            assert len(slide.findall(".//{*}chart")) == int(index in (2, 7))
            check_notes(package, index, duration)
            found = slide.findall(".//{*}tbl")
            if found:
                assert len(found) == 1
                tables[index] = [[words(cell) for cell in row.findall("{*}tc")]
                                 for row in found[0].findall("{*}tr")[1:]]
        assert {i: len(rows) for i, rows in tables.items()} == {3: 3, 4: 4, 5: 4, 6: 3, 8: 4}
        check_tables(tables)
        check_workbooks(package)
    assert sum(DURATIONS) == 420


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run this check with assertions enabled.")
    for check in [check_service, check_receipts, check_roster, check_atm]:
        check()
    check_deck(Path(sys.argv[1]) if len(sys.argv) > 1 else DECK)
    print(NOTICE)
    print("OK. 9 slides and notes, 420 seconds, 5 editable tables, 2 embedded chart workbooks.")
