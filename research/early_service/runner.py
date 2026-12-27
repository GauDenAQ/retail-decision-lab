"""Small, closed development grid. No raw paths, environment identifiers or evaluation input."""

from __future__ import annotations

import gzip
from hashlib import sha256
from pathlib import Path
import json
import time

from . import NOTICE, OPENINGS, SCENES
from .policy import Rule
from .study import dataset, need, paired, spec

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "development.json.gz"
RULES = (tuple(Rule(style, price, 150) for price in (30, 72, 180) for style in OPENINGS)
         + tuple(Rule(style, 72, surge) for surge in (0, 110) for style in ("locked", "joint", "menu")))


def canonical(record):
    return json.dumps(record, sort_keys=True, allow_nan=False, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def capture(seed, old):
    data, _, paths, records = paired(seed, RULES, old_cards=old)
    schedules, traces, panels = {}, {}, {}
    for method, cases in records.items():
        panels[method] = {}
        for scene in SCENES:
            row = cases[scene]
            triples = [[r["id"], r["day"], r["target"]] for r in row["schedule"]]
            identifier = row["card"]["decision_hash"]
            key = spec.digest(row["trace"])
            need(spec.digest(triples) == identifier, "Plan digest mismatch")
            schedules[identifier] = triples
            traces[key] = row["trace"]
            panels[method][scene] = dict(trace=key, **row["card"])
    return dict(seed=seed, data=spec.digest(data, ordered=True), schedules=schedules,
                path_hash={name: spec.digest(x.tolist()) for name, x in paths.items()},
                traces=traces, panels=panels)


def generate():
    seeds, _, old = dataset()
    start = time.process_time()
    batch = []
    for pos, seed in enumerate(seeds, 1):
        batch.append(capture(seed, old))
        spent = time.process_time()-start
        print(f"{pos}/32 · {spent:.2f} CPU s", flush=True)
        need(spent < 580, "Pilot CPU ceiling")
    payload = dict(disclaimer=NOTICE, phase="development", unit="nghìn đồng / 14 ngày",
                   n=len(batch), rules=[r.name for r in RULES], records=batch)
    return canonical(payload)+b"\n"


def run(write):
    print(NOTICE, flush=True)
    if write and ARCHIVE.exists():
        raise FileExistsError("Existing development run must be preserved")
    computed = generate()
    if write:
        with ARCHIVE.open("xb") as f:
            f.write(gzip.compress(computed, compresslevel=6, mtime=0))
    need(gzip.decompress(ARCHIVE.read_bytes()) == computed, "Different output on replay")
    return dict(sha256_lf=sha256(computed).hexdigest(), bytes=ARCHIVE.stat().st_size)
