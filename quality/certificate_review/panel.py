"""Pinned synthetic development cases only. All reads are local and bounded."""

from __future__ import annotations

from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path

from . import NOTICE, UNIT, VERSION
from .contract import canonical, check, same, stamp

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "research/certificate_engine"
FOLLOW = HOME / "followup"
PANEL = "73b706371f2b877a642ea32f9b3e9720f499242d4eba9cd636f57d7910093b11"
QUICK = "77e3f7d64e8ca6cd9599214ae54d0b48a447902c052539813f9c790fa3e49053"
LEDGERS = {
    HOME / "results.json": "c6b9450108d1ea04fd6ea5a4b8dfa687c5aeb57712e62cdf2a027e5a41bd67b4",
    FOLLOW / "after.json": "0c040d0b9cafad23ad3ebf46c33e579219d03433f4ccd556afbb26bfe95762a7",
    FOLLOW / "timings.json": "bcf1eb7c66d09eaa2a99fe2816583abfe46d7285d06b2a46759bd1f4f449e885",
}
PROFILES = {"smoke": (80, 4), "small": (1000, 8), "standard": (10000, 80)}
METHODS = ["v0", "v3"]


def pinned(path):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check(sha256(raw).hexdigest() == LEDGERS[path], "wrong archived report")
    d = json.loads(raw)
    check(d["disclaimer"] == NOTICE and d["unit"] == UNIT, "wrong scope")
    names = next(d[k] for k in ("supplementary_sources", "sources", "source") if k in d)
    for name, expected in names.items():
        src = (ROOT / name).resolve()
        check(src.is_relative_to(ROOT) and src.is_file(), "missing source")
        check(sha256(src.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected, name)
    return d


def decode(path, expected):
    check(path.stat().st_size < 8 * 2**20, "oversized archive")
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == expected, "wrong archive")
    with GzipFile(fileobj=BytesIO(raw)) as stream:
        while line := stream.readline(16 * 2**20 + 1):
            check(len(line) <= 16 * 2**20, "oversized line")
            item = json.loads(line)
            check(canonical(item) + b"\n" == line, "noncanonical record")
            yield item


def revised(problem, rows, seed):
    """Reconstruct shock from the deterministic priorities, independent of dispatch.market."""
    def pick(tag, size, count):
        entries = [(sha256(f"redispatch/{tag}/{seed}/{i}".encode()).digest(), i) for i in range(size)]
        return sorted(i for _, i in sorted(entries)[:count])

    n = problem["n"]
    people = problem["staff"].copy()
    absent, = pick("staff", len(people), 1)
    people[absent] = {**people[absent], "minutes": 0}
    return {**problem, "prior": rows, "blocked": pick("withdraw", n, n*6//100), "staff": people,
            "budget": problem["budget"]*4//5}


def cases(table):
    check(table["archive_sha256"] == PANEL and table["version"] == VERSION, "panel")
    sequence = product(PROFILES, range(7501, 7506), ("initial", "combined"))
    archived = decode(HOME / "certificates.jsonl.gz", PANEL)
    for idx, ((profile, seed, phase), row, case) in enumerate(zip(sequence, table["rows"], archived, strict=True)):
        check(case.keys() == {"problem", "certificates"}, "row")
        p, pair = case["problem"], case["certificates"]
        check(set(pair) == set(METHODS), "methods")
        size, staff = PROFILES[profile]
        check([size, staff] == [p["n"], len(p["staff"])], "population")
        facts = dict(seed=seed, phase=phase, profile=profile, n=size, staff=staff, offers=len(p["offers"]),
                     order=METHODS if not idx % 2 else METHODS[::-1], problem_sha256=stamp(p))
        same(facts, {k: row[k] for k in facts}, "pair identity")
        if phase == "initial":
            check(not p["prior"] and not p["blocked"], "initial state")
            expected = revised(p, pair["v0"]["original"]["rows"], seed)
        else:
            same(expected, p, "change from v0")
        for name in METHODS:
            check(stamp(pair[name]["original"]) == row[name]["schedule_sha256"], "schedule owner")
            check(stamp(pair[name]) == row[name]["certificate_sha256"], "claim owner")
        yield row, p, pair

