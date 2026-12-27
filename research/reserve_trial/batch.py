"""One immutable gzip envelope per position. A prefix is never a statistical result."""
import gzip
import sys
import time

import psutil
from threadpoolctl import threadpool_limits

from . import VERSION, NOTICE, SIZE, require
from . import record, seal
from .statistics import outputs, reduce_body


def dry_manifest(count):
    require(type(count) is int and 10 <= count <= 30, "dry count must be 10..30")
    seeds = list(range(4201, 4201+count))
    plan_hash = seal.digest(seal.line(seeds))
    pin = seal.digest(seal.line(seal.lock_record(plan_hash)))
    return seeds, dict(version=VERSION, disclaimer=NOTICE, mode="dry", n=count,
                       plan_sha256=plan_hash, lock_sha256=pin, runtime=seal.runtime())


def trial_manifest(plan, pin):
    require(seal.valid_hash(pin), "an externally retained freeze hash is required")
    locked = seal.verify_freeze(pin)
    seeds = seal.open_plan(plan, locked["plan_sha256"])
    return seeds, dict(version=VERSION, disclaimer=NOTICE, mode="trial", n=SIZE,
                       **locked, runtime=seal.runtime())


def verify_binding(seeds, manifest):
    require(seal.digest(seal.line(seeds)) == manifest["plan_sha256"], "wrong plan")
    if manifest["mode"] == "dry":
        require((seeds, manifest) == dry_manifest(len(seeds)), "dry manifest mismatch")
    else:
        locked = seal.verify_freeze(manifest["lock_sha256"])
        require(manifest == dict(version=VERSION, disclaimer=NOTICE, mode="trial", n=SIZE,
                                 **locked, runtime=seal.runtime()) and len(seeds) == SIZE,
                "trial binding")


def path_for(folder, index):
    return folder / "records" / f"{index:04d}.json.gz"


def checked_file(path, expected, create=False):
    require(not path.is_symlink(), "unexpected link")
    if create and not path.exists():
        seal.publish(path, expected)
    require(path.read_bytes() == expected, "file mismatch " + path.name)


def read_checkpoint(path, seed, index, previous, mode="prefix"):
    require(path.is_file() and not path.is_symlink(), "missing checkpoint")
    with gzip.open(path, "rb") as f:
        raw = f.read(1_000_001)
    require(len(raw) <= 1_000_000, "oversize checkpoint")
    envelope = seal.parse(raw)
    require(type(envelope) is dict and set(envelope) == {"body", "sha256"}
            and envelope["sha256"] == seal.stamp(envelope["body"]), "checkpoint digest")
    body = envelope["body"]
    if mode == "check":
        record.check(body, seed, index, previous)
    elif mode == "replay":
        require(seal.canonical(record.create(seed, index, previous)) == seal.canonical(body),
                "policy replay mismatch")
    else:
        require(mode == "prefix", "invalid verification mode")
        record.structure(body, seed, index, previous)
    return reduce_body(body), envelope["sha256"]


def write_checkpoint(folder, body):
    tag = seal.stamp(body)
    raw = seal.line(dict(body=body, sha256=tag))
    path = path_for(folder, body["index"])
    seal.publish(path, gzip.compress(raw, compresslevel=6, mtime=0))
    row, saved = read_checkpoint(path, body["seed"], body["index"], body["previous"])
    require(tag == saved, "checkpoint readback")
    return row, tag


def is_partial(path):
    return path.name.startswith(".rdl106-") and path.name.endswith(".part") and path.is_file()


def prefix(folder, seeds, manifest, mode):
    require(not (folder/"HALT.json").exists(), "halted panel, manual review required")
    checked_file(folder/"manifest.json", seal.line(manifest))
    folder_records = folder/"records"
    require(folder_records.is_dir() and not folder_records.is_symlink(), "invalid record folder")
    names = sorted(p.name for p in folder_records.iterdir() if not is_partial(p))
    require(len(names) <= len(seeds)
            and names == [path_for(folder, i+1).name for i in range(len(names))], "non-prefix archive")
    if len(names) < len(seeds):
        require(not any((folder/f).exists() for f in ("summary.json", "scores.csv")), "early result")
    rows, tail = [], seal.stamp(manifest)
    for i in range(len(names)):
        row, tail = read_checkpoint(path_for(folder, i+1), seeds[i], i+1, tail, mode)
        rows.append(row)
    return rows, tail


def finish(folder, manifest, rows, tail, create):
    report, csv = outputs(rows, manifest, tail)
    checked_file(folder/"scores.csv", csv, create)
    checked_file(folder/"summary.json", seal.line(report), create)
    return seal.digest(seal.line(report))


def inspect(folder, seeds, manifest, replay=False, expected_tail=None):
    with threadpool_limits(limits=1):
        verify_binding(seeds, manifest)
        rows, tail = prefix(folder, seeds, manifest, "replay" if replay else "check")
        require(len(rows) == len(seeds), "panel incomplete")
        require(expected_tail is None or tail == expected_tail, "external tail mismatch")
        verify_binding(seeds, manifest)
        return dict(mode=manifest["mode"], n=len(rows), tail_sha256=tail,
                    summary_sha256=finish(folder, manifest, rows, tail, False), replay=replay)


def checkpoint_resources(folder, count):
    size = sum(path_for(folder, j).stat().st_size for j in range(1, count+1))
    mem = psutil.Process().memory_info()
    peak = getattr(mem, "peak_wset", None)
    if peak is None:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    return dict(records_bytes=size, process_peak_bytes=int(peak), current_rss_bytes=mem.rss)


def run(folder, seeds, manifest, batch, expected_tail=None):
    require(type(batch) is int and 1 <= batch <= SIZE, "invalid batch")
    verify_binding(seeds, manifest)
    require(not folder.is_symlink(), "invalid panel path")
    start, cpu = time.perf_counter(), time.process_time()
    folder.mkdir(exist_ok=True, parents=True)
    if not (folder/"manifest.json").exists():
        require(not any(p.name != ".lease" and not is_partial(p) for p in folder.iterdir()),
                "folder not empty")
    with seal.lease(folder), threadpool_limits(limits=1):
        header = folder/"manifest.json"
        if not header.exists():
            require(not any(p.name != ".lease" and not is_partial(p) for p in folder.iterdir()),
                    "folder not empty")
        checked_file(header, seal.line(manifest), True)
        records = folder/"records"
        records.mkdir(exist_ok=True)
        rows, tail = prefix(folder, seeds, manifest, "prefix")
        require(expected_tail is None or tail == expected_tail, "external tail mismatch")
        before = len(rows)
        elapsed = []
        try:
            for j in range(before, min(len(seeds), before+batch)):
                tick = time.perf_counter()
                body = record.create(seeds[j], j+1, tail)
                verify_binding(seeds, manifest)
                row, tail = write_checkpoint(folder, body)
                rows.append(row)
                elapsed.append(time.perf_counter()-tick)
            verify_binding(seeds, manifest)
            complete = len(rows) == len(seeds)
            result = dict(mode=manifest["mode"], before=before, committed=len(rows),
                          complete=complete, tail_sha256=tail)
            if complete:
                result["summary_sha256"] = finish(folder, manifest, rows, tail, True)
        except Exception as exc:
            halt = dict(disclaimer=NOTICE, committed=len(rows), tail_sha256=tail,
                        error=type(exc).__name__, version=VERSION)
            seal.publish(folder/"HALT.json", seal.line(halt))
            raise
    result.update(checkpoint_resources(folder, len(rows)))
    result.update(wall_s=time.perf_counter()-start, cpu_s=time.process_time()-cpu, seed_times_s=elapsed)
    return result
