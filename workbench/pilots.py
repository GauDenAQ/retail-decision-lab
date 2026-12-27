"""Prospective evaluation of five policies under three correlated scenarios."""

import argparse
from datetime import datetime, timezone
import csv
import gzip
import io
import json
import math
import re
from importlib import import_module
from importlib.metadata import version
from pathlib import Path
import platform
from statistics import fmean
import time
from zipfile import ZipFile, ZIP_STORED

import lab  # noqa: F401
from retail_lab import DISCLAIMER
from retail_lab.engine import resources
from .registry import ROOT, HEX, canonical, digest, load_plan
from .runner import atomic, lease, now, put, read, require, unpack
from .statistics import holm, paired
from .publication import archive_entry, take, close

ROSTER = {
    "pricing": ("candidate", "reference", "baseline", "guard", "worst"),
    "deposits": ("candidate", "reference", "baseline", "balance", "uniform", "marginal"),
    "reserves": ("candidate", "reference", "baseline", "scenario_v2", "fixed_10"),
    "shifts": (
        "candidate",
        "reference",
        "baseline",
        "threshold",
        "old_candidate",
        "staged",
        "delayed",
    ),
    "refill": ("candidate", "reference", "baseline", "simple", "state", "naive"),
}
SCENARIOS = ("base", "shift", "reversal")
PILOTS = ROOT / "pilots"
PUBLIC = ROOT / "adaptive"
LOCK = PILOTS / "freeze.json"
HEAD = ("study", "seed", "scenario", "method", "role", "score", "violations", "sha256")
DEVS = dict(pricing=4601, deposits=4501, reserves=4201, shifts=4301, refill=4401)


def load_seeds(path):
    raw = (path if isinstance(path, bytes) else path.read_bytes()).replace(b"\r\n", b"\n")
    require(
        digest(raw) == (PILOTS / "plan.sha256").read_text(encoding="utf8").split()[0],
        "Commitment mismatch",
    )
    plan = json.loads(raw)
    require(
        set(plan) == set(ROSTER) and all(type(v) is list and len(v) == 100 for v in plan.values()),
        "Incomplete seed table",
    )
    values = [s for seeds in plan.values() for s in seeds]
    require(
        all(type(s) is int and 10**7 <= s < 2**31 for s in values) and len(set(values)) == 500,
        "Invalid seeds",
    )
    previous = [
        load_plan(ROOT / "evidence/confirmation-plan.json"),
        read(ROOT / "evidence/round1/confirmation-plan.json"),
    ]
    require(
        set(values).isdisjoint(s for earlier in previous for row in earlier.values() for s in row),
        "Leaked earlier seed",
    )
    return plan


def identity():
    fixed = [
        "lab.py",
        "requirements.lock",
        "pilots/plan.sha256",
        "pilots/CONTRACT.md",
        "studies/CONTRACT.md",
        "studies/plan.sha256",
        "studies/plan-v2.sha256",
        "quality/adaptive/__init__.py",
        "quality/adaptive/verify.py",
        "quality/adaptive/reference.py",
    ]
    pages = [ROOT / p for p in fixed] + list((ROOT / "configs").glob("*.json"))
    libraries = ["src/retail_lab", "projects", "extensions", "studies", "research/p04_audit"]
    for path in libraries:
        pages.extend(p for p in (ROOT / path).rglob("*.py") if not p.name.startswith("test_"))
    pages.extend(
        ROOT / "workbench" / p
        for p in (
            "__init__.py",
            "registry.py",
            "runner.py",
            "statistics.py",
            "publication.py",
            "pilots.py",
        )
    )
    for name in ROSTER:
        pages.append(PILOTS / name / "PROTOCOL.md")
        pages.extend(p for p in (PILOTS / name).rglob("*.py") if not p.name.startswith("test_"))
        pages.extend(
            p
            for p in (PILOTS / name).glob("*.json")
            if p.stem in ("policy", "config", "parameters", "hyperparameters")
        )
    mapping = {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
        for p in pages
    }
    return {"sources": mapping, "code_hash": digest(canonical(mapping))}


def api(name):
    require(name in ROSTER, "Unknown policy")
    return import_module(f"pilots.{name}.api")


def validate(name, record, seed, scenario, *, deep=True):
    require(
        name in ROSTER and scenario in SCENARIOS and type(seed) is int and 0 <= seed < 2**31,
        "Run key",
    )
    require(
        type(record["seed"]) is int and record["seed"] == seed and record["scenario"] == scenario,
        "Key mismatch",
    )
    require(type(record["n"]) is int and record["n"] > 0, "Bad population size")
    require(
        HEX.fullmatch(record["input_hash"])
        and all(isinstance(record[k], str) and record[k].strip() for k in ("unit", "explanation")),
        "Missing inputs or units",
    )
    require(record.get("disclaimer", DISCLAIMER) == DISCLAIMER, "Wrong disclaimer")
    require(
        set(record["methods"]) == set(ROSTER[name]) == set(record["decisions"]),
        "Invalid policy roster",
    )
    for m in record["methods"].values():
        require(type(m["score"]) in (int, float) and math.isfinite(m["score"]), "Bad score")
        require(type(m["violations"]) is int and m["violations"] == 0, "Infeasible decision")
        require("TIME_LIMIT" not in str(m.get("status", "")), "Unexpected timeout")
    before = canonical(record)
    if deep:
        errors = api(name).audit(record)
        require(
            errors == [] and canonical(record) == before,
            f"Rejected by {name} audit: {str(errors)[:150]}",
        )
    return digest(before)


def paired_inputs(name, records):
    require(
        len(records) == 3 and [r["scenario"] for r in records] == list(SCENARIOS), "Incomplete trio"
    )
    require(len({(r["seed"], r["n"], r["unit"]) for r in records}) == 1, "Mixed cluster")
    if name == "shifts":
        values = [r["world_hash"] for r in records]
        require(len(set(values)) == 1 and HEX.fullmatch(values[0]), "Different latent days")
    else:
        require(len({r["input_hash"] for r in records}) == 1, "Nonpaired input")
        if name == "refill":
            for m in ROSTER[name]:
                require(
                    len({r["methods"][m]["initial_hash"] for r in records}) == 1
                    and HEX.fullmatch(records[0]["methods"][m]["initial_hash"]),
                    "Starting schedule differs",
                )
        else:
            require(
                len({canonical(r["decisions"]) for r in records}) == 1,
                "Different pre-reveal actions",
            )


def produce(name, seed, scenario):
    t = time.perf_counter()
    record = json.loads(canonical(api(name).run(seed, scenario)))
    mid = time.perf_counter()
    sha = validate(name, record, seed, scenario)
    return (
        record,
        sha,
        dict(
            solve_s=mid - t,
            audit_s=time.perf_counter() - mid,
            peak_mib=resources()["process_peak_MiB"],
        ),
    )


def recall(name, seed, scenario, lock, blob, raw, *, deep=True, resolve=False):
    m = json.loads(raw)
    require(
        set(m)
        == {
            "study",
            "seed",
            "scenario",
            "status",
            "code_hash",
            "timing",
            "disclaimer",
            "sha256",
            "compressed_sha256",
            "created",
            "versions",
        }
        and set(m["timing"]) == {"solve_s", "audit_s", "peak_mib"}
        and raw == canonical(m) + b"\n",
        "Invalid metadata structure",
    )
    stamp = datetime.fromisoformat(m["created"])
    require(
        stamp.tzinfo == timezone.utc and stamp.isoformat() == m["created"], "Noncanonical timestamp"
    )
    require(
        m["study"] == name
        and m["scenario"] == scenario
        and type(m["seed"]) is int
        and m["seed"] == seed,
        "Manifest moved",
    )
    require(
        m["code_hash"] == lock and m["status"] == "VERIFIED" and m["disclaimer"] == DISCLAIMER,
        "Invalid manifest",
    )
    require(len(blob) < 8 * 1024**2 and digest(blob) == m["compressed_sha256"], "Bad file checksum")
    for k in ("solve_s", "audit_s", "peak_mib"):
        v = m["timing"][k]
        require(type(v) in (float, int) and math.isfinite(v) and v >= 0, "Measurement invalid")
    data, r = unpack(blob)
    require(
        canonical(r) == data and validate(name, r, seed, scenario, deep=deep) == m["sha256"],
        "Decision mismatch",
    )
    if resolve:
        require(
            canonical(api(name).run(seed, scenario)) == data,
            f"Re-solve differs for {name} {seed} {scenario}",
        )
    return r, m


def step(folder, name, seed, scenario, lock):
    path = folder / "records" / str(seed) / scenario
    blob = path / "record.json.gz"
    meta = path / "manifest.json"
    if meta.exists():
        return (
            *recall(name, seed, scenario, lock, blob.read_bytes(), meta.read_bytes(), resolve=True),
            True,
        )
    record, sha, timing = produce(name, seed, scenario)
    compressed = gzip.compress(canonical(record), compresslevel=6, mtime=0)
    m = dict(
        study=name,
        scenario=scenario,
        seed=seed,
        status="VERIFIED",
        code_hash=lock,
        timing=timing,
        disclaimer=DISCLAIMER,
        sha256=sha,
        compressed_sha256=digest(compressed),
        created=now(),
        versions=versions(),
    )
    atomic(blob, compressed)
    put(meta, m)
    return (
        *recall(name, seed, scenario, lock, blob.read_bytes(), meta.read_bytes(), deep=False),
        False,
    )


def versions():
    return dict(python=platform.python_version(), numpy=version("numpy"), scipy=version("scipy"))


def batch(root, name, seeds, frozen):
    require(name in ROSTER and frozen == identity(), "Changed policy or protocol")
    require(
        0 < len(seeds) == len(set(seeds)) and all(type(s) is int and 0 <= s < 2**31 for s in seeds),
        "Invalid sample",
    )
    folder = root / name
    with lease(folder):
        state = folder / "progress.json"
        spec = dict(
            study=name,
            seeds=seeds,
            code_hash=frozen["code_hash"],
            disclaimer=DISCLAIMER,
            versions=versions(),
        )
        if (folder / "spec.json").exists():
            require(read(folder / "spec.json") == spec, "Cannot mix inputs or software")
        else:
            require(not (folder / "records").exists(), "Missing run identity")
            put(folder / "spec.json", spec)
        count = reused = 0
        index = []
        saved = folder / "index.json"
        prior = saved.read_bytes() if saved.exists() else None
        if state.exists() and read(state)["state"] == "VERIFIED":
            require(prior is not None, "Completed run has no decision index")

        def progress(status, **other):
            put(
                state,
                dict(
                    total=3 * len(seeds),
                    checked=count,
                    reused=reused,
                    state=status,
                    updated=now(),
                    **other,
                ),
            )

        progress("RUNNING")
        try:
            for i, s in enumerate(seeds, 1):
                records = []
                for case in SCENARIOS:
                    r, m, hit = step(folder, name, s, case, frozen["code_hash"])
                    require(m["versions"] == spec["versions"], "Different runtime on resume")
                    records.append(r)
                    index.append(m)
                    reused += int(hit)
                    count += 1
                    progress("RUNNING")
                paired_inputs(name, records)
                if i % 10 == 0 or i == len(seeds):
                    require(frozen == identity(), "Source changed")
                    print(f"{name} {i}/{len(seeds)}", flush=True)
            if prior is not None:
                require(
                    prior == canonical(index) + b"\n" and saved.read_bytes() == prior,
                    "Cannot refresh completed measurements from changed records",
                )
            else:
                put(saved, index)
            progress("VERIFIED")
        except BaseException as error:
            progress("STOPPED", reason=type(error).__name__, detail=str(error)[:190])
            with (folder / "failures.jsonl").open("ab") as f:
                f.write(canonical(read(state)) + b"\n")
            raise


def analyze(name, clusters):
    contrasts = []
    tails = []
    alternatives = [k for k in ROSTER[name] if k != "candidate"]
    for row in clusters:
        cand = [r["candidate"] for r in row]
        ref = [r["reference"] for r in row]
        contrasts.append(fmean(a - b for a, b in zip(cand, ref, strict=True)))
        tails.append(min(cand) - min(ref))
    scenarios = {}
    for j, c in enumerate(SCENARIOS):
        observations = [row[j] for row in clusters]
        means = {m: fmean(r[m] for r in observations) for m in ROSTER[name]}
        comparisons = {m: paired(r["candidate"] - r[m] for r in observations) for m in alternatives}
        scenarios[c] = dict(means=means, paired=comparisons)
    return dict(primary=paired(contrasts), worst=paired(tails), scenarios=scenarios)


def render(plan, lock, fetch, *, resolve=False):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEAD)
    studies = {}
    observed_versions = None
    nlines = 0
    for name, methods in ROSTER.items():
        clusters = []
        dims = set()
        timings = []
        for seed in plan[name]:
            triple = []
            scores = []
            for case in SCENARIOS:
                data = fetch(name, seed, case)
                r, m = recall(name, seed, case, lock, *data, resolve=resolve)
                if observed_versions is None:
                    observed_versions = m["versions"]
                require(observed_versions == m["versions"], "Mixed software versions")
                timings.append(m["timing"])
                dims.add((r["unit"], r["n"]))
                triple.append(r)
                current = {p: r["methods"][p]["score"] for p in methods}
                scores.append(current)
                for key, value in current.items():
                    role = key if key in ("candidate", "reference") else "alternative"
                    writer.writerow((name, seed, case, key, role, value, 0, m["sha256"]))
                    nlines += 1
            paired_inputs(name, triple)
            clusters.append(scores)
        require(len(dims) == 1, "Mixed units")
        unit, n = dims.pop()
        totals = {k: math.fsum(t[k] for t in timings) for k in ("solve_s", "audit_s")}
        totals["peak_mib"] = max(t["peak_mib"] for t in timings)
        studies[name] = dict(**analyze(name, clusters), timing=totals, unit=unit, n=n)
        print(f"{name} verified {len(timings)}", flush=True)
    adjusted = holm({k: v["primary"]["p_two_sided"] for k, v in studies.items()})
    for key, p in adjusted.items():
        studies[key]["holm_p"] = p
    table = output.getvalue().encode()
    return table, dict(
        studies=studies,
        versions=observed_versions,
        rows=nlines,
        code_hash=lock,
        observations_sha256=digest(table),
        disclaimer=DISCLAIMER,
    )


FILES = ("record.json.gz", "manifest.json")


def publish(source, plan_path, target, archive, frozen):
    require(frozen == identity(), "Policy change detected")
    raw = plan_path.read_bytes().replace(b"\r\n", b"\n")
    plan = load_seeds(raw)
    indexed = {}
    require(not archive.exists() and not target.exists(), "Use new paths")
    for name, seeds in plan.items():
        progress = read(source / name / "progress.json")
        spec = read(source / name / "spec.json")
        require(
            spec["study"] == name
            and spec["versions"] == versions()
            and spec["disclaimer"] == DISCLAIMER
            and spec["code_hash"] == frozen["code_hash"]
            and spec["seeds"] == seeds,
            "Incorrect source",
        )
        require(
            progress["state"] == "VERIFIED" and progress["checked"] == progress["total"] == 300,
            "Incomplete run",
        )
        expected = read(source / name / "index.json")
        require(type(expected) is list and len(expected) == 300, "Incorrect index size")
        for key, m in zip(((name, s, c) for s in seeds for c in SCENARIOS), expected, strict=True):
            indexed[key] = canonical(m) + b"\n"
    archive.parent.mkdir(parents=True, exist_ok=True)
    temporary = archive.with_suffix(".partial")
    with ZipFile(temporary, "x", compression=ZIP_STORED) as z:

        def collect(n, s, c):
            path = source / n / "records" / str(s) / c
            pair = [(path / f).read_bytes() for f in FILES]
            require(pair[1] == indexed[n, s, c], "Manifest differs from completion index")
            for f, b in zip(FILES, pair, strict=True):
                archive_entry(z, f"{n}/{s}/{c}/{f}", b)
            return pair

        table, report = render(plan, frozen["code_hash"], collect, resolve=True)
    require(frozen == identity(), "Policy changed during re-solve")
    report["archive_sha256"] = digest(temporary.read_bytes())
    require(report["versions"] == versions(), "Archive differs from solve environment")
    from quality.adaptive.verify import verify_bytes

    verify_bytes(table, canonical(report))
    target.mkdir(parents=True, exist_ok=False)
    atomic(target / "pilot-plan.json", raw)
    atomic(target / "observations.csv", table)
    put(target / "summary.json", report)
    temporary.rename(archive)


def verify(folder, archive, resolve=False):
    from quality.adaptive.verify import verify_bytes

    require(not resolve or archive is not None, "Attach the decision archive to re-solve")
    plan = load_seeds(folder / "pilot-plan.json")
    frozen = read(LOCK)
    raw_report = (folder / "summary.json").read_bytes()
    published = json.loads(raw_report)
    for study in published["studies"].values():
        require(
            type(study["n"]) is int
            and study["n"] > 0
            and type(study["unit"]) is str
            and study["unit"].strip()
            and set(study["timing"]) == {"peak_mib", "solve_s", "audit_s"}
            and all(
                type(v) in (int, float) and math.isfinite(v) and v >= 0
                for v in study["timing"].values()
            ),
            "Invalid study descriptor",
        )
    require(
        type(published.get("rows")) is int
        and published["rows"] == 8700
        and HEX.fullmatch(published.get("archive_sha256", ""))
        and HEX.fullmatch(published.get("observations_sha256", ""))
        and set(published.get("versions", {})) == set(versions())
        and all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v) for v in published["versions"].values()),
        "Incomplete metadata",
    )
    require(
        frozen == identity() and published["code_hash"] == frozen["code_hash"],
        "Frozen source mismatch",
    )
    stored = (folder / "observations.csv").read_bytes().replace(b"\r\n", b"\n")
    rows = csv.DictReader(io.StringIO(stored.decode()))
    keys = [(r["study"], int(r["seed"]), r["scenario"], r["method"]) for r in rows]
    require(
        keys
        == [(n, s, c, m) for n in ROSTER for s in plan[n] for c in SCENARIOS for m in ROSTER[n]],
        "Seed or method mismatch",
    )
    result = verify_bytes(stored, raw_report)
    if archive:
        require(digest(archive.read_bytes()) == published["archive_sha256"], "Wrong artifact")
        with ZipFile(archive) as z:
            require(
                len(z.namelist()) == len(set(z.namelist())) == 3000, "Unexpected archive contents"
            )

            def fetch(n, s, c):
                return [take(z, f"{n}/{s}/{c}/{f}", 8 * 1024**2) for f in FILES]

            table, doc = render(plan, frozen["code_hash"], fetch, resolve=resolve)
            doc["archive_sha256"] = published["archive_sha256"]
            require(
                table == stored and close(doc, published), "Published results differ from archive"
            )
    require(frozen == identity(), "Source changed during verification")
    print(
        result["rows"], "observations checked.", "Archive checked." if archive else "Tables only."
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("freeze")
    run = sub.add_parser("run")
    run.add_argument("name", choices=ROSTER)
    run.add_argument("--seed", type=int, required=True)
    run.add_argument("--scenario", choices=SCENARIOS, required=True)
    run.add_argument("--out", type=Path, required=True)
    b = sub.add_parser("confirm")
    b.add_argument("name", choices=[*ROSTER, "all"])
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--plan", type=Path, default=PUBLIC / "pilot-plan.json")
    pub = sub.add_parser("publish")
    pub.add_argument("--source", type=Path, required=True)
    pub.add_argument("--plan", type=Path, required=True)
    pub.add_argument("--out", type=Path, default=PUBLIC)
    pub.add_argument("--archive", type=Path, required=True)
    v = sub.add_parser("verify")
    v.add_argument("--folder", type=Path, default=PUBLIC)
    v.add_argument("--archive", type=Path)
    v.add_argument("--resolve", action="store_true")
    args = p.parse_args()
    print(DISCLAIMER, flush=True)
    if args.cmd == "run":
        require(not args.out.exists(), "Choose an unused folder")
        args.out.mkdir(parents=True, exist_ok=False)
        record, m, _ = step(args.out, args.name, args.seed, args.scenario, identity()["code_hash"])
        print({k: r["score"] for k, r in record["methods"].items()})
        print(record["unit"], m["sha256"], args.out)
    elif args.cmd == "freeze":
        require(not LOCK.exists(), "Lock already exists")
        put(LOCK, identity())
    elif args.cmd == "verify":
        verify(args.folder, args.archive, args.resolve)
    elif args.cmd == "publish":
        publish(args.source, args.plan, args.out, args.archive, read(LOCK))
    else:
        frozen = read(LOCK)
        require(frozen == identity(), "Lock mismatch")
        plan = load_seeds(args.plan)
        for name in ROSTER if args.name == "all" else [args.name]:
            batch(args.out, name, plan[name], frozen)


if __name__ == "__main__":
    main()
