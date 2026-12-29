"""Check the editable decision notes and links without requiring Word."""
from csv import DictReader
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import json

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "https://github.com/GauDenAQ/retail-decision-lab/blob/main/improvements/"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def check(test, reason):
    if not test:
        raise ValueError(reason)


def main():
    with ZipFile(Path(__file__).with_name("Decision_Review.docx")) as z:
        check(z.testzip() is None, "corrupt Word file")
        doc = ET.fromstring(z.read("word/document.xml"))
        links = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        footer = z.read("word/footer1.xml").decode()
    check("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận" in footer, "scope")
    targets = [r.get("Target") for r in links if r.get("TargetMode") == "External"]
    for link in targets:
        item = (ROOT/link.removeprefix(PREFIX)).resolve()
        check(link.startswith(PREFIX) and item.is_relative_to(ROOT) and item.is_file(), link)
    check(len(targets) >= 11, "missing references")
    tables = list(doc.iter(W+"tbl"))
    check([len(t.findall(W+"tr")) for t in tables] == [6, 5, 3, 4, 5, 3, 5], "editable tables")
    text = " ".join(s.text or "" for s in doc.iter(W+"t"))
    def number(x, d):
        return f"{x:,.{d}f}".translate(str.maketrans(",.", ".,"))
    def values(path):
        return json.loads((ROOT/path).read_bytes())
    for group in values("receipts/evidence/summary.json")["results"].values():
        for m in group.values():
            check(number(m["rates"]["20"]["minutes"], 2) in text, "receipt value")
    for s in values("arrival_check/evidence/summary.json")["results"].values():
        check(s["accepted"] and number(s["net"]["mean"], 2) in text, "new arrival sample")
    for g in values("atm/fairness_fair.json")["summary"]["fair_500"].values():
        check(number(g["extra_k"], 2) in text, "ATM cost")
    with (ROOT/"roster/confirmation.csv").open(encoding="utf8") as f:
        data = [float(r["score"]) for r in DictReader(f) if r["method"] == "proposed"]
    check(len(data) == 240 and number(sum(data)/len(data), 3) in text, "roster score")
    print("OK", len(tables), "tables", len(targets), "links")


if __name__ == "__main__":
    main()
