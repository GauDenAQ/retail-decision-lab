"""File-backed evaluations with content checks, independent validation and safe restart."""

from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
import gzip
import json
import math
import os
from pathlib import Path
import platform
import time
import uuid

from retail_lab import DISCLAIMER
from retail_lab.engine import resources, new_run
from .registry import STUDIES, SCENARIOS, PRIMARY, HEX, canonical, digest, identity, module
from .statistics import summarize, paired


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temp.open("xb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    temp.replace(path)


def put(path, payload):
    atomic(path, canonical(payload) + b"\n")


def read(path):
    return json.loads(Path(path).read_bytes())


@contextmanager
def lease(folder):
    """OS file lock releases on process exit, even on an interrupted run."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".writer.lock").open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise ValueError("A writer is already active for this study") from e
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def key_valid(name, seed, scenario):
    require(name in STUDIES, "Unknown study")
    require(type(seed) is int and 0 <= seed < 2**31, "Invalid seed")
    require(scenario in SCENARIOS, "Invalid scenario")


def validate(name, record, seed, scenario, deep=True):
    key_valid(name, seed, scenario)
    require(
        type(record) is dict
        and record["scenario"] == scenario
        and type(record["seed"]) is int
        and record["seed"] == seed,
        "Run key mismatch",
    )
    require(type(record["n"]) is int and record["n"] > 0, "Invalid n")
    require(HEX.fullmatch(record["input_hash"]), "Missing input hash")
    for k in ("unit", "explanation"):
        require(isinstance(record[k], str) and record[k].strip(), "Empty " + k)
    methods = record["methods"]
    require(
        type(methods) is dict
        and set(PRIMARY) <= set(methods)
        and set(methods) == set(record["decisions"]),
        "Missing method or decisions",
    )
    for k, v in methods.items():
        require(type(v["score"]) in (float, int) and math.isfinite(v["score"]), "Invalid score")
        require(type(v["violations"]) is int and v["violations"] == 0, "Hard constraint violation")
    require(record.get("disclaimer", DISCLAIMER) == DISCLAIMER, "Incorrect disclaimer")
    if deep:
        before = canonical(record)
        errors = module(name).audit(record)
        require(errors == [], f"Audit rejected {name}: {str(errors)[:160]}")
        require(canonical(record) == before, "Audit modified its inputs")
    return True


def perform(name, seed, scenario):
    key_valid(name, seed, scenario)
    t = time.perf_counter()
    cpu = time.process_time()
    api = module(name)
    record = json.loads(canonical(api.run(seed, scenario)))
    computed = time.perf_counter()
    validate(name, record, seed, scenario)
    metrics = dict(
        solve_s=computed - t,
        audit_s=time.perf_counter() - computed,
        cpu_s=time.process_time() - cpu,
        peak_mib=resources()["process_peak_MiB"],
    )
    return record, metrics


def short(record):
    return {
        k: record[k]
        for k in ("unit", "scenario", "seed", "methods", "n", "input_hash", "explanation")
    }


def store_record(folder, study, seed, scenario, code_hash):
    record, timing = perform(study, seed, scenario)
    envelope = dict(study=study, code_hash=code_hash, disclaimer=DISCLAIMER, record=record)
    payload = canonical(envelope)
    checksum = digest(payload)
    compressed = gzip.compress(payload, compresslevel=6, mtime=0)
    atomic(folder / "record.json.gz", compressed)
    meta = dict(
        seed=seed,
        scenario=scenario,
        study=study,
        code_hash=code_hash,
        record_hash=checksum,
        file_hash=digest(compressed),
        timing=timing,
        started_or_verified_utc=now(),
        status="VERIFIED",
        exit_code=0,
        disclaimer=DISCLAIMER,
        command=f"python studio.py run {study} --seed {seed} --scenario {scenario}",
    )
    put(folder / "run_manifest.json", meta)
    return short(record), meta


def unpack(compressed):
    import io

    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as z:
        raw = z.read(8 * 1024 * 1024 + 1)
    require(len(raw) <= 8 * 1024 * 1024, "Record too large")
    return raw, json.loads(raw)


def replay(folder, deep=True, check_version=True):
    folder = Path(folder)
    meta = read(folder / "run_manifest.json")
    name = meta["study"]
    key_valid(name, meta["seed"], meta["scenario"])
    require(
        meta["status"] == "VERIFIED"
        and meta["exit_code"] == 0
        and meta["disclaimer"] == DISCLAIMER,
        "Incomplete verification",
    )
    if check_version:
        require(meta["code_hash"] == identity(name)["code_hash"], "Code version mismatch")
    blob = (folder / "record.json.gz").read_bytes()
    require(digest(blob) == meta["file_hash"], "Stored file checksum mismatch")
    raw, env = unpack(blob)
    require(env["code_hash"] == meta["code_hash"], "Record and manifest version mismatch")
    require(
        digest(raw) == meta["record_hash"]
        and env["study"] == name
        and env["disclaimer"] == DISCLAIMER,
        "Content checksum or protocol mismatch",
    )
    validate(name, env["record"], meta["seed"], meta["scenario"], deep)
    return env["record"], meta


def one(study, seed, scenario):
    key_valid(study, seed, scenario)
    folder = new_run("studio_" + study)
    try:
        record, meta = store_record(folder, study, seed, scenario, identity(study)["code_hash"])
        fresh, _ = replay(folder)
        require(short(fresh) == record, "Round trip changed record")
        return dict(run_id=folder.name, record=record, manifest=meta)
    except Exception as exc:
        put(
            folder / "failure.json",
            dict(
                study=study,
                seed=seed,
                scenario=scenario,
                status="FAILED",
                exit_code=1,
                detail=str(exc)[:300],
            ),
        )
        raise


def batch(study, seeds, root, frozen=None):
    """Store after each case. Reuse a case only after auditing the written record."""
    seeds = list(seeds)
    require(
        2 <= len(seeds) <= 1000 and len(seeds) == len(set(seeds)),
        "Incomplete or repeated seed list",
    )
    for s in seeds:
        key_valid(study, s, "base")
    ident = identity(study)
    if frozen is not None:
        require(frozen == ident, "Inputs differ from frozen sources")
    code_hash = ident["code_hash"]
    folder = Path(root) / study
    with lease(folder):
        spec = dict(
            study=study,
            seeds=seeds,
            scenarios=list(SCENARIOS),
            identity=ident,
            versions=dict(
                python=platform.python_version(), numpy=version("numpy"), scipy=version("scipy")
            ),
            disclaimer=DISCLAIMER,
        )
        if (folder / "spec.json").exists():
            require(
                read(folder / "spec.json") == spec,
                "Resume requires the original seeds, software and policy code",
            )
        else:
            require(not (folder / "records").exists(), "Unidentified run directory")
            put(folder / "spec.json", spec)
        tracker = folder / "progress.json"
        rows = {s: [] for s in SCENARIOS}
        index = []
        reused = 0

        def progress(state, **kwargs):
            put(
                tracker,
                dict(
                    updated=now(),
                    state=state,
                    total=len(seeds) * len(SCENARIOS),
                    checked=len(index),
                    reused=reused,
                    **kwargs,
                ),
            )

        progress("RUNNING")
        try:
            for number, seed in enumerate(seeds, 1):
                for s in SCENARIOS:
                    target = folder / "records" / str(seed) / s
                    if (target / "run_manifest.json").is_file():
                        rec, m = replay(target, check_version=False)
                        require(
                            (m["seed"], m["scenario"], m["study"], m["code_hash"])
                            == (seed, s, study, code_hash),
                            "Record was moved or version changed",
                        )
                        row = short(rec)
                        reused += 1
                    else:
                        row, m = store_record(target, study, seed, s, code_hash)
                    index.append(m)
                    rows[s].append(row)
                    progress("RUNNING")
                if number % 10 == 0:
                    require(ident == identity(study), "Sources changed during evaluation")
                    print(f"{study}: {number}/{len(seeds)} pairs checked", flush=True)
            require(ident == identity(study), "Sources changed during evaluation")
            summary = {s: summarize(r) for s, r in rows.items()}

            def gain(r):
                return r["methods"]["candidate"]["score"] - r["methods"]["reference"]["score"]

            delta = paired(
                gain(b) - gain(a) for a, b in zip(rows["base"], rows["shift"], strict=True)
            )
            put(folder / "index.json", index)
            put(
                folder / "results.json",
                dict(
                    disclaimer=DISCLAIMER,
                    study=study,
                    code_hash=code_hash,
                    rows=rows,
                    summary=summary,
                    shift_effect=delta,
                ),
            )
            progress("VERIFIED")
        except BaseException as exc:
            progress("FAILED", error=type(exc).__name__, detail=str(exc)[:250])
            with (folder / "failures.jsonl").open("ab") as log:
                log.write(canonical(read(tracker)) + b"\n")
            raise
    return folder
