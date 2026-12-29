"""Check local links, scenario evidence and Office metadata in a clean copy of the repository."""

from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from xml.etree import ElementTree as ET
from urllib.parse import unquote
import re, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, read, IDS, code_hash


def check_package(file):
    with ZipFile(file) as z:
        if z.testzip():
            raise ValueError("Damaged Office file")
        for name in z.namelist():
            if name.endswith(".xlsx"):
                check_package(BytesIO(z.read(name)))
            if not name.endswith((".xml", ".rels")):
                continue
            data = z.read(name)
            if re.search(
                rb"(?:[c-z]:[\\/](?:users|full project)|file:/|@gmail|github_pat_|ghp_|vbaProject)",
                data,
                re.I,
            ):
                raise ValueError(name + " unexpected path or private content")
            if name.endswith(".rels"):
                for row in ET.fromstring(data):
                    if row.get("TargetMode") == "External" and not row.get("Target", "").startswith(
                        "https://"
                    ):
                        raise ValueError(name + " unexpected external content")
            if name.endswith("core.xml"):
                for row in ET.fromstring(data):
                    if row.tag.split("}")[-1] in ("creator", "lastModifiedBy"):
                        print("Author field", row.text)


def links():
    broken = []
    count = 0
    sources = [
        ROOT / f for f in ["README.md", "GUIDE.md", "FINAL.md", "NOTICE.md", "RESEARCH.md", "CONTRACT.md"]
    ]
    for directory in ["improvements", "commercial", "projects", "training", "reports", "research", "docs", "runs",
                      "studies", "quality", "evidence", "pilots", "adaptive", "repair", "dispatch", "desk", "impact", "scheduling_app", "schedule_web", "publication", "tools/offline", "tools/portable_catalog", "tools/windows"]:
        sources += [
            p
            for p in (ROOT / directory).rglob("*.md")
            if p.name != "internal.md" and (directory != "runs" or p.parent.name == "runs")
        ]
    for p in sources:
        for url in re.findall(r"\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
            if url.startswith(("http://", "https://", "#")):
                continue
            dest = (p.parent / unquote(url.split("#")[0])).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():
                broken.append((p.relative_to(ROOT).as_posix(), url))
            count += 1
    if broken:
        raise ValueError(broken)
    print("Relative links", count)


def site():
    cat = read(ROOT / "docs/catalog.json")
    from explorer import build

    if cat.get("comparison") != build():
        raise ValueError("Unexpected comparison or sensitivity data")
    if tuple(p["pid"] for p in cat["projects"]) != IDS:
        raise ValueError("Catalog coverage")
    for i, p in enumerate(cat["projects"]):
        grid = p["snapshots"]
        if len(grid) != (9 if i < 4 else 1) or sum(t["default"] for t in grid) != 1:
            raise ValueError(p["pid"])
        for item in grid:
            res = item["result"]
            ev = read(ROOT / "docs" / res["evidence"])
            if any(v != ev.get(k) for k, v in res.items() if k != "evidence"):
                raise ValueError("Stale scenario")
            if ev["manifest"]["code_hash"] != code_hash(p["pid"]) or ev["validator"]["violations"]:
                raise ValueError("Mismatched build")
    print("44 scenario snapshots matched")


if __name__ == "__main__":
    check_package(ROOT / "improvements/brief/word/Decision_Review.docx")
    check_package(ROOT / "improvements/brief/slides/Decision_Review.pptx")
    for name in ("docx", "pptx"):
        check_package(ROOT / ("reports/Retail_Decision_Lab." + name))
        check_package(ROOT / ("reports/studio/Decision_Studio." + name))
    check_package(ROOT / "reports/adaptive/word/Adaptive_Review.docx")
    check_package(ROOT / "reports/adaptive/slides/Adaptive_Brief.pptx")
    check_package(ROOT / "reports/dispatch/word/Dispatch_Review.docx")
    check_package(ROOT / "reports/dispatch/slides/Dispatch_Brief.pptx")
    check_package(ROOT / "reports/impact/slides/Impact_Brief.pptx")
    check_package(ROOT / "reports/impact/word/Impact_Review.docx")
    check_package(ROOT / "reports/scheduling/slides/Scheduling_Brief.pptx")
    check_package(ROOT / "reports/scheduling/word/Scheduling_Review.docx")
    check_package(ROOT / "reports/stress/slides/Stress_Brief.pptx")
    check_package(ROOT / "reports/stress/word/Stress_Review.docx")
    check_package(ROOT / "reports/reserve/slides/Reserve_Brief.pptx")
    check_package(ROOT / "reports/reserve/word/Reserve_Review.docx")
    check_package(ROOT / "reports/practice/slides/Defense_Brief.pptx")
    check_package(ROOT / "reports/practice/word/Defense_Workbook.docx")
    site()
    links()
