"""Content checks for the original locked cohort. Never imports a solver."""

from contextlib import contextmanager
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_STORED

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PLAN_ID = "60894db97b22a923e66f3b77a5d16826fe4d0e2e1864ce263c9b6085e4d15274"
CODE_ID = "4d5023b0628946f2170353eb23a22caa855661427cbf5112d1f6bd7479447f98"
NEW_PLAN_ID = "7d93350441cca3e89fa841aa1224681bebfeca24fcae2d0afd2125c348dad3e1"
NEW_CODE_ID = "8ce7b1167f7e05bdaf74ca0bae8ba6386ea157584dbb7c0e80c0125ad4167847"
INITIAL = ROOT / "pilots/round1/pilot-plan.json"
ORIGINAL_GROUPS = ("pricing", "reserves", "shifts", "refill")
CASES = ("base", "shift", "reversal")
COMMON = ("baseline", "candidate", "reference")
METHODS = {
    "pricing": (*COMMON, "guard", "worst"),
    "deposits": (*COMMON, "uniform", "marginal", "balance"),
    "reserves": (*COMMON, "fixed_10", "scenario_v2"),
    "shifts": (*COMMON, "staged", "threshold", "old_candidate", "delayed"),
    "refill": (*COMMON, "naive", "state", "simple"),
}
DIMENSIONS = {
    "pricing": (1000, "nghìn đồng / 12 tháng"),
    "deposits": (8000, "nghìn đồng / toàn kỳ hạn"),
    "reserves": (3000, "nghìn đồng / 12 tháng"),
    "shifts": (750, "hồ sơ đúng hạn tương đương/ngày"),
    "refill": (180, "nghìn đồng / 14 ngày"),
}
FILES = {"record.json.gz": 8 * 1024**2, "manifest.json": 32768}
HEX = re.compile("[a-f0-9]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate key")
        return obj

    return json.loads(raw, object_pairs_hook=unique)


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def load_plan(path):
    raw = lf(path)
    require(
        sha(raw) == PLAN_ID == (ROOT / "pilots/plan.sha256").read_text(encoding="utf8").split()[0],
        "uncommitted cohort",
    )
    return structure(raw)


def structure(raw):
    plan = parse(raw)
    require(set(plan) == set(METHODS), "study roster")
    seeds = set()
    for group in plan.values():
        require(type(group) is list and len(group) == 100, "number of seeds")
        require(all(type(v) is int and 10**7 <= v < 2**31 for v in group), "seed domain")
        seeds.update(group)
    require(len(seeds) == 500, "seed repeats")
    return plan


def replacement(path):
    initial = load_plan(INITIAL)
    raw = lf(path)
    require(
        sha(raw)
        == NEW_PLAN_ID
        == (ROOT / "pilots/plan-2.sha256").read_text(encoding="utf8").split()[0],
        "uncommitted replacement",
    )
    amended = structure(raw)
    for name in ORIGINAL_GROUPS:
        require(initial[name] == amended[name], "changed unaffected cohort")
    prior = {seed for values in initial.values() for seed in values}
    require(prior.isdisjoint(amended["deposits"]), "reused P03 cohort")
    return amended


def sources(revised):
    require(__debug__, "do not use -O, the independent ledgers rely on assertions")
    freeze = parse(lf(ROOT / "pilots/freeze.json"))
    require(
        freeze["code_hash"] == CODE_ID == sha(canonical(freeze["sources"])), "unknown source lock"
    )
    for key, digest in freeze["sources"].items():
        require(sha(lf(ROOT / key)) == digest, f"source drift {key}")
    ids = {name: CODE_ID for name in ORIGINAL_GROUPS}
    if revised:
        item = parse(lf(ROOT / "pilots/revision.json"))
        asserted = item.pop("code_hash")
        require(
            item["previous"] == CODE_ID and sha(canonical(item)) == asserted == NEW_CODE_ID,
            "unknown revision",
        )
        expected = {
            "workbench/revision.py",
            "pilots/round1/pilot-plan.json",
            "pilots/round1/README.md",
            "pilots/plan-2.sha256",
            "repair/__init__.py",
            "repair/deposits/__init__.py",
            "repair/deposits/api.py",
            "repair/deposits/solver.py",
        }
        require(set(item["sources"]) == expected, "revision roster")
        for key, digest in item["sources"].items():
            require(sha(lf(ROOT / key)) == digest, f"revision drift {key}")
        ids["deposits"] = asserted
    extra = [
        "pilots/round1/invalid.json",
        "quality/menu/oracle.py",
        "quality/funding/deposits.py",
        "quality/funding/reserves.py",
        "quality/field/review.py",
    ]
    files = [ROOT / k for k in extra] + [
        q for q in Path(__file__).parent.glob("*.py") if not q.name.startswith("test")
    ]
    return ids, {p.relative_to(ROOT).as_posix(): sha(lf(p)) for p in files}


def capsule(name, seed, case, blob, raw, versions, code):
    m = parse(raw)
    require(
        set(m)
        == {
            "code_hash",
            "compressed_sha256",
            "created",
            "disclaimer",
            "scenario",
            "seed",
            "sha256",
            "status",
            "study",
            "timing",
            "versions",
        }
        and raw == canonical(m) + b"\n",
        "manifest",
    )
    require(
        type(m["seed"]) is int and (m["study"], m["seed"], m["scenario"]) == (name, seed, case),
        "moved record",
    )
    require(
        m["code_hash"] == code and m["disclaimer"] == NOTICE and m["status"] == "VERIFIED",
        "manifest version",
    )
    require(
        m["versions"] == versions
        and set(versions) == {"python", "numpy", "scipy"}
        and all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", s) for s in versions.values()),
        "software drift",
    )
    stamp = datetime.fromisoformat(m["created"])
    require(stamp.tzinfo == timezone.utc and stamp.isoformat() == m["created"], "timestamp")
    timing = m["timing"]
    require(
        set(timing) == {"solve_s", "audit_s", "peak_mib"}
        and all(type(x) in (float, int) and math.isfinite(x) and x >= 0 for x in timing.values()),
        "bad timing",
    )
    require(
        len(blob) <= FILES["record.json.gz"] and sha(blob) == m["compressed_sha256"], "bad gzip"
    )
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as z:
        data = z.read(FILES["record.json.gz"] + 1)
    require(len(data) <= FILES["record.json.gz"] and sha(data) == m["sha256"], "json digest")
    r = parse(data)
    require(
        canonical(r) == data
        and type(r["seed"]) is int
        and r["seed"] == seed
        and r["scenario"] == case,
        "bad decision key/encoding",
    )
    require(type(r["n"]) is int and (r["n"], r["unit"]) == DIMENSIONS[name], "n or unit")
    require(
        HEX.fullmatch(r["input_hash"]) and r.get("disclaimer", NOTICE) == NOTICE, "notice or inputs"
    )
    require(set(r["methods"]) == set(r["decisions"]) == set(METHODS[name]), "method roster")
    for card in r["methods"].values():
        require(type(card["score"]) in (int, float) and math.isfinite(card["score"]), "score")
        require(type(card["violations"]) is int and card["violations"] == 0, "infeasible")
    return r, m["sha256"]


def directory(folder, plan, ids, amended):
    index = {}

    def group(name):
        return (amended if name == "deposits" else folder) / name

    for name in ids:
        root = group(name)
        state = parse(lf(root / "progress.json"))
        require(
            state["state"] == "VERIFIED" and state["checked"] == state["total"] == 300,
            f"{name} incomplete",
        )
        spec = parse(lf(root / "spec.json"))
        require(
            spec["study"] == name
            and spec["code_hash"] == ids[name]
            and canonical(spec["seeds"]) == canonical(plan[name])
            and spec["disclaimer"] == NOTICE,
            "spec",
        )
        expected = {f"{s}/{case}/{file}" for s in plan[name] for case in CASES for file in FILES}
        records = root / "records"
        actual = {p.relative_to(records).as_posix() for p in records.rglob("*") if p.is_file()}
        require(expected == actual, "folder roster")
        listing = parse(lf(root / "index.json"))
        for (s, c), meta in zip(((v, c) for v in plan[name] for c in CASES), listing, strict=True):
            require(meta["versions"] == spec["versions"], "runtime mismatch")
            index[name, s, c] = canonical(meta) + b"\n"

    def fetch(name, seed, case):
        root = group(name) / "records" / str(seed) / case
        for key, limit in FILES.items():
            require((root / key).stat().st_size <= limit, "member too large")
        blob, m = [(root / key).read_bytes() for key in FILES]
        require(m == index[name, seed, case], "index mismatch")
        return blob, m

    return fetch


@contextmanager
def open_source(path, plan, ids, amended=None):
    if path.is_dir():
        require("deposits" not in ids or amended is not None, "P03 requires replacement batch")
        yield directory(path, plan, ids, amended)
        return
    require(set(ids) == set(METHODS) and amended is None, "ZIP must cover all policies")
    with ZipFile(path) as z:
        expected = {
            f"{name}/{s}/{c}/{key}"
            for name in METHODS
            for s in plan[name]
            for c in CASES
            for key in FILES
        }
        require(len(z.namelist()) == len(expected) and set(z.namelist()) == expected, "zip roster")

        def fetch(name, seed, case):
            pair = []
            for key, limit in FILES.items():
                entry = z.getinfo(f"{name}/{seed}/{case}/{key}")
                require(
                    entry.file_size <= limit and entry.compress_type == ZIP_STORED,
                    "unexpected member",
                )
                pair.append(z.read(entry))
            return pair

        yield fetch
