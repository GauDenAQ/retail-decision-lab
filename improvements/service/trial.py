"""Khóa kế hoạch, sau đó khóa lịch. Pha này không chấm các đường thời lượng."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
from time import perf_counter

from research.appointment_trial import registry, solver
from research.appointment_trial.registry import digest, encode, need, same, sha
from research.shift_assignment import market
from . import policy

HERE = Path(__file__).resolve().parent
PACK = HERE / "evidence"
GROUPS = (
    ("dev", "absence", 71840101, 64),
    ("main", "absence", 71842101, 512),
    ("stress", "cluster", 71843101, 128),
)
ARCHIVE = "plans.ndjson.gz"


def cases():
    for group, scene, first, count in GROUPS:
        for seed in range(first, first + count):
            yield group, scene, seed


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write(path, payload):
    with path.open("xb") as out:
        out.write(payload)


def save(path, data):
    write(path, json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8") + b"\n")


def read(path):
    return json.loads(path.read_bytes())


def protocol():
    rows = list(cases())
    seeds = {s for _, _, s in rows}
    need(len(rows) == len(seeds) == 704, "Lặp hạt hoặc sai số ca")
    old = {}
    for name in ("incident/PLAN.json", "trial/plan.json"):
        past = read(registry.BASE / "reports" / "appointment" / name)
        need(len(set(past)) == 1024 and seeds.isdisjoint(past), "Trùng hạt P07")
        old[name] = digest(past)
    sources = registry.sources()
    for name in ("__init__.py", "policy.py", "trial.py", "PROTOCOL.md"):
        path = HERE / name
        sources[path.relative_to(registry.BASE).as_posix()] = sha(path.read_bytes().replace(b"\r\n", b"\n"))
    return dict(schema="service-order/1", notice=market.NOTICE, groups=list(GROUPS),
                generation="research.shift_assignment.market.prepare", profile="small",
                delay=policy.DELAY, fee=policy.FEE, prefix_cap=policy.LIMIT,
                primary="aligned", comparator="R30", variants=list(policy.VARIANTS),
                solver_seconds=solver.SECONDS, solver_nodes=solver.NODE_CAP,
                previous_plans=old, seeds_sha256=digest(rows),
                code_sha256=digest(sources), sources=sources)


def register(out):
    out.mkdir(parents=True, exist_ok=True)
    with registry.one_thread() as env:
        doc = dict(utc=now(), protocol=protocol(), environment=env)
        save(out / "registration.json", doc)
        print("registration", digest(doc))


def registration(out):
    doc = read(out / "registration.json")
    same(doc["protocol"], protocol(), "Mã quyết định, giao thức hoặc tập hạt đã thay đổi")
    return doc


def plan(group, scene, seed):
    p = market.prepare(seed, scene, "small")[0]
    before = digest(p)
    base, _, meta, _ = solver.decide(p)
    status = [meta["p07"], meta["nominal"]["lp"], meta["nominal"]["mip"]]
    need("error" not in status and meta["passes"] == 4, "Trạng thái bộ giải")
    options = {k: v["routes"] for k, v in base.items()}
    visible = digest(options)
    selected, variants = policy.comparison(p, options)
    same([before, visible], [digest(p), digest(options)], "Thay đổi dữ liệu khi quyết định")
    return dict(group=group, scene=scene, seed=seed, input_sha256=before,
                options=options, selected=selected, variants=variants, status=status)


def lock(out):
    doc = registration(out)
    started = now()
    t0 = perf_counter()
    with registry.one_thread() as env:
        same(env, doc["environment"], "Môi trường thay đổi sau đăng ký")
        locked = []
        for case in cases():
            locked.append(plan(*case))
            if len(locked) % 64 == 0:
                print("planned", len(locked), flush=True)
    raw = b"".join(encode(r) + b"\n" for r in locked)
    proof = dict(notice=market.NOTICE, started_utc=started, sealed_utc=now(),
                 elapsed_seconds=round(perf_counter() - t0, 3),
                 registration_sha256=digest(doc), plans_sha256=sha(raw), count=len(locked),
                 status=dict(Counter("/".join(r["status"]) for r in locked)))
    write(out / ARCHIVE, gzip.compress(raw, compresslevel=9, mtime=0))
    save(out / "seal.json", proof)
    print("seal", digest(proof), proof["plans_sha256"])


def opened(out):
    doc = registration(out)
    proof = read(out / "seal.json")
    same(proof["registration_sha256"], digest(doc), "Khác bản đăng ký")
    with gzip.open(out / ARCHIVE, "rb") as stream:
        raw = stream.read(8_000_001)
    need(len(raw) <= 8_000_000 and sha(raw) == proof["plans_sha256"], "Lịch khác dấu chốt")
    records = [json.loads(x) for x in raw.splitlines()]
    same([(r["group"], r["scene"], r["seed"]) for r in records], list(cases()), "Sai thứ tự")
    same(dict(Counter("/".join(r["status"]) for r in records)), proof["status"], "Sai trạng thái")
    need(len(records) == proof["count"], "Thiếu lịch")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "lock"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(market.NOTICE)
    (register if args.action == "register" else lock)(args.out)


if __name__ == "__main__":
    main()
