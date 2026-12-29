"""Đăng ký và chốt lô thử giờ đến độc lập với phần thử ban đầu."""

from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from time import perf_counter

from research.appointment_trial import registry
from research.appointment_trial.registry import digest, encode, need, same, sha
from research.shift_assignment import market
from research.shift_assignment.plan import Board
from . import arrivals, idle, trial

SEEDS = range(71844701, 71844957)
PACK = trial.PACK / "arrival"
ARCHIVE = "decisions.ndjson.gz"


def protocol():
    old = {seed for _, _, seed in trial.cases()}
    for name in ("incident/PLAN.json", "trial/plan.json"):
        old.update(trial.read(registry.BASE / "reports" / "appointment" / name))
    need(len(SEEDS) == 256 and old.isdisjoint(SEEDS), "Trùng hạt thử giờ đến")
    sources = trial.protocol()["sources"]
    for name in ("ARRIVAL_PLAN.md", "arrival_trial.py", "arrivals.py", "idle.py", "grade.py"):
        path = trial.HERE / name
        sources[path.relative_to(registry.BASE).as_posix()] = sha(path.read_bytes().replace(b"\r\n", b"\n"))
    return dict(schema="service-arrival/1", notice=market.NOTICE, primary="idle", comparator="R30",
                scenario="absence", profile="small", first=SEEDS.start, last=SEEDS.stop - 1,
                count=len(SEEDS), seed_sha256=digest(list(SEEDS)), parent=digest(trial.protocol()),
                code_sha256=digest(sources), sources=sources)


def register(out):
    out.mkdir(parents=True, exist_ok=True)
    with registry.one_thread() as env:
        doc = dict(utc=trial.now(), protocol=protocol(), environment=env)
        trial.save(out / "registration.json", doc)
        print("registration", digest(doc))


def registration(out):
    doc = trial.read(out / "registration.json")
    same(doc["protocol"], protocol(), "Đăng ký đã thay đổi")
    return doc


def plan(seed):
    rec = trial.plan("arrival", "absence", seed)
    p = market.prepare(seed, "absence", "small")[0]
    same(digest(p), rec["input_sha256"], "Khác đầu vào")
    anchor = rec["options"][rec["selected"]]
    b = Board(p)
    try:
        booked = idle._openings(b)
        rec["variants"] = dict(
            aligned=rec["variants"]["aligned"], punctual=arrivals.punctual(b, anchor),
            by_arrival=[sorted(row, key=lambda i: max(p["cut"], booked.get(i, 0))) for row in anchor],
            idle=idle.decide(p, anchor), robust=idle.decide(p, anchor, radius=15))
        for routes in rec["variants"].values():
            b.check(routes)
        return rec
    finally:
        b.prefix.cache_clear()


def lock(out):
    doc = registration(out)
    start = trial.now()
    clock = perf_counter()
    with registry.one_thread() as env:
        same(env, doc["environment"], "Môi trường thay đổi")
        dataset = []
        for seed in SEEDS:
            dataset.append(plan(seed))
            if len(dataset) % 64 == 0:
                print("planned", len(dataset), flush=True)
    raw = b"".join(encode(row) + b"\n" for row in dataset)
    proof = dict(notice=market.NOTICE, started_utc=start, sealed_utc=trial.now(),
                 elapsed_seconds=round(perf_counter() - clock, 3),
                 registration_sha256=digest(doc), plans_sha256=sha(raw), count=len(dataset),
                 status=dict(Counter("/".join(r["status"]) for r in dataset)))
    trial.write(out / ARCHIVE, gzip.compress(raw, compresslevel=9, mtime=0))
    trial.save(out / "seal.json", proof)
    print("seal", digest(proof), proof["plans_sha256"])


def opened(out):
    doc = registration(out)
    proof = trial.read(out / "seal.json")
    same(proof["registration_sha256"], digest(doc), "Khác bản đăng ký")
    with gzip.open(out / ARCHIVE, "rb") as stream:
        raw = stream.read(4_000_001)
    need(len(raw) <= 4_000_000 and sha(raw) == proof["plans_sha256"], "Khác lịch đã chốt")
    dataset = [json.loads(x) for x in raw.splitlines()]
    same([r["seed"] for r in dataset], list(SEEDS), "Sai tập hạt")
    same(dict(Counter("/".join(r["status"]) for r in dataset)), proof["status"], "Sai trạng thái")
    need(len(dataset) == proof["count"], "Sai số ca")
    return dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "lock"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(market.NOTICE)
    (register if args.action == "register" else lock)(args.out)


if __name__ == "__main__":
    main()
