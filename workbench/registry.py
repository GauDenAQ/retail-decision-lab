"""Stable identifiers, file boundaries and method labels."""

from pathlib import Path
from importlib import import_module
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
STUDIES = {
    "capital": ("P04", "Dự phòng vốn"),
    "portfolio": ("P08", "Rủi ro danh mục"),
    "queueing": ("P09", "Điều phối hồ sơ"),
    "retention": ("P10", "Tác động của hỗ trợ"),
    "inventory": ("P13", "Dự trữ và tiếp quỹ"),
    "coordination": ("P01 + P07", "Phân bổ liên thông"),
}
SCENARIOS = ("base", "shift")
PRIMARY = ("baseline", "reference", "candidate")
HEX = re.compile(r"[a-f0-9]{64}")


def module(study):
    if study not in STUDIES:
        raise ValueError("Unknown study")
    return import_module("studies." + study + ".api")


def canonical(data):
    return json.dumps(
        data, sort_keys=True, allow_nan=False, separators=(",", ":"), ensure_ascii=False
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(study):
    """Version all execution inputs. Documentation edits do not invalidate code."""
    if study not in STUDIES:
        raise ValueError("Unknown study")
    files = [
        ROOT / x
        for x in (
            "lab.py",
            "requirements.lock",
            "studies/__init__.py",
            "studies/CONTRACT.md",
            "studies/plan.sha256",
        )
    ]
    src = ROOT / "studies" / study
    files.append(src / "PROTOCOL.md")
    for folder in [ROOT / "src/retail_lab", ROOT / "projects", ROOT / "extensions", src]:
        files.extend(p for p in folder.rglob("*.py") if not p.name.startswith("test_"))
    files.extend((ROOT / "configs").glob("*.json"))
    files.extend(
        f
        for f in src.glob("*.json")
        if f.stem in ("config", "parameters", "policy", "hyperparameters")
    )
    parts = {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
        for p in sorted(set(files))
    }
    return dict(sources=parts, code_hash=digest(canonical(parts)))


def load_plan(path):
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    if digest(raw) != (ROOT / "studies/plan-v2.sha256").read_text(encoding="utf8").split()[0]:
        raise ValueError("Seed commitment mismatch")
    plan = json.loads(raw)
    first = (ROOT / "evidence/round1/confirmation-plan.json").read_bytes().replace(b"\r\n", b"\n")
    if digest(first) != (ROOT / "studies/plan.sha256").read_text(encoding="utf8").split()[0]:
        raise ValueError("Original seed commitment mismatch")
    previous = json.loads(first)
    if any(previous[k] != plan[k] for k in STUDIES if k != "coordination"):
        raise ValueError("Unrelated study was resampled")
    if set(plan["coordination"]) & {s for seeds in previous.values() for s in seeds}:
        raise ValueError("Replacement samples overlap the initial commitment")
    if set(plan) != set(STUDIES) or any(len(s) != 100 for s in plan.values()):
        raise ValueError("Incomplete confirmation plan")
    seeds = [v for values in plan.values() for v in values]
    if len(set(seeds)) != len(seeds) or not all(
        type(s) is int and 10**7 <= s < 2**31 for s in seeds
    ):
        raise ValueError("Invalid or overlapping samples")
    return plan
