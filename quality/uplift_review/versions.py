"""Reviewed releases only. Read strictly public sources and development artifacts."""

from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = ROOT / "research/uplift"
OLD = "5d80e8ed4ea55d188e5156b750cac2a91f3b8a5f9a277baf30e3d17b269d9b6c"
NEW = "c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0"
EVIDENCE = {OLD: "evidence.json", NEW: "evidence_rdl96.json"}


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def digest(path):
    return sha256(lf(path)).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def fingerprint(obj):
    return sha256(canonical(obj)).hexdigest()


def current_sources():
    support = ("projects/P10/learning.py", "projects/P10/__init__.py", "requirements.lock",
               "src/retail_lab/__init__.py", "src/retail_lab/world.py")
    paths = [TARGET / "PROTOCOL.md", *TARGET.glob("*.py"), *(ROOT / s for s in support)]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def evidence():
    key = fingerprint(current_sources())
    if key not in EVIDENCE:
        raise ValueError("Unreviewed source version: " + key)
    return json.loads((HERE / EVIDENCE[key]).read_bytes())
