"""Register, seal, score and independently replay the fixed causal P07 comparison."""

import argparse
from collections import Counter
import csv
import gzip
from io import StringIO
import json
from pathlib import Path
from time import perf_counter

from improvements.service import arrival_grade, arrival_trial, causal, causal_grade, grade, trial
from quality.shift_review.ledger import Shift
from research.appointment_trial import registry
from research.appointment_trial.registry import digest, encode, need, same, sha
from research.shift_assignment.market import NOTICE, UNIT, prepare
from research.shift_assignment.plan import Board

HERE = Path(__file__).resolve().parent
PACK = HERE / "evidence"
SEEDS = range(28709001, 28709257)
ARCHIVE = "schedules.ndjson.gz"
SCENES = ("mixed", "late15")
FIELDS = ("booked", "score_R30", "net_R30", "bad_R30", "cancel_R30", "score_delta",
          "net_delta", "bad_delta", "rescued", "new_bad", "cancel_delta", "added", "lost",
          "wait_longer", "wait_shorter", "raw_down", "distance_up")


def protocol():
    old = {k for _, _, k in trial.cases()} | set(arrival_trial.SEEDS)
    for file in ("incident/PLAN.json", "trial/plan.json"):
        old.update(trial.read(registry.BASE / "reports" / "appointment" / file))
    need(len(SEEDS) == 256 and old.isdisjoint(SEEDS), "Overlapping P07 seeds")
    sources = arrival_trial.protocol()["sources"]
    for p in (HERE/"PROTOCOL.md", HERE/"__main__.py", HERE/"__init__.py",
              trial.HERE/"causal.py", trial.HERE/"causal_grade.py", trial.HERE/"arrival_grade.py"):
        sources[p.relative_to(registry.BASE).as_posix()] = sha(p.read_bytes().replace(b"\r\n", b"\n"))
    return dict(notice=NOTICE, schema="arrival-check/1", source="b337c20", profile="small",
                scenario="absence", methods=["R30", "causal"], scenes=list(SCENES),
                seeds=list(SEEDS), hashes=sources, code_sha256=digest(sources))


def registered(path):
    doc = trial.read(path/"registration.json")
    same(protocol(), doc["protocol"], "Protocol drift")
    return doc


def plan(seed):
    # The historical solver accepts only the public problem. It has no lead vector.
    raw = trial.plan("holdout", "absence", seed)
    p = prepare(seed, "absence", "small")[0]
    same(digest(p), raw["input_sha256"], "Public input drift")
    anchor = raw["options"][raw["selected"]]
    raw["variants"] = {"causal": causal.decide(p, anchor, radius=15)}
    return raw


def seal(path, env):
    doc = registered(path)
    same(env, doc["environment"], "Environment drift")
    started, clock = trial.now(), perf_counter()
    records = []
    for seed in SEEDS:
        records.append(plan(seed))
        if len(records) % 64 == 0:
            print("planned", len(records), flush=True)
    raw = b"".join(encode(r)+b"\n" for r in records)
    proof = dict(notice=NOTICE, started_utc=started, sealed_utc=trial.now(),
                 elapsed_seconds=round(perf_counter()-clock, 3), count=len(records),
                 registration_sha256=digest(doc), schedules_sha256=sha(raw),
                 status=dict(Counter("/".join(r["status"]) for r in records)))
    trial.write(path/ARCHIVE, gzip.compress(raw, compresslevel=9, mtime=0))
    trial.save(path/"seal.json", proof)
    print("seal", digest(proof))


def opened(path):
    doc, proof = registered(path), trial.read(path/"seal.json")
    same(proof["registration_sha256"], digest(doc), "Wrong registration")
    with gzip.open(path/ARCHIVE, "rb") as f:
        raw = f.read(4_000_001)
    need(len(raw) <= 4_000_000 and sha(raw) == proof["schedules_sha256"], "Wrong schedules")
    records = [registry.decode(row) for row in raw.splitlines()]
    same([r["seed"] for r in records], list(SEEDS), "Wrong or missing shifts")
    same(dict(Counter("/".join(r["status"]) for r in records)), proof["status"], "Solver status")
    need(len(records) == proof["count"], "Count")
    return records


def case(record):
    seed = record["seed"]
    p, d = prepare(seed, "absence", "small")
    same(digest(p), record["input_sha256"], "Wrong problem")
    b, book = Board(p), Shift(p)
    try:
        same(grade._anchor(p, record["options"]), record["selected"], "Wrong R30")
        old = record["options"][record["selected"]]
        new = record["variants"]["causal"]
        same(causal.decide(p, old, radius=15), new, "Changed causal schedule")
        for scene, leads, _ in arrival_grade.scenarios(seed, b.n):
            if scene not in SCENES:
                continue
            base, _ = causal_grade.checked(b, book, old, d, leads, 15)
            after, _ = causal_grade.checked(b, book, new, d, leads, 15)
            # Always score adverse cases. No assertion of a positive result here.
            row, _ = arrival_grade.outcomes(base, after, scene, "descriptive")
            yield scene, row, digest([base, after])
    finally:
        b.prefix.cache_clear()


def summarize(rows):
    need(len(rows) == len(SEEDS), "Incomplete scenario")
    net = grade.distribution([q["net_delta"] for q in rows])
    totals = {k: sum(q[k] for q in rows) for k in FIELDS}
    accepted = net["t95"][0] > 0 and all(totals[k] == 0 for k in ("new_bad", "lost", "wait_longer"))
    return dict(net=net, score=grade.distribution([r["score_delta"] for r in rows]),
                totals=totals, accepted=accepted)


def evaluate(path):
    saved = opened(path)
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(("seed", "scene", *FIELDS, "outcome_sha256", "notice"))
    groups = {s: [] for s in SCENES}
    for r in saved:
        for scene, row, checksum in case(r):
            groups[scene].append(row)
            writer.writerow((r["seed"], scene, *(row[k] for k in FIELDS), checksum, NOTICE))
    data = buf.getvalue().encode()
    results = {k: summarize(v) for k, v in groups.items()}
    return dict(notice=NOTICE, unit=UNIT, count=len(saved), csv_sha256=sha(data),
                seal_sha256=digest(trial.read(path/"seal.json")), results=results,
                accepted=all(v["accepted"] for v in results.values())), data


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("action", choices=("register", "seal", "score", "verify"))
    parser.add_argument("path", nargs="?", type=Path, default=PACK)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    path = args.path
    with registry.one_thread() as env:
        if args.action == "register":
            doc = dict(utc=trial.now(), protocol=protocol(), environment=env)
            path.mkdir(parents=True, exist_ok=False)
            trial.save(path/"registration.json", doc)
            print("registration", digest(doc))
        elif args.action == "seal":
            seal(path, env)
        else:
            report, csv_data = evaluate(path)
            if args.action == "score":
                trial.write(path/"shifts.csv", csv_data)
                trial.save(path/"summary.json", report)
            same(report, trial.read(path/"summary.json"), "Changed score")
            need((path/"shifts.csv").read_bytes().replace(b"\r\n", b"\n") == csv_data, "Changed CSV")
            print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
