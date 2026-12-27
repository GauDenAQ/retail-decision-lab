"""Read the pinned 100-pair evidence ZIP in memory. Never extract or execute a member."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import math
from pathlib import Path
from stat import S_ISREG
from zipfile import ZipFile, ZIP_DEFLATED

from .checks import (
    CORE, NOTICE, SCORES, command, engine, fields, make_world, match, models, number, parse, read, require,
)
import orjson
from tools.reconcile import assignments, contacts, deposits

ARCHIVE = {
    "name": "portfolio-100.zip",
    "bytes": 72230936,
    "sha256": "54aa119dfcf9afbc87f5fcee0b666d1553720a3c06de2c1ed200b3eecf8daf6c",
    "members": 1151,
    "unpacked_bytes": 224691381,
}
SCALAR = {"P01": contacts, "P03": deposits, "P07": assignments}
FIXED = (
    "input.json", "config.json", "command.log", "run_manifest.json", "integrity.sha256",
    "test_report.json", "validator.json", "metrics.json",
)


def digest(raw):
    return sha256(raw).hexdigest()


def inventory(archive, projects):
    wanted = set()
    for p in projects:
        base = f"runs/{p['run']}/"
        wanted.add(base + "series.json")
        for r in p["runs"]:
            path = f"{base}{r['seed']}/{p['project']}/"
            wanted.update(path + name for name in FIXED)
            wanted.update(f"{path}{name}.json" for name in r["decision_hashes"])
    items = archive.infolist()
    require(len(items) == len(wanted) == ARCHIVE["members"] and
            {i.filename for i in items} == wanted and not archive.comment, "ZIP.inventory")
    require(sum(i.file_size for i in items) == ARCHIVE["unpacked_bytes"], "ZIP.bytes")
    for i in items:
        require(0 < i.file_size <= 16 * 2**20 and i.compress_type == ZIP_DEFLATED
                and S_ISREG(i.external_attr >> 16) and not (i.flag_bits & 1), "ZIP.entry")


def frozen_series(group):
    if group["project"] >= "P13":
        return group
    # In the first 12 projects the release tool joined in two extra fields per observation.
    return {**{k: v for k, v in group.items() if k != "evidence"},
            "runs": [{k: v for k, v in r.items() if k not in {"details", "decision_hashes"}}
                     for r in group["runs"]]}


def check_pair(archive, p, r, original, scalar, regenerate):
    pid, seed = p["project"], r["seed"]
    prefix = f"runs/{p['run']}/{seed}/{pid}/"
    argv = command(pid, seed)

    def raw(filename, expected=None):
        b = archive.read(prefix + filename)
        if expected is not None:
            require(digest(b) == expected, prefix + filename)
        return b

    header = raw("run_manifest.json")
    log = raw("command.log")
    require(log.replace(b"\r\n", b"\n").decode() == " ".join(argv) + "\nexit=0", prefix)
    require(raw("integrity.sha256").decode() == digest(header + b"\n" + log), prefix)
    meta = parse(header)
    fields(meta, prefix, command=argv, project=pid, seed=seed, mode="holdout", profile="standard",
           state="VERIFIED", exit_code=0, run_id=str(seed), code_hash=p["version"], n=p["n"],
           wall_s=r["wall_s"], disclaimer=NOTICE, as_of=engine.AS_OF.isoformat(),
           decisions=r["decision_hashes"], data_hash=r["input_hash"])
    model, validator = models(pid)
    cfg = parse(raw("config.json", meta["config_hash"]))
    match(cfg, parse(engine.dump(engine.config(model, "standard"))), prefix + "config")
    checks = parse(raw("validator.json", meta["validator_hash"]))
    report = parse(raw("test_report.json", meta["test_report_hash"]))
    fields(report, prefix, passed=True)
    metrics = parse(raw("metrics.json", meta["metrics_hash"]))
    cards = metrics["methods"]
    fields(metrics, prefix, disclaimer=NOTICE, project=pid, title=p["title"], unit=p["unit"],
           kpi=p["kpi"], delta=r["delta_baseline"], violations=0)
    if pid < "P13":
        fields(meta, prefix, methods=list(cards), timing_s=original["timing"])
        match(meta["resources"]["process_peak_MiB"], original["peak_MiB"], prefix)
        match(cards, original["details"], prefix)
        b = r["scores"]["baseline"]
        fields(metrics, prefix, delta_pct=100 * r["delta_baseline"] / b if b > 0 else None)
    else:
        match({**metrics, "meta": meta}, original, prefix)
    match(checks, {"issues": {k: [] for k in cards}, "violations": 0}, prefix)
    data = orjson.loads(raw("input.json", r["input_hash"]))
    world, hidden = make_world(p["n"], seed)
    if regenerate:
        fresh = model.generate(world, cfg)
        require(digest(engine.dump(fresh)) == r["input_hash"], prefix + "regenerated")
        del fresh
    del world

    differences = []
    for method, expected in r["decision_hashes"].items():
        name = prefix + method + ".json"
        decision = orjson.loads(raw(method + ".json", expected))
        require(validator.check(data, decision, cfg) == [], name)
        card = cards[method]
        for field in ("status", "objective", "gap", "bound"):
            match(card[field], decision.get(field), name + "." + field)
        measured = model.evaluate(data, decision, deepcopy(hidden), cfg)
        current = orjson.loads(engine.dump(measured))
        saved = {k: v for k, v in card.items() if k not in {"status", "objective", "gap", "bound", "runtime_s"}}
        match(current, saved, name)
        differences.append(abs(number(current["kpi"], name) - r["scores"][method]))
        if pid in SCALAR:
            record = scalar.pop((pid, seed, method))
            values = list(SCALAR[pid](data, decision["rows"], hidden))
            fields(record, name, decisions=len(decision["rows"]), terms=len(values),
                   recomputed=math.fsum(values))
    return differences


def verify(path: Path, index, regenerate=False):
    # Read the same bounded bytes once for both the digest and the ZIP parser.
    require(path.is_file() and path.stat().st_size == ARCHIVE["bytes"], "ZIP.size")
    with path.open("rb") as f:
        payload = f.read(ARCHIVE["bytes"] + 1)
    require(len(payload) == ARCHIVE["bytes"] and digest(payload) == ARCHIVE["sha256"], "ZIP.sha256")
    groups = read(CORE)["projects"]
    scalar = {(r["project"], r["seed"], r["policy"]): r for r in read(SCORES)["checks"]}
    errors = []
    with ZipFile(BytesIO(payload)) as archive:
        inventory(archive, index["projects"])
        for p in index["projects"]:
            pid = p["project"]
            base = f"runs/{p['run']}/"
            group = groups[pid] if pid < "P13" else read(p["evidence"])
            match(parse(archive.read(base + "series.json")), frozen_series(group), base)
            for row, original in zip(p["runs"], group["runs"], strict=True):
                errors.extend(check_pair(archive, p, row, original, scalar, regenerate))
    require(not scalar and len(errors) == index["summary"]["decisions"], "ZIP.scores")
    return dict(members=ARCHIVE["members"], pairs=index["summary"]["pairs"],
                decisions=len(errors), max_abs_kpi_error=max(errors),
                regenerated_inputs=index["summary"]["pairs"] if regenerate else 0,
                scalar_checks=index["summary"]["scalar_checks"])
