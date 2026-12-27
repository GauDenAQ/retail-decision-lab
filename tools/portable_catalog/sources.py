"""Only accept the reviewed portal, its linked score tables, and five pilot protocols."""

from hashlib import sha256
import json
from pathlib import Path
import re

from tools.offline.build import NOTICE, need

PREVIOUS = "9b6398ec0c05f7feada34113e3d2bc3b60a81819884f3e2860f833e6ba447a31"
# Hash UTF-8 file contents after normalizing CRLF. See README before changing this set.
LOCK = {
    "docs/index.html": "c4f3a82deddc9efb31af608368dbab3d066d686d34968652862fd6c8a01d3a09",
    "docs/app.js": "641b8e8c4ba29243f859abf6b17cd56bf874eebd2855e5ec46dba9e26536f21c",
    "docs/style.css": "7d7729e4af10dbd1498ac89135e4d42d3bd4889c1e8952ec5fd63f7c6b0aa5fa",
    "docs/catalog.json": "3142d8046d8f738d1cdddaf9343077d7f8a1e6b9f665aa0f8997b1970860f720",
    "publication/evidence/index.json": "7321935648a9fb7c985d43b4be5b488f517afedba021b752ff20daf7a025f4a5",
    "pilots/CONTRACT.md": "a54481fb2d06b8cae7f254dbc2774f3e1b1936395bdab8af5ef4e15e091e8b2b",
    "pilots/deposits/PROTOCOL.md": "a65932127f0611d84c4519be8d0788c99622f374807f724d9c25c12cd7a7d7e1",
    "pilots/pricing/PROTOCOL.md": "2d0054730a8914cdf1e965a68a197b251da5c2c8ea2c09c1eb797468286ac415",
    "pilots/refill/PROTOCOL.md": "c8147421aac2f1dda484bbbafcf833e49e50aa3076cb1b8df9f46117a2d7f244",
    "pilots/reserves/PROTOCOL.md": "a60cc0b73532595d87f2da1cd4effb85385a0d9ef0868832bad4c099e9a25430",
    "pilots/shifts/PROTOCOL.md": "cd9b887bfa174eb76911ef254efdbedda4ee95eadf8b70cc9b4e360addaab228",
}
IDS = [f"P{i:02}" for i in range(1, 17)]
PILOTS = ("pricing", "deposits", "reserves", "shifts", "refill")


def read(docs):
    """Load one set of bytes for both verification and transformation."""
    base = Path(docs).absolute()
    need(base.name == "docs" and base == base.resolve(), "Expected project docs directory")
    sources = {}
    for name, expected in LOCK.items():
        f = base.parent / name
        need(f.is_file() and f.resolve() == f and not f.is_symlink(), f"Missing or redirected {name}")
        data = f.read_bytes().replace(b"\r\n", b"\n")
        if name == "docs/app.js":
            from tools.offline.lab_variants import before_example_commands
            data = before_example_commands(data.decode("utf8")).encode("utf8")
        # A later edition groups the new online workspaces and their papers.
        # Only the exact reviewed navigation block can be projected out.
        if name == "docs/style.css":
            layout = b"""@media(min-width:1051px) {
  .pd-shelves:has(> a:nth-child(6):last-child),
  .pd-shelves:has(> a:nth-child(9):last-child) { grid-template-columns:repeat(3,minmax(0,1fr)) }
}
"""
            if layout in data:
                need(data.count(layout) == 1, "Unexpected source " + name)
                data = data.replace(layout, b"")
        if name == "docs/app.js" and b"  // EXTENDED STUDIES" in data:
            begin = b"  // EXTENDED STUDIES\n"
            end = b"  // END EXTENDED STUDIES\n"
            need(data.count(begin) == data.count(end) == 1, "Unexpected source " + name)
            start, stop = data.find(begin), data.find(end) + len(end)
            panel = data[start:stop]
            pin = "b98e329037a2b06bfd9d83cf6e0276b632f63733ab500fc6248a121f4ad28fcf"
            need(sha256(panel).hexdigest() == pin, "Unexpected source " + name)
            live = b"""${safeStudio(path)+path}${path==='scheduling/' && local && workspaces.includes('scheduling') ? '?local=1' : ''}"""
            need(data.count(live) == 1, "Unexpected source " + name)
            data = (data[:start] + data[stop:]).replace(live, b"${safeStudio(path)+path}")
        # The portable edition was released before local rescheduling.
        # Project out one exact navigation change. Older hashes still apply.
        if name == "docs/app.js":
            anchor = """<a href="${safeStudio('scheduling/')}scheduling/${local && workspaces.includes('scheduling') ? '?local=1' : ''}">Lập lại lịch P01 →</a>""".encode("utf8")
            if anchor in data:
                location = b'<div class="pd-foot">' + anchor + b'<a href="#lab">'
                need(data.count(anchor) == data.count(location) == 1, "Unexpected source " + name)
                data = data.replace(location, location.replace(anchor, b""))
        need(sha256(data).hexdigest() == expected, f"Unexpected source {name}")
        sources[name] = data.decode("utf8")
    return sources


def portfolio(sources, files):
    """Compare by project and by row before associating scores, units and digests."""
    html = sources["docs/index.html"]
    pat = r'<script type="application/json" id="portfolio-data">([^<]+)</script>'
    blocks = re.findall(pat, html)
    need(len(blocks) == 1, "Missing or duplicate embedded portfolio")
    table = json.loads(blocks[0])
    ledger = json.loads(sources["publication/evidence/index.json"])
    catalog = json.loads(files["catalog.json"])
    need(catalog == json.loads(sources["docs/catalog.json"]), "Legacy catalog mismatch")
    need(table["notice"] == catalog["disclaimer"] == ledger["notice"] == NOTICE, "Notice")
    need(table["summary"] == ledger["summary"] and table["archive"] == ledger["archive"], "Summary")
    need([p["project"] for p in table["projects"]] == IDS, "Directory projects")
    need([p["project"] for p in ledger["projects"]] == IDS, "Evidence projects")
    need(sorted(catalog["comparison"]) == IDS, "Catalog projects")
    pairs = decisions = 0
    for p, source in zip(table["projects"], ledger["projects"]):
        code = p["project"]
        sheet = catalog["comparison"][code]
        need(all(source[k] == v for k, v in p.items() if k != "runs"), "Different project " + code)
        need(all(sheet[k] == p[k] for k in ("title", "n", "kpi", "unit", "paired")), "Score sheet")
        need(sheet["mean"] == p["means"] and sheet["pid"] == code, "Different score sheet")
        ref = p["comparator"]
        need(p["means"][ref] == max(p["means"][k] for k in p["paired"]), "Comparator")
        rows = p["runs"]
        seeds = [r["seed"] for r in rows]
        need(seeds == sheet["seeds"] == source["seeds"] and len(set(seeds)) == len(rows), "Seeds")
        need([r["scores"] for r in rows] == sheet["scores"], "Score order")
        need(len(rows) == len(source["runs"]), "Row count")
        for r, raw in zip(rows, source["runs"]):
            need(all(raw[k] == v for k, v in r.items()), "Different run " + code)
            need(set(r["scores"]) == set(r["decision_hashes"]) == {"solve", *p["paired"]}, "Methods")
            pairs += 1
            decisions += len(r["scores"])
    need(pairs == table["summary"]["pairs"] == 100, "Expected 100 pairs")
    need(decisions == table["summary"]["decisions"] == 335, "Expected 335 decisions")
    return table
