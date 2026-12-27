"""Read only the declared worktree sources and public files. Never import the study."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "research/uplift"
HERE = Path(__file__).resolve().parent
LOCK = "d608beab19b83e08b88e69623ea0195319b732d078a969bc9e340d411e7f3eb2"
PLAN = "772a099fe3dcf7ea5b550488a7dc7a293d34aeaeb132af2b3668cd0d9b6bcbb2"
SOURCE = "c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "nghìn đồng/90 ngày"
METHODS = ("none", "risk", "ratio", "T", "R")
REGIMES = ("future", "shock", "null")
GRID = {"T": (2, 8, 32), "R": (8, 32, 128)}


def need(valid, msg):
    if not valid:
        raise ValueError(msg)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha(canonical(obj))


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "Duplicate JSON key")
        return result
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    canonical(result)
    return result


def same(known, supplied, label="record", atol=1e-7):
    """Exact types for counters and strings. Float tolerance for independent reductions."""
    if isinstance(known, dict):
        need(isinstance(supplied, dict) and known.keys() == supplied.keys(), f"{label} fields")
        for k, v in known.items():
            same(v, supplied[k], f"{label}.{k}", atol)
    elif isinstance(known, (list, tuple)):
        need(isinstance(supplied, list) and len(known) == len(supplied), f"{label} length")
        for i, v in enumerate(known):
            same(v, supplied[i], f"{label}[{i}]", atol)
    elif isinstance(known, float):
        need(type(supplied) is float and math.isfinite(supplied)
             and math.isclose(known, supplied, rel_tol=1e-11, abs_tol=atol),
             f"{label} expected {known}, found {supplied}")
    else:
        need(type(known) is type(supplied) and known == supplied, f"{label} mismatch")


def lock_and_plan():
    frozen = lf(DIR / "FREEZE.json")
    need(sha(frozen) == LOCK, "Wrong freeze")
    spec = decode(frozen)
    need(spec["notice"] == NOTICE and spec["n"] == 100, "Scope changed")
    paths = spec["source_sha256_lf"]
    need(digest(paths) == SOURCE and len(paths) == 25, "Unexpected source list")
    for name, h in paths.items():
        need(sha(lf(ROOT / name)) == h, f"Modified source {name}")
    need(set(DIR.glob("*.py")) == {ROOT / p for p in paths if p.startswith("research/")
                                    and p.endswith(".py")}, "Added study code")
    for ext, h in spec["development_sha256_lf"].items():
        need(sha(lf(DIR / ("development" + ext))) == h, "Changed development evidence")
    raw = (DIR / "confirmation_seeds.json").read_bytes()
    need(sha(raw) == PLAN == spec["plan_sha256"], "Changed plan bytes")
    seeds = decode(raw)
    need(type(seeds) is list and len(seeds) == len(set(seeds)) == 100
         and all(type(s) is int and 0 < s < 2**32 for s in seeds), "Cohort")
    need(not set(seeds).intersection(spec["development_seeds"]), "Mixed cohorts")
    return seeds


def table(rows, raw):
    fields = ("seed", "environment", "method", "frozen_sha256", "budget_k", "log_fee_k",
              "truth_bound_k")
    sample = rows[0]["environments"]["future"]["methods"]["T"]
    cols = fields + tuple(sorted(set(sample) - {"strata"})) + ("notice",)
    reader = csv.reader(io.StringIO(raw.decode("utf8")), strict=True)
    need(next(reader, None) == list(cols), "Header")
    for record in rows:
        for scene in REGIMES:
            e = record["environments"][scene]
            for m in METHODS:
                entry = [record["seed"], scene, m, record["frozen_sha256"],
                         record["inputs"]["budget_k"], e["log"]["fee_k"], e["truth_bound_k"]]
                entry.extend(e["methods"][m][k] for k in cols[len(fields):-1])
                entry.append(NOTICE)
                need(next(reader, None) == ["" if v is None else str(v) for v in entry],
                     f"Mismatch at {record['seed']}/{scene}/{m}")
    need(next(reader, None) is None, "Extra rows")


def validate_record(record, seed):
    cols = ("inputs", "fit", "actions", "opt_vnd", "forecasts_sha256")
    expected = set(cols) | {"frozen_sha256", "seed", "unit", "notice", "environments"}
    need(set(record) == expected and record["seed"] == seed and type(record["seed"]) is int,
         "Record order or fields")
    need(record["unit"] == UNIT and record["notice"] == NOTICE, "Unit or disclaimer")
    need(digest({k: record[k] for k in cols}) == record["frozen_sha256"], "Edited policy")
    need(set(record["environments"]) == set(REGIMES), "Missing regime")


def read():
    seeds = lock_and_plan()
    data = {ext: lf(DIR / ("confirmation" + ext)) for ext in (".jsonl", ".csv", ".json")}
    hashes = {ext: sha(raw) for ext, raw in data.items()}
    summary = decode(data[".json"])
    same({k: hashes[k] for k in (".csv", ".jsonl")}, summary["outputs"], "File digests")
    need(summary["phase"] == "confirmation" and summary["source_sha256"] == SOURCE
         and summary["plan_sha256"] == PLAN and summary["n"] == 100, "Study identity")
    rows = [decode(line) for line in data[".jsonl"].splitlines()]
    need(len(rows) == 100, "Record count")
    for record, seed in zip(rows, seeds):
        validate_record(record, seed)
    table(rows, data[".csv"])
    return rows, summary, hashes

