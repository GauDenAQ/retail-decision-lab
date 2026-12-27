"""Publish or replay the synthetic dispatch confirmation. Local files only."""

import argparse
import csv
import io
import json
from math import isclose
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from hashlib import sha256
from .market import SCENARIO
from .statistics import METHODS, observations, summarize
from .trial import (
    HERE,
    DISCLAIMER,
    checked_bytes,
    examine,
    lock,
    normalized,
    plan,
    require,
    write_new,
)

PUBLIC = HERE / "evidence"
MAX_INPUT = 4 * 1024 * 1024
TEXT = {"method", "scenario", "strategy", "reference", "recommendation", "input_hash", "rows_hash"}
FIELDS = [
    "seed",
    "scenario",
    "method",
    "reference",
    "recommendation",
    "score",
    "realized",
    "contacts",
    "gross",
    "spend",
    "reserve",
    "gain",
    "friction",
    "kept",
    "moved",
    "changed",
    "dropped",
    "added",
    "withdrawn",
    "calls",
    "sms",
    "app",
    "minutes",
    "bound",
    "strategy",
    "input_hash",
    "rows_hash",
]


def table(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf8")


def parse(data, seeds):
    records = list(csv.DictReader(io.StringIO(data.decode("utf8"))))
    expected = [(s, n, m) for s in seeds for n in SCENARIO for m in METHODS]
    require(len(records) == len(expected), "Sample size")
    for row, key in zip(records, expected, strict=True):
        require(list(row) == FIELDS and all(row[k] for k in FIELDS), "Table shape")
        for k in row:
            if k not in TEXT:
                row[k] = int(row[k])
        require((row["seed"], row["scenario"], row["method"]) == key, "Study order")
        for k in ("input_hash", "rows_hash"):
            require(
                len(row[k]) == 64 and all(c in "0123456789abcdef" for c in row[k]),
                "Invalid record hash",
            )
    require(table(records) == data, "Table round trip")
    return records


def close(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return set(a) == set(b) and all(close(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, float):
        return isclose(a, b, rel_tol=1e-11, abs_tol=1e-13)
    return a == b


def read_record(raw, seed, identity, resolve):
    require(len(raw) <= MAX_INPUT, "Record too large")
    record = checked_bytes(raw, identity)
    examine(record["data"], seed, "small", SCENARIO, fresh=resolve, cross=True)
    return list(observations(record["data"])), record["seconds"]


def assemble(records, seeds, identity, archive_hash, durations):
    data = table(records)
    parsed = parse(data, seeds)
    return data, dict(
        notice=DISCLAIMER,
        code=identity,
        samples=len(seeds),
        scenarios=len(seeds) * len(SCENARIO),
        rows=len(records),
        table_sha256=sha256(data).hexdigest(),
        archive_sha256=archive_hash,
        measured_seconds=durations,
        statistics=summarize(parsed, seeds),
    )


def export(plan_path, source, folder, archive):
    seeds = plan(plan_path)
    identity = lock()
    require(not folder.exists() and not archive.exists(), "Choose unused targets")
    require(archive.suffix == ".zip", "Require .zip extension")
    records = []
    durations = []
    archive.parent.mkdir(parents=True, exist_ok=True)
    staged = archive.with_suffix(".partial")
    with ZipFile(staged, "x", compression=ZIP_DEFLATED, compresslevel=7) as z:
        for i, seed in enumerate(seeds, 1):
            name = f"{seed}.json"
            raw = (source / name).read_bytes()
            new, seconds = read_record(raw, seed, identity, True)
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, raw, compress_type=ZIP_DEFLATED, compresslevel=7)
            durations.append(seconds)
            records.extend(new)
            print(i, "of", len(seeds), flush=True)
    archive_hash = sha256(staged.read_bytes()).hexdigest()
    data, summary = assemble(records, seeds, identity, archive_hash, durations)
    require(identity == lock(), "Code changed while exporting")
    with ZipFile(staged) as z:
        require(z.testzip() is None, "Archive CRC check failed")
    folder.mkdir(exist_ok=False, parents=True)
    archive.hardlink_to(staged)
    staged.unlink()
    write_new(folder / "summary.json", summary)
    (folder / "observations.csv").write_bytes(data)
    (folder / "seeds.json").write_bytes(normalized(plan_path))
    print("Archive", archive_hash, "Table", summary["table_sha256"])


def verify(folder=PUBLIC, archive=None, resolve=False):
    require(not resolve or archive is not None, "Attach the archive to replay decisions")
    seeds = plan(folder / "seeds.json")
    identity = lock()
    summary = json.loads((folder / "summary.json").read_bytes())
    raw = normalized(folder / "observations.csv")
    records = parse(raw, seeds)
    durations = summary["measured_seconds"]
    require(
        len(durations) == len(seeds)
        and all(type(v) in (int, float) and 0 < v < 86400 for v in durations),
        "Duration",
    )
    packed = summary["archive_sha256"]
    require(len(packed) == 64 and all(c in "0123456789abcdef" for c in packed), "Archive checksum")
    if archive:
        require(archive.stat().st_size <= 100 * 1024 * 1024, "Archive size")
        blob = archive.read_bytes()
        require(sha256(blob).hexdigest() == packed, "Archive fingerprint")
        records = []
        durations = []
        with ZipFile(io.BytesIO(blob)) as z:
            require(z.namelist() == [f"{seed}.json" for seed in seeds], "Archive inventory")
            for i, (seed, entry) in enumerate(zip(seeds, z.infolist(), strict=True), 1):
                require(entry.file_size <= MAX_INPUT, "Unpacked size")
                new, seconds = read_record(z.read(entry), seed, identity, resolve)
                records.extend(new)
                durations.append(seconds)
                if i % 10 == 0:
                    print(i, "of", len(seeds), flush=True)
    expected, doc = assemble(records, seeds, identity, packed, durations)
    require(expected == raw and close(doc, summary), "Published results differ")
    require(lock() == identity, "Source changed")
    print(len(records), "scores checked.", "Archive cross-checked." if archive else "Table only.")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    a = commands.add_parser("export")
    for key in ("plan", "source", "folder", "archive"):
        a.add_argument("--" + key, type=Path, required=True)
    a = commands.add_parser("verify")
    a.add_argument("--folder", type=Path, default=PUBLIC)
    a.add_argument("--archive", type=Path)
    a.add_argument("--resolve", action="store_true")
    args = parser.parse_args()
    print(DISCLAIMER, flush=True)
    if args.command == "export":
        export(args.plan, args.source, args.folder, args.archive)
    else:
        verify(args.folder, args.archive, args.resolve)


if __name__ == "__main__":
    main()
