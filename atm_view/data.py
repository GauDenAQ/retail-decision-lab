"""Build deterministic, offline JS files from the released P13 development calendars."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from quality.contingent_review import (
    COMPARE, FACTOR, FOCUS, NEW, NOTICE, PATHS, SOURCE, TIMES, audit, cash, compare, digest, require,
)
from quality.early_review.review import requests

VERSION = "p13.v1"
PIN = "2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9"
LIMIT_PIN = "7afa2416e092a4bea96078a9f6d8b781fed2b4d619a3e3b24c4162554364cc01"
SUMMARY_PIN = "d8b0baf78cb65351249964ed223b685b76ca9b2d280338f6e6a5ce5834042525"
FILES = [f"p{i:02d}.js" for i in range(1, 33)]
NAMES = compare.NAMES
PAIRS = [
    dict(title="Cả hai thay đổi", primary=FOCUS, comparison=COMPARE),
    dict(title="Giá trị tồn qua ngày 4", primary=FOCUS, comparison="p180-w75-c0-s1"),
    dict(title="Hai hướng cầu ở ngày 7", primary=FOCUS, comparison="p180-w75-c1-s0"),
]


def compact(value):
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def pin(name, expected):
    raw = (SOURCE/name).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == expected, f"Changed {name}")
    doc = json.loads(raw)
    require(doc["source_sha256"] == PIN and doc["notice"] == NOTICE, "Not the P13 release")
    return doc


def catalog(source):
    stats = {}
    for scene in PATHS:
        table = source["all32"]["scenes"][scene]["scores"]
        stats[scene] = {}
        for name in NAMES:
            entry = table[name]
            averages = {k:entry["metrics"][k] for k in ("fill_rate","operating_k","full_k","below90")}
            stats[scene][name] = dict(attained=entry["attained"], empty_trips=entry["total_empty"], **averages)
    return dict(version=VERSION, hash=PIN, notice=NOTICE, periods=32, machines=180, days=14, visits=604,
                epochs=list(TIMES), scenes=list(PATHS), files=FILES.copy(), methods=list(NAMES),
                primary=FOCUS, comparison=COMPARE, pairs=[dict(pair) for pair in PAIRS], summary=stats)


def _one(data, claims, history, name, demand, links, limits):
    signature, trace = claims["decision_hash"], claims["trace"]
    visits, logs = history["schedules"][signature], history["traces"][trace]
    require(signature == digest(visits) and digest(logs) == trace, "Mismatched ledger links")
    cash.receipt(visits, logs)
    rebuilt, _ = cash.execute(data, visits, demand, fixed=name == "reference")
    audit.equal(claims, dict(rebuilt, decision_hash=signature, trace=trace), "accounting")
    marks = []
    for mark in logs:
        day = mark["day"]
        used = len(cash.wave(visits, day))
        fields = {key:mark[key] if name in NEW else None for key in ("quota","group","signals")}
        marks.append(dict(day=day, remaining=mark["remaining"], used=used, **fields))
    info = {k:v for k,v in claims.items() if k not in ("daily","decision_hash","trace")}
    bound = limits.get(name)
    require((name in FACTOR) == (bound is not None), "Unknown counterfactual bound")
    if bound is not None:
        require(bound["minimum_lost"][-1] == info["shortage_bundles"]
                and bound["required_loss_at_most"] == info["demand_bundles"]//50
                and (bound["first_unrecoverable_at"] is None) == info["met"], "Inconsistent bound")
    card = dict(schedule=links[signature], decision_hash=signature, score=info, trace=marks, bound=bound)
    return card, rebuilt


def period(record, position, bounds):
    """An archive position has its own local table of integer-indexed, immutable schedules."""
    require(type(position) is int and 1 <= position <= 32 and bounds["position"] == position
            and record["seed"] == bounds["seed"], "Mixed pilot positions")
    require(record["panels"].keys() == set(NAMES) and record["path_hash"].keys() == set(PATHS),
            "Expected 23 policies and three histories")
    data, paths = requests(record["seed"], record["data"])
    require({s:digest(d.tolist()) for s,d in paths.items()} == record["path_hash"], "Changed demand")
    identifiers = sorted(record["schedules"])
    links = {value:i for i,value in enumerate(identifiers)}
    schedules = [record["schedules"][sig] for sig in identifiers]
    scenes, summaries = {}, {}
    used = set()
    for scene in PATHS:
        cases = {}
        for name in NAMES:
            claim = record["panels"][name][scene]
            used.add(claim["decision_hash"])
            cases[name], summaries[name,scene] = _one(
                data, claim, record, name, paths[scene], links, bounds["observations"][scene])
        scenes[scene] = dict(demand=paths[scene].tolist(), methods=cases)
    require(used == set(identifiers), "Orphaned calendar")
    return dict(version=VERSION, hash=PIN, notice=NOTICE, position=position, initial=data["initial"],
                capacity=data["capacities"], terminal=data["terminal"], schedules=schedules,
                scenes=scenes), summaries


def documents():
    require(audit.PIN == PIN and len(NAMES) == len(set(NAMES)) == 23, "Unexpected policy generation")
    original = audit.load()
    summary = pin("summary.json", SUMMARY_PIN)
    limits = pin("diagnostics.json", LIMIT_PIN)
    require(len(limits["records"]) == len(original) == 32, "Incomplete periods")
    docs, checks = [], []
    for pos, (item, bound) in enumerate(zip(original, limits["records"], strict=True), 1):
        doc, balances = period(item,pos,bound)
        docs.append(doc)
        checks.append(balances)
    # Check all 2,208 ledgers, the paired tables and the separate team's published totals.
    compared = compare.check_public(checks, original)
    compare.same(summary, compared)
    compare.compare_files(*compare.diagnostic(checks, compared))
    return catalog(summary), docs


def encode(index, periods):
    scripts = {"catalog.js": ("window.AtmCatalog = "+compact(index)+";\n").encode("utf-8")}
    require(index["version"] == VERSION and index["hash"] == PIN and index["files"] == FILES,
            "Unknown catalog")
    for i, (file, item) in enumerate(zip(FILES, periods, strict=True), 1):
        require(item["position"] == i and item["hash"] == PIN and item["version"] == VERSION,
                "Mixed file versions or positions")
        scripts[file] = ("window.AtmLoad("+compact(item)+");\n").encode("utf-8")
        require(len(scripts[file]) < 1_000_000, "Period too large")
    return scripts


def build(folder: Path, *, check=False):
    scripts = encode(*documents())
    folder = Path(folder)
    if not check:
        require(not folder.exists() or folder.is_dir() and not any(folder.iterdir()),
                "Choose a new or empty output directory")
        folder.mkdir(parents=True, exist_ok=True)
        # Publish the catalog last so an interrupted export is easy to identify.
        for file in FILES+["catalog.js"]:
            with (folder/file).open("xb") as stream:
                stream.write(scripts[file])
    require(set(p.name for p in folder.iterdir()) == set(scripts), "Missing or extra file")
    for file, expected in scripts.items():
        path = folder/file
        require(not path.is_symlink() and path.is_file() and
                path.read_bytes().replace(b"\r\n", b"\n") == expected, f"Mismatched {file}")
    return dict(notice=NOTICE, hash=PIN, version=VERSION, files=len(scripts), periods=len(FILES),
                methods=len(NAMES), total_bytes=sum(map(len, scripts.values())),
                max_period_bytes=max(len(scripts[k]) for k in FILES))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="Write only to a new or empty directory")
    group.add_argument("--check", type=Path, help="Check a previously saved complete copy")
    args = parser.parse_args()
    print(compact(build(args.out or args.check, check=args.check is not None)))


if __name__ == "__main__":
    main()
