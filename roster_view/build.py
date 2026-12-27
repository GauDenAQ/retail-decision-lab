"""Publish a single offline page from the frozen, reviewed P09 development results."""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAGE = ROOT / "docs/roster/index.html"
SOURCES = {
    "research/roster_balance/evidence/days.csv": "7276634dcca813fecefcd733203ac9651b795be4f2151ae5baca2a3b27f21351",
    "research/roster_balance/evidence/plans.json": "21b24a9020f43bd17fae4054f1b1644b518667b9f56b63d67eb4a4cff0c77960",
    "quality/roster_review/review.json": "254363c01638aa248384774be7a38a285b1d5cac1a783391936ac45d31108093",
}
POLICIES = ("fixed", "balanced", "roster")
FIELDS = ("on_time", "late_completed", "backlog", "long_wait_count")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load(folder=ROOT):
    files = []
    for name, sha in SOURCES.items():
        raw = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        need(hashlib.sha256(raw).hexdigest() == sha, "Source mismatch: " + name)
        files.append(raw.decode("utf8"))
    return reconcile(list(csv.DictReader(io.StringIO(files[0]))), *map(json.loads, files[1:]))


def reconcile(days, plans, review):
    """Read the small ledger and check each day before projecting only numerical values."""
    need(len(days) == 300 and plans["deltas"] == list(range(-2, 3)), "Scope")
    index = {(int(row["delta"]), row["policy"], int(row["seed"])): row for row in days}
    need(len(index) == 300 and plans["scale"] == 100, "Duplicate row or units")
    out = []

    need(review["assignment"]["vectors"] == plans["vectors"] == 18**4, "Enumeration")
    limits = review["mixture"]["policies"]["balanced"]["interval"]
    need(limits == ["1459/10739", "5237/9073"], "Thresholds")
    for delta in plans["deltas"]:
        rows = []
        for seed in range(2201, 2221):
            record = []
            keys = set()
            for name in POLICIES:
                row = index[delta, name, seed]
                keys.add(row["input_sha256"])
                early = sum(plans["policies"][name]["early_counts"])
                need((early, 68-early) == (int(row["early"]), int(row["late"])), "Roster")
                values = [int(row[x]) for x in FIELDS]
                need(sum(values[:3]) == 750 and min(values) >= 0, "Balance")
                need(values[-1] <= 750 - values[2], "Completed denominator")
                record.append(values)
            need(len(keys) == 1, "Unpaired")
            rows.append(record)
        for j, name in enumerate(POLICIES):
            ref = review["scenarios"][str(delta)]["means"][name]
            for k, field in enumerate(FIELDS):
                need(sum(day[j][k] for day in rows)/20 == ref[field], "Review mismatch")
        out.append(rows)
    return dict(rows=out, early=[sum(plans["policies"][p]["early_counts"]) for p in POLICIES],
                limits=[list(map(int, f.split("/"))) for f in limits])


def digest(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()


def render():
    def source(name):
        return (HERE/name).read_text(encoding="utf8").strip()
    html = source("template.html")
    css = source("style.css")
    data = json.dumps(load(), separators=(",", ":"))
    script = source("model.js") + "\nconst data=" + data + ";\n" + source("view.js")
    need("</script" not in script.lower() and "</style" not in css.lower(), "Escape")
    for key, value in {"STYLE_HASH": digest(css), "SCRIPT_HASH": digest(script),
                       "CSS": css, "JS": script}.items():
        marker = "@@" + key + "@@"
        need(html.count(marker) == 1, "Missing marker")
        html = html.replace(marker, value)
    return html + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    page = render()
    if check:
        need(PAGE.read_text(encoding="utf8") == page, "Outdated page")
    else:
        PAGE.parent.mkdir(parents=True, exist_ok=True)
        PAGE.write_bytes(page.encode())
    print("P09 | 300 rows |", hashlib.sha256(page.encode()).hexdigest())


if __name__ == "__main__":
    main()
