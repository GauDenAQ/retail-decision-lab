"""Checks against out-of-band pins. No ZIP extraction or archive-selected file path."""
import json
import re
import struct
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import threadpoolctl

from . import N, NOTICE, TERMS, digest, encode, identical, require
from .replay import replay

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "p07-appointments/2"
TIMES = ("prepare_ns", "solve_ns", "choose_ns", "rebuild_ns", "score_ns", "audit_ns",
         "plan_cpu_ns", "grade_cpu_ns", "plan_peak_bytes", "grade_peak_bytes")
LIMITS = {"plan.json": 65536, "manifest.json": 512 * 1024,
          "summary.json": 1024 * 1024, "observations.csv": 4 * 1024 * 1024}


def sha(raw):
    return sha256(raw).hexdigest()


def sources():
    # The member names in the ZIP never determine which files can be read locally.
    fixed = """
        lab.py requirements.lock src/retail_lab/__init__.py src/retail_lab/world.py
        projects/P07/__init__.py projects/P07/model.py quality/__init__.py
        quality/shift_review/__init__.py quality/shift_review/ledger.py
        quality/appointment_cost/__init__.py quality/appointment_cost/choice.py
        quality/appointment_cost/PROTOCOL.md research/shift_assignment/PROTOCOL.md
        research/shift_assignment/CONTRACT.md research/appointment_trial/PROTOCOL.md
        research/appointment_trial/README.md research/appointment_trial/diagnostic.json
    """.split()
    names = {ROOT / name for name in fixed}
    for base in ("research", "projects"):
        path = ROOT / base / "__init__.py"
        if path.is_file():
            names.add(path)
    for package in ("shift_assignment", "appointment_trial"):
        names.update((ROOT / "research" / package).glob("*.py"))
    result = {}
    for path in sorted(names):
        require(path.resolve().is_relative_to(ROOT), "source outside project")
        result[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes().replace(b"\r\n", b"\n"))
    return result


def environment(env):
    fields = {"python", "system", "versions", "pools", "solver_threads"}
    require(type(env) is dict and set(env) == fields, "environment fields")
    require(type(env["python"]) is str and re.fullmatch(r"3\.\d+\.\d+", env["python"])
            and env["system"] in ("Linux", "Windows", "Darwin"), "environment")
    lock = dict(x.split("==") for x in (ROOT / "requirements.lock").read_text().splitlines()
                if "==" in x)
    expected = {k: lock[k] for k in ("numpy", "scipy", "psutil", "threadpoolctl")}
    identical(env["versions"], expected, "locked libraries")
    identical(env["solver_threads"], 1, "solver threads")
    pools = env["pools"]
    require(type(pools) is list and pools and pools == sorted(pools), "thread pools")
    for pair in pools:
        require(type(pair) is list and len(pair) == 2 and type(pair[0]) is str and pair[0],
                "thread pool")
        identical(pair[1], 1, "numerical threads")


def parse_plan(raw, h):
    require(sha(raw) == h and len(raw) <= LIMITS["plan.json"], "plan pin H")
    seeds = json.loads(raw.decode("utf-8-sig"))
    require(type(seeds) is list and len(seeds) == N and
            all(type(s) is int and 1_000_000 <= s < 2**31 for s in seeds)
            and len(set(seeds)) == N, "plan size, range or uniqueness")
    return seeds


def canonical(raw, where):
    value = json.loads(raw.decode("utf-8"))
    require(type(value) is dict and encode(value) + b"\n" == raw, where + " canonical JSON")
    return value


def record_name(i):
    return f"records/{i:04d}.json"


def directory(book):
    names = ["plan.json", *(record_name(i) for i in range(N)),
             "observations.csv", "summary.json", "manifest.json"]
    require(book.namelist() == names, "archive members or order")
    for info in book.infolist():
        bound = LIMITS.get(info.filename, 1 << 20)
        require(info.filename == info.orig_filename and 0 < info.file_size <= bound
                and info.compress_type == ZIP_DEFLATED and not info.flag_bits
                and info.external_attr == 0o100644 << 16,
                "archive member type or size")
    return set(names)


def commit(w, i, seed):
    fields = {"index", "record", "choices", "visible_sha256", "commitment", "timing", "notice", "solver"}
    require(set(w) == fields and w["notice"] == NOTICE, "record wrapper")
    r = w["record"]
    identical([w["index"], r["seed"]], [i, seed], "plan order")
    timing = w["timing"]
    require(type(timing) is dict and set(timing) == set(TIMES) and
            all(type(v) is int and (1 if k.endswith("_bytes") else 0) <= v < 2**63
                for k, v in timing.items()), "timing")
    routes = {k: v["routes"] for k, v in r["decisions"].items()}
    visible = digest(dict(problem=r["problem"], routes=routes))
    require(visible == w["visible_sha256"] and digest(r["problem"]) == r["input_hash"],
            "visible information")
    frozen = {k: r[k] for k in ("seed", "input_hash", "decisions", "proof", "diagnostics")}
    frozen.update(index=i, visible_sha256=visible, choices=w["choices"], solver=w["solver"])
    key = digest(frozen)
    require(w["commitment"] == key, "commitment")
    return key


def read_member(book, path):
    # Avoid an unlimited inflate even if an invalid ZIP understates a member size.
    info = book.getinfo(path)
    with book.open(info) as stream:
        data = stream.read(info.file_size + 1)
    require(len(data) == info.file_size, "size " + path)
    return data


def member(book, names, path):
    data = read_member(book, path)
    require(sha(data) == names[path], "member hash " + path)
    return data


def inspect(book, h, c, seal, registry):
    names = directory(book)
    manifest = canonical(read_member(book, "manifest.json"), "manifest")
    header = dict(schema=SCHEMA, count=N, notice=NOTICE, plan_sha256=h, code_sha256=c, seal=seal)
    require(set(manifest) == set(header) | {"files", "sources", "environment"}, "manifest keys")
    identical({k: manifest[k] for k in header}, header, "manifest metadata")
    environment(manifest["environment"])
    identical(manifest["sources"], registry, "local sources")
    hashes = manifest["files"]
    require(type(hashes) is dict and set(hashes) == names - {"manifest.json"}, "member list")
    seeds = parse_plan(member(book, hashes, "plan.json"), h)

    # A first pass checks all commitments before reconstructing any hidden outcome.
    commitments = []
    for i, seed in enumerate(seeds):
        name = record_name(i)
        w = canonical(member(book, hashes, name), name)
        commitments.append(commit(w, i, seed))
    require(digest(dict(code_sha256=c, plan_sha256=h, commitments=commitments)) == seal,
            "decision seal B")
    summary = canonical(member(book, hashes, "summary.json"), "summary")
    csv_bytes = member(book, hashes, "observations.csv")
    require(set(summary) == set(header) | {"primary", "policies", "resources"}, "summary keys")
    identical({k: summary[k] for k in header}, header, "summary metadata")

    rows, picks, times, limits = [], [], [], []
    node_cutoffs = []
    for i, seed in enumerate(seeds):
        # The digest is checked again on this pass. Do not retain all records in RAM.
        name = record_name(i)
        w = json.loads(member(book, hashes, name))
        try:
            rows.extend(replay(w["record"], seed, i, w["choices"], w["solver"]))
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
            raise ValueError(f"{name} · {exc}") from exc
        for zone in w["solver"]["regions"]:
            if zone["status"] == 4:
                x = zone["x"]
                node_cutoffs.append(dict(index=i, region=zone["region"], nodes=zone["nodes"],
                                         columns=len(x), chosen=len(zone["chosen"]),
                                         source=zone["source"],
                                         max_error=max(abs(v - round(v)) for v in x)))
        picks.append(w["choices"])
        times.append(w["timing"])
        log = w["record"]["diagnostics"]
        limits.append((log["p07"] == "TIME_LIMIT_FEASIBLE",
                       log["nominal"]["lp"] == "limit", log["nominal"]["mip"] == "limit"))
    require(len(rows) == N * len(TERMS), "incomplete pairs")
    from .summary import reconcile
    report = reconcile(rows, picks, times, limits, csv_bytes, summary)
    report["audited"].update(regions=4*N, status4_regions=len(node_cutoffs))
    return dict(**header, verified=True, status4=node_cutoffs, **report)


def preflight(stream):
    # This producer emits one disk, no ZIP64, no comments. Bound the central directory
    # before ZipFile creates one Python object per member.
    size = stream.seek(0, 2)
    require(22 <= size < 90_000_000, "ZIP size")
    stream.seek(-22, 2)
    tag, disk, cd_disk, first, count, length, start, comment = struct.unpack(
        "<4s4H2IH", stream.read(22))
    require(tag == b"PK\x05\x06" and disk == cd_disk == comment == 0
            and first == count == N + 4 and 0 < length < 256 * 1024
            and start + length + 22 == size, "ZIP directory")
    stream.seek(0)


def review(path, h, c, seal):
    require(all(type(x) is str and re.fullmatch(r"[a-f0-9]{64}", x) for x in (h, c, seal)),
            "H, C and B require 64 lowercase hex characters each")
    registry = sources()
    require(digest(registry) == c, "source pin C")
    require(path.is_file(), "trial ZIP path")
    with threadpoolctl.threadpool_limits(limits=1):
        require(all(pool["num_threads"] == 1 for pool in threadpoolctl.threadpool_info()),
                "review thread count")
        with path.open("rb") as stream:
            preflight(stream)
            with ZipFile(stream) as book:
                result = inspect(book, h, c, seal, registry)
    require(registry == sources(), "sources changed during review")
    return result
