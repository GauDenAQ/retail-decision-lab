"""Development batch and optional, separately committed confirmation cohort."""

from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import time

import numpy as np
import psutil
import scipy
from threadpoolctl import threadpool_info, threadpool_limits

from . import DEVELOPMENT, NOTICE
from .analysis import summarize, tabular
from .api import _experiment, canonical, fingerprint

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
LOCK = ROOT / "FREEZE.json"
IMPORTS = (
    "src/retail_lab/__init__.py",
    "src/retail_lab/world.py",
    "projects/P10/__init__.py",
    "projects/P10/learning.py",
    "requirements.lock",
)


def sha_lf(path: Path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sources():
    paths = [ROOT / "PROTOCOL.md", *ROOT.glob("*.py"), *(REPO / p for p in IMPORTS)]
    return {p.relative_to(REPO).as_posix(): sha_lf(p) for p in sorted(paths)}


def _dump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n"


def _new(path: Path, text: str):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def lock_data(plan_sha256):
    if type(plan_sha256) is not str or not re.fullmatch(r"[a-f0-9]{64}", plan_sha256):
        raise ValueError("Expected a lowercase SHA-256 hex digest")
    code = sources()
    summary = json.loads((ROOT / "development.json").read_text(encoding="utf-8"))
    files = {key: sha_lf(ROOT / ("development" + key)) for key in (".jsonl", ".csv", ".json")}
    if (
        summary["source_sha256"] != fingerprint(code)
        or summary["outputs"] != {k: files[k] for k in (".jsonl", ".csv")}
        or summary["phase"] != "development"
        or summary["n"] != len(DEVELOPMENT)
    ):
        raise ValueError("Development evidence is stale")
    return dict(
        notice=NOTICE,
        plan_sha256=plan_sha256,
        n=100,
        source_sha256_lf=code,
        development_sha256_lf=files,
        development_seeds=list(DEVELOPMENT),
    )


def verify_freeze():
    raw = LOCK.read_text(encoding="utf-8")
    lock = json.loads(raw)
    if raw != _dump(lock_data(lock["plan_sha256"])):
        raise ValueError("Freeze, protocol, code or evidence mismatch")
    return lock["plan_sha256"]


def freeze(plan_sha256):
    # Commit only the digest. The owner keeps the unopened plan elsewhere.
    current = lock_data(plan_sha256)
    _new(LOCK, _dump(current))
    if verify_freeze() != plan_sha256:
        raise ValueError("Could not verify the commitment")
    return sha_lf(LOCK)


def parse_plan(raw, expected):
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Plan differs from its commitment")
    values = json.loads(raw.decode("utf-8"))
    if (
        type(values) is not list
        or len(values) != 100
        or not all(type(s) is int and 0 < s < 2**32 for s in values)
        or len(set(values)) != 100
        or set(values).intersection(DEVELOPMENT)
    ):
        raise ValueError("Expected 100 distinct, fresh, positive 32-bit integers")
    return tuple(values)


def cohort(phase, plan):
    if phase == "development" and plan is None:
        if LOCK.exists():
            verify_freeze()
        return DEVELOPMENT, None
    if phase != "confirmation" or not isinstance(plan, Path):
        raise ValueError("Specify a plan only for confirmation")
    expected = verify_freeze()
    return parse_plan(plan.read_bytes(), expected), expected


def _save(phase, artifacts, write, runtime):
    for suffix, text in artifacts.items():
        path = ROOT / (phase + suffix)
        if path.exists():
            if path.read_text(encoding="utf-8") != text:
                raise ValueError(f"File differs from reproducible output: {path.name}")
        elif not write:
            raise FileNotFoundError(path.name)
    if write:
        artifacts["_resources.json"] = _dump(runtime)
        for suffix, text in artifacts.items():
            path = ROOT / (phase + suffix)
            if not path.exists():
                _new(path, text)


def batch(phase, plan, write):
    start = time.perf_counter()
    cpu = time.process_time()
    source = fingerprint(sources())
    seeds, commitment = cohort(phase, plan)
    with threadpool_limits(limits=1):
        active = [q["num_threads"] for q in threadpool_info()]
        if any(n != 1 for n in active):
            raise ValueError("Not a single-thread execution")
        records = []
        for i, seed in enumerate(seeds, 1):
            row = _experiment(seed)
            records.append(row)
            if i % 10 == 0 or i == len(seeds):
                print(phase, i, "/", len(seeds), flush=True)
        text = {".jsonl": "".join(canonical(r) + "\n" for r in records), ".csv": tabular(records)}
        summary = summarize(records, phase, seeds)
        summary.update(
            source_sha256=source,
            plan_sha256=commitment,
            outputs={k: sha256(v.encode()).hexdigest() for k, v in text.items()},
        )
        text[".json"] = _dump(summary)
    if fingerprint(sources()) != source or (
        commitment is not None and verify_freeze() != commitment
    ):
        raise ValueError("Source or freeze changed during execution")
    peak = getattr(psutil.Process().memory_info(), "peak_wset", None)
    runtime = dict(
        notice=NOTICE,
        phase=phase,
        n=len(seeds),
        source_sha256=source,
        threads=active,
        os=platform.system(),
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        wall_s=time.perf_counter() - start,
        cpu_s=time.process_time() - cpu,
        peak_wset_mib=peak / 2**20 if peak else None,
    )
    _save(phase, text, write, runtime)
    return dict(
        notice=NOTICE,
        phase=phase,
        primary=summary["primary"],
        outcome=summary["outcome"],
        contrast=summary["contrast"],
        runtime=runtime,
    )
