"""Reproduce the data layer for the public portfolio, without altering the ledgers."""
from __future__ import annotations

from .chart import render

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = '<!-- portfolio -->'
STOP = '<!-- /portfolio -->'
FIELDS = ("project", "title", "method", "n", "n_unit", "unit", "comparator", "level", "outcome",
          "kpi", "readme", "code", "review", "evidence", "warning", "warning_path", "command",
          "wall_mean_s", "violations", "run", "paired", "means")
RUN = ("seed", "scores", "status", "input_hash", "decision_hashes", "wall_s", "violations")


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def build():
    index = read("publication/evidence/index.json")
    catalog = read("docs/catalog.json")
    comparisons = catalog["comparison"]
    payload = {"notice": index["notice"], "summary": index["summary"], "archive": index["archive"]}
    items = []
    for p in index["projects"]:
        code = p["project"]
        data = comparisons[code]
        ref = p["comparator"]
        if (code != data["pid"] or any(p[k] != data[k] for k in ("n", "title", "kpi", "unit"))
                or p["seeds"] != data["seeds"] or p["means"] != data["mean"]
                or p["paired"] != data["paired"]
                or [r["scores"] for r in p["runs"]] != data["scores"]
                or p["seeds"] != [r["seed"] for r in p["runs"]]
                or data["mean"][ref] != max(data["mean"][m] for m in data["paired"])):
            raise ValueError("Scorecard source mismatch " + code)
        project = {k:p[k] for k in FIELDS}
        project["runs"] = [{k:r[k] for k in RUN} for r in p["runs"]]
        items.append(project)
    payload["projects"] = items
    order = [f"P{i:02}" for i in range(1, 17)]
    if ([p["project"] for p in items] != order or set(comparisons) != set(order)
            or index["notice"] != catalog["disclaimer"]):
        raise ValueError("Scope mismatch")
    return payload


def script(payload):
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    protected = encoded.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return f'{START}\n<script type="application/json" id="portfolio-data">{protected}</script>\n{STOP}\n'


def compile_page(source, payload):
    if START in source or STOP in source:
        if source.count(START) != 1 or source.count(STOP) != 1:
            raise ValueError("Duplicate section marker")
        begin = source.index(START)
        end = source.index(STOP) + len(STOP)
        if begin >= end or source[end:end+1] != "\n" or end >= source.index("</head>"):
            raise ValueError("Damaged section marker")
        source = source[:begin] + source[end+1:]
    if source.count("</head>") != 1:
        raise ValueError("Expected one head")
    return source.replace("</head>", script(payload) + "</head>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace only the embedded index")
    args = parser.parse_args()
    page = ROOT / "docs/index.html"
    original = page.read_text(encoding="utf-8")
    payload = build()
    expected = compile_page(original, payload)
    figure = ROOT / "publication/portal/atm.svg"
    chart = render(payload)
    if args.write:
        page.write_bytes(expected.encode())
        figure.write_bytes(chart.encode())
    elif original != expected or figure.read_text(encoding="utf8") != chart:
        raise ValueError("Stale website. Run python -m publication.portal --write")
    print(payload["notice"])
    print("Public evidence index checked.", payload["summary"])


if __name__ == "__main__":
    main()
