"""Revision limited to the P03 planner. Preserve original runs, validators and lock."""

import argparse
import csv
import gzip
from importlib import import_module
import io
import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import fmean
import time
from zipfile import ZipFile, ZIP_STORED
from . import pilots as first
from .registry import ROOT, canonical, digest, load_plan, HEX
from .runner import atomic, lease, put, read, require, now
from .publication import archive_entry, take, close
from .statistics import holm
from retail_lab import DISCLAIMER
from retail_lab.engine import resources
from quality.adaptive.verify import verify_bytes

HOME = ROOT / "pilots"
LOCK = HOME / "revision.json"
KEY = "deposits"
ROSTER = first.ROSTER
CASES = first.SCENARIOS
PUBLIC = ROOT / "adaptive"
NEW = ROOT / "repair" / KEY
INITIAL = HOME / "round1/pilot-plan.json"


def check_plan(data):
    old = first.load_seeds(INITIAL)
    data = data.replace(b"\r\n", b"\n")
    require(
        digest(data) == (HOME / "plan-2.sha256").read_text(encoding="utf8").split()[0], "Wrong plan"
    )
    plan = json.loads(data)
    require(
        set(plan) == set(old) and all(plan[k] == old[k] for k in old if k != KEY),
        "Other cohort changed",
    )
    new = plan[KEY]
    previous = [
        old,
        load_plan(ROOT / "evidence/confirmation-plan.json"),
        read(ROOT / "evidence/round1/confirmation-plan.json"),
    ]
    previous_seeds = {v for batch in previous for row in batch.values() for v in row}
    require(
        type(new) is list
        and len(new) == 100
        and all(type(v) is int and 10**7 <= v < 2**31 for v in new)
        and len(set(new)) == 100
        and previous_seeds.isdisjoint(new),
        "Cohort overlap or invalid seed",
    )
    return plan


def identity():
    original = first.identity()
    require(original == read(first.LOCK), "Original policies changed")
    extra = [HOME / "plan-2.sha256", INITIAL, HOME / "round1/README.md", Path(__file__).resolve()]
    extra.extend(NEW / name for name in ("__init__.py", "api.py", "solver.py"))
    extra.append(NEW.parent / "__init__.py")
    additions = {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
        for p in extra
    }
    item = dict(previous=original["code_hash"], sources=additions)
    return dict(**item, code_hash=digest(canonical(item)))


def locks():
    result = identity()
    require(read(LOCK) == result, "Revision lock mismatch")
    return {n: result["code_hash" if n == KEY else "previous"] for n in ROSTER}


def solve(seed, case):
    return json.loads(canonical(import_module("repair.deposits.api").run(seed, case)))


def checked(n, s, c, lock, blob, raw, recompute):
    # P03 deliberately retains the same finite-domain proof and ledger audit.
    r, m = first.recall(n, s, c, lock, blob, raw, resolve=recompute and n != KEY)
    if recompute and n == KEY:
        require(canonical(solve(s, c)) == canonical(r), f"P03 re-solve differs for {s} {c}")
    return r, m


def step(folder, seed, case, lock):
    path = folder / "records" / str(seed) / case
    blob, meta = (path / f for f in first.FILES)
    if meta.exists():
        return (*checked(KEY, seed, case, lock, blob.read_bytes(), meta.read_bytes(), True), True)
    t = time.perf_counter()
    record = solve(seed, case)
    mid = time.perf_counter()
    sha = first.validate(KEY, record, seed, case)
    timing = dict(
        solve_s=mid - t, audit_s=time.perf_counter() - mid, peak_mib=resources()["process_peak_MiB"]
    )
    compressed = gzip.compress(canonical(record), compresslevel=6, mtime=0)
    m = dict(
        study=KEY,
        scenario=case,
        seed=seed,
        status="VERIFIED",
        code_hash=lock,
        timing=timing,
        disclaimer=DISCLAIMER,
        sha256=sha,
        compressed_sha256=digest(compressed),
        created=now(),
        versions=first.versions(),
    )
    atomic(blob, compressed)
    put(meta, m)
    return (
        *first.recall(KEY, seed, case, lock, blob.read_bytes(), meta.read_bytes(), deep=False),
        False,
    )


def batch(root, seeds, source):
    folder = root / KEY
    with lease(folder):
        state = folder / "progress.json"
        spec = dict(
            study=KEY,
            seeds=seeds,
            versions=first.versions(),
            code_hash=source,
            disclaimer=DISCLAIMER,
        )
        config = folder / "spec.json"
        if config.exists():
            require(spec == read(config), "Unknown or changed run")
        else:
            require(not (folder / "records").exists(), "Missing run identity")
            put(config, spec)
        saved = folder / "index.json"
        prior = saved.read_bytes() if saved.exists() else None
        if state.exists() and read(state)["state"] == "VERIFIED":
            require(prior is not None, "Missing completion index")
        index = []
        reused = 0

        def progress(status, **kw):
            put(
                state,
                dict(
                    state=status,
                    checked=len(index),
                    total=len(seeds) * 3,
                    reused=reused,
                    updated=now(),
                    **kw,
                ),
            )

        progress("RUNNING")
        try:
            for i, s in enumerate(seeds, 1):
                records = []
                for case in CASES:
                    r, m, hit = step(folder, s, case, source)
                    require(m["versions"] == spec["versions"], "Version changed")
                    records.append(r)
                    index.append(m)
                    reused += int(hit)
                    progress("RUNNING")
                first.paired_inputs(KEY, records)
                if i % 10 == 0 or i == len(seeds):
                    require(source == locks()[KEY], "Source changed")
                    print(f"{KEY} {i}/{len(seeds)}", flush=True)
            if prior is None:
                put(saved, index)
            else:
                require(
                    prior == canonical(index) + b"\n" and saved.read_bytes() == prior,
                    "Changed measurements",
                )
            progress("VERIFIED")
        except BaseException as exc:
            progress("STOPPED", reason=type(exc).__name__, detail=str(exc)[:180])
            with (folder / "failures.jsonl").open("ab") as log:
                log.write(canonical(read(state)) + b"\n")
            raise


def from_runs(sources, plan, hashes, archive):
    expected = {}
    for n in ROSTER:
        base = sources[n] / n
        spec = read(base / "spec.json")
        require(
            spec
            == dict(
                study=n,
                seeds=plan[n],
                versions=first.versions(),
                code_hash=hashes[n],
                disclaimer=DISCLAIMER,
            ),
            "Run spec mismatch",
        )
        state = read(base / "progress.json")
        require(
            state["state"] == "VERIFIED" and state["checked"] == state["total"] == 300,
            "Incomplete run",
        )
        index = read(base / "index.json")
        require(len(index) == 300, "Incomplete index")
        for (s, c), m in zip(((s, c) for s in plan[n] for c in CASES), index, strict=True):
            expected[n, s, c] = canonical(m) + b"\n"

    def fetch(n, s, c):
        folder = sources[n] / n / "records" / str(s) / c
        pair = [(folder / f).read_bytes() for f in first.FILES]
        require(pair[1] == expected[n, s, c], "Manifest changed")
        for f, b in zip(first.FILES, pair, strict=True):
            archive_entry(archive, f"{n}/{s}/{c}/{f}", b)
        return pair

    return fetch


def summarize(plan, hashes, fetch, resolve):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(first.HEAD)
    studies = {}
    count = 0
    software = None
    for n, methods in ROSTER.items():
        clusters = []
        dims = set()
        timings = []
        details = {c: {k: [] for k in methods} for c in CASES}
        for i, seed in enumerate(plan[n], 1):
            records = []
            scores = []
            for c in CASES:
                r, m = checked(n, seed, c, hashes[n], *fetch(n, seed, c), resolve)
                records.append(r)
                timings.append(m["timing"])
                dims.add((r["unit"], r["n"]))
                if software is None:
                    software = m["versions"]
                require(software == m["versions"], "Mixed execution environments")
                scores.append({k: r["methods"][k]["score"] for k in methods})
                for k, value in scores[-1].items():
                    role = k if k in ("candidate", "reference") else "alternative"
                    writer.writerow((n, seed, c, k, role, value, 0, m["sha256"]))
                    details[c][k].append(r["methods"][k])
                    count += 1
            first.paired_inputs(n, records)
            clusters.append(scores)
            if i % 10 == 0:
                print(n, i, "of", len(plan[n]), flush=True)
        require(len(dims) == 1, "Inconsistent population")
        unit, size = dims.pop()
        totals = {k: math.fsum(t[k] for t in timings) for k in ("solve_s", "audit_s")}
        totals["peak_mib"] = max(t["peak_mib"] for t in timings)
        stats = first.analyze(n, clusters)
        for c in CASES:
            stats["scenarios"][c]["indicators"] = {k: observed(v) for k, v in details[c].items()}
        studies[n] = dict(**stats, unit=unit, n=size, timing=totals, source=hashes[n])
    adjusted = holm({k: v["primary"]["p_two_sided"] for k, v in studies.items()})
    for k, p in adjusted.items():
        studies[k]["holm_p"] = p
    table = output.getvalue().encode()
    report = dict(
        disclaimer=DISCLAIMER,
        versions=software,
        observations_sha256=digest(table),
        rows=count,
        studies=studies,
        code_hash=hashes[KEY],
    )
    verify_bytes(table, canonical(report))
    return table, report


def observed(rows):
    fields = set.intersection(*(set(row) for row in rows))
    metrics = {
        k: fmean(row[k] for row in rows)
        for k in fields
        if all(type(row[k]) in (float, int) for row in rows)
    }
    return dict(mean=metrics, negative_scores=sum(row["score"] < 0 for row in rows))


def publish(raw, original, amended, folder, archive):
    hashes = locks()
    raw = raw.replace(b"\r\n", b"\n")
    plan = check_plan(raw)
    require(not folder.exists() and not archive.exists(), "Choose unused outputs")
    archive.parent.mkdir(exist_ok=True, parents=True)
    partial = archive.with_suffix(".partial")
    with ZipFile(partial, "x", compression=ZIP_STORED) as z:
        sources = {n: amended if n == KEY else original for n in ROSTER}
        fetch = from_runs(sources, plan, hashes, z)
        table, doc = summarize(plan, hashes, fetch, True)
    require(
        locks() == hashes and doc["versions"] == first.versions(),
        "Resolutions used different versions",
    )
    doc["archive_sha256"] = digest(partial.read_bytes())
    folder.mkdir(parents=True, exist_ok=False)
    atomic(folder / "pilot-plan.json", raw)
    atomic(folder / "observations.csv", table)
    put(folder / "summary.json", doc)
    partial.rename(archive)


def verify(folder, archive=None, recompute=False):
    require(not recompute or archive is not None, "Attach an archive to re-solve")
    hashes = locks()
    plan = check_plan((folder / "pilot-plan.json").read_bytes())
    table = (folder / "observations.csv").read_bytes().replace(b"\r\n", b"\n")
    raw = (folder / "summary.json").read_bytes()
    stats = verify_bytes(table, raw)
    doc = json.loads(raw)
    require(
        doc.get("rows") == 8700
        and doc.get("code_hash") == hashes[KEY]
        and doc.get("observations_sha256") == digest(table)
        and HEX.fullmatch(doc.get("archive_sha256", ""))
        and set(doc.get("versions", {})) == set(first.versions())
        and all(
            type(v) is str and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v)
            for v in doc["versions"].values()
        ),
        "Missing metadata",
    )
    negatives = Counter(
        (row["study"], row["scenario"], row["method"])
        for row in csv.DictReader(io.StringIO(table.decode()))
        if float(row["score"]) < 0
    )
    for n, r in doc["studies"].items():
        for case, data in r["scenarios"].items():
            require(set(data.get("indicators", {})) == set(ROSTER[n]), "Incomplete indicators")
            for k, indicator in data["indicators"].items():
                means = indicator["mean"]
                require(
                    type(indicator["negative_scores"]) is int
                    and indicator["negative_scores"] == negatives[n, case, k]
                    and means.get("violations") == 0
                    and close(means["score"], data["means"][k])
                    and all(type(v) in (int, float) and math.isfinite(v) for v in means.values()),
                    "Indicator inconsistent with scores",
                )
        require(
            r.get("source") == hashes[n]
            and type(r["n"]) is int
            and r["n"] > 0
            and type(r["unit"]) is str
            and r["unit"].strip()
            and set(r["timing"]) == {"solve_s", "audit_s", "peak_mib"}
            and all(
                type(v) in (int, float) and math.isfinite(v) and v >= 0
                for v in r["timing"].values()
            ),
            "Invalid description",
        )
    keys = [
        (r["study"], int(r["seed"]), r["scenario"], r["method"])
        for r in csv.DictReader(io.StringIO(table.decode()))
    ]
    require(
        keys == [(n, s, c, k) for n in ROSTER for s in plan[n] for c in CASES for k in ROSTER[n]],
        "Changed order or sample",
    )
    if archive:
        packed = archive.read_bytes()
        require(digest(packed) == doc["archive_sha256"], "Wrong archive")
        with ZipFile(io.BytesIO(packed)) as z:
            require(
                len(z.namelist()) == len(set(z.namelist())) == 3000, "Unexpected archive members"
            )

            def fetch(n, s, c):
                return [take(z, f"{n}/{s}/{c}/{f}", 8 * 1024**2) for f in first.FILES]

            reproduced, summary = summarize(plan, hashes, fetch, recompute)
        summary["archive_sha256"] = digest(packed)
        require(reproduced == table and close(doc, summary), "Recomputed archive differs")
    require(hashes == locks(), "Policies changed")
    print(stats["rows"], "scores verified.", "Archive audited." if archive else "Table only.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("freeze")
    run = sub.add_parser("run")
    run.add_argument("study", choices=ROSTER)
    run.add_argument("--seed", type=int, required=True)
    run.add_argument("--scenario", choices=CASES, required=True)
    run.add_argument("--out", type=Path, required=True)
    confirm = sub.add_parser("confirm")
    confirm.add_argument("study", choices=[*ROSTER, "all"])
    confirm.add_argument("--plan", type=Path, default=PUBLIC / "pilot-plan.json")
    confirm.add_argument("--out", type=Path, required=True)
    pub = sub.add_parser("publish")
    pub.add_argument("--plan", type=Path, required=True)
    pub.add_argument("--original", type=Path, required=True)
    pub.add_argument("--amended", type=Path, required=True)
    pub.add_argument("--folder", type=Path, required=True)
    pub.add_argument("--archive", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--folder", type=Path, default=PUBLIC)
    check.add_argument("--archive", type=Path)
    check.add_argument("--resolve", action="store_true")
    args = parser.parse_args()
    print(DISCLAIMER, flush=True)
    if args.cmd == "freeze":
        require(not LOCK.exists(), "Lock already exists")
        put(LOCK, identity())
    elif args.cmd == "verify":
        verify(args.folder, args.archive, args.resolve)
    elif args.cmd == "publish":
        publish(args.plan.read_bytes(), args.original, args.amended, args.folder, args.archive)
    elif args.cmd == "run":
        hashes = locks()
        args.out.mkdir(parents=True, exist_ok=False)
        n = args.study
        r, m, _ = (
            step(args.out, args.seed, args.scenario, hashes[n])
            if n == KEY
            else first.step(args.out, n, args.seed, args.scenario, hashes[n])
        )
        print({k: r["methods"][k]["score"] for k in ROSTER[n]})
        print(r["unit"], m["sha256"], args.out)
    else:
        hashes = locks()
        plan = check_plan(args.plan.read_bytes())
        for n in ROSTER if args.study == "all" else [args.study]:
            if n == KEY:
                batch(args.out, plan[n], hashes[n])
            else:
                first.batch(args.out, n, plan[n], read(first.LOCK))


if __name__ == "__main__":
    main()
