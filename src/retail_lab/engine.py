"""Run one scenario, persist all decisions and verify the saved files."""

from __future__ import annotations

import copy
import hashlib
import math
import os
import platform
import sys
import time
import uuid
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

import numpy as np
import orjson
import psutil
import scipy

from . import DISCLAIMER
from .world import AS_OF, make_world

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
IDS = tuple(f"P{i:02}" for i in range(1, 13))
PROFILES = orjson.loads((ROOT / "configs/profiles.json").read_bytes())
PLAN = orjson.loads((ROOT / "configs/evaluation.json").read_bytes())
VALID = {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}


def dump(obj) -> bytes:
    def fallback(x):
        if isinstance(x, np.ndarray):
            return x.tolist()
        if isinstance(x, np.generic):
            return x.item()
        raise TypeError(type(x).__name__)

    return orjson.dumps(
        obj, option=orjson.OPT_SERIALIZE_NUMPY | orjson.OPT_NON_STR_KEYS, default=fallback
    )


def write(path: Path, obj) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(dump(obj))
    os.replace(tmp, path)


def read(path: Path):
    return orjson.loads(path.read_bytes())


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def code_hash(pid: str) -> str:
    paths = [
        ROOT / "lab.py",
        ROOT / "requirements.lock",
        *sorted((ROOT / "configs").glob("*.json")),
        *sorted((ROOT / "src/retail_lab").glob("*.py")),
        *sorted((ROOT / f"projects/{pid}").glob("*.py")),
    ]
    return digest(
        b"".join(
            p.relative_to(ROOT).as_posix().encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n")
            for p in paths
        )
    )


def new_run(prefix: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = RUNS / f"{stamp}_{prefix}_{uuid.uuid4().hex[:8]}"
    folder.mkdir(parents=True)
    return folder


def load(pid: str):
    if pid not in IDS:
        raise ValueError("Unknown project")
    return import_module(f"projects.{pid}.model"), import_module(f"projects.{pid}.audit")


def config(m, profile: str, params: dict | None = None) -> dict:
    if profile not in PROFILES:
        raise ValueError(profile)
    cfg = dict(getattr(m, "DEFAULTS", {}))
    cfg.update({k: v[1] for k, v in m.CONTROLS.items()})
    for k, v in (params or {}).items():
        if k not in cfg or type(v) not in (int, float) or not math.isfinite(v):
            raise ValueError(f"Unknown or invalid parameter: {k}")
        if k in m.CONTROLS:
            _, d, lo, hi, step = m.CONTROLS[k]
            if not lo <= v <= hi or (type(d) == int and type(step) == int and v != int(v)):
                raise ValueError(f"{k} outside permissible range [{lo}, {hi}] or not integral")
        if type(cfg[k]) == int and int(v) == v:
            v = int(v)
        cfg[k] = v
    cfg.update(profile=profile, n=getattr(m, "SIZES", {}).get(profile, PROFILES[profile]))
    return cfg


def integrity(folder: Path) -> str:
    """Detect accidental changes to run metadata, not an authenticated signature."""
    return digest(
        (folder / "run_manifest.json").read_bytes() + b"\n" + (folder / "command.log").read_bytes()
    )


def audit_files(folder: Path, *, final=True) -> dict:
    """Replay from disk. Refuse partial output, changed config, data or altered choices."""
    meta = read(folder / "run_manifest.json")
    cfg = read(folder / "config.json")
    data = read(folder / "input.json")
    m, audit = load(meta["project"])
    if set(meta["methods"]) != {"baseline", "solve", *getattr(m, "EXTRA", {})}:
        raise ValueError("Wrong method set")
    if final:
        if integrity(folder) != (folder / "integrity.sha256").read_text(encoding="ascii").strip():
            raise ValueError("Manifest or command log changed")
        if (
            cfg["n"] != meta["n"]
            or cfg["profile"] != meta["profile"]
            or str(meta["seed"]) != meta["command"][7]
        ):
            raise ValueError("Run parameters differ from manifest")
        if (
            meta["state"] != "VERIFIED"
            or meta["exit_code"] != 0
            or code_hash(meta["project"]) != meta["code_hash"]
        ):
            raise ValueError("Incomplete run or different code version")
        for name in ("metrics", "test_report", "validator"):
            if digest((folder / f"{name}.json").read_bytes()) != meta[f"{name}_hash"]:
                raise ValueError(f"Altered {name}")
        if (
            not read(folder / "test_report.json")["passed"]
            or read(folder / "validator.json")["violations"]
        ):
            raise ValueError("Invalid evidence")
    failures = {}
    for key in meta["methods"]:
        d = read(folder / f"{key}.json")
        issues = list(audit.check(data, d, cfg))
        if d.get("status") not in VALID or not math.isfinite(d.get("objective", float("nan"))):
            issues.append("no feasible objective")
        if digest((folder / f"{key}.json").read_bytes()) != meta["decisions"][key]:
            issues.append("decision fingerprint")
        failures[key] = issues
    if not {"baseline", "solve"} <= set(failures):
        raise ValueError("Missing baseline or solve")
    if (
        digest((folder / "input.json").read_bytes()) != meta["data_hash"]
        or digest(dump(cfg)) != meta["config_hash"]
    ):
        failures["evidence"] = ["input or config changed"]
    return dict(violations=sum(map(len, failures.values())), issues=failures)


def resources() -> dict:
    mem = psutil.Process().memory_info()
    peak = getattr(mem, "peak_wset", None)
    if peak is None and sys.platform.startswith("linux"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return dict(
        process_peak_MiB=round(peak / 2**20, 2) if peak else None,
        python=platform.python_version(),
        os=platform.system(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        threads_requested=1,
        logical_cpu=psutil.cpu_count(),
        ram_MiB=psutil.virtual_memory().total // 2**20,
    )


def execute(pid: str, profile: str, seed: int, base: Path, params=None, *, mode="run") -> dict:
    """Use common random numbers for every policy. Never feed scores to a solver."""
    folder = base / pid
    folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    cpu = time.process_time()
    t = {}
    meta = dict(
        project=pid,
        seed=seed,
        profile=profile,
        run_id=base.name,
        mode=mode,
        as_of=AS_OF.isoformat(),
        disclaimer=DISCLAIMER,
        started=datetime.now(timezone.utc).isoformat(),
        code_hash=code_hash(pid),
        command=["python", "lab.py", "run", pid, "--profile", profile, "--seed", str(seed)]
        + [x for k, v in (params or {}).items() for x in ("--set", f"{k}={v}")],
        state="RUNNING",
        exit_code=None,
        decisions={},
        timing_s=t,
    )
    write(folder / "run_manifest.json", meta)
    try:
        m, audit = load(pid)
        cfg = config(m, profile, params)
        write(folder / "config.json", cfg)
        meta["config_hash"] = digest(dump(cfg))
        meta["n"] = cfg["n"]
        methods = {"baseline": m.baseline, **getattr(m, "EXTRA", {}), "solve": m.solve}
        meta["methods"] = list(methods)
        t0 = time.perf_counter()
        world, truth = make_world(cfg["n"], seed)
        data = (
            m.generate_timed(world, cfg, t)
            if hasattr(m, "generate_timed")
            else m.generate(world, cfg)
        )
        del world
        t["generate"] = time.perf_counter() - t0 - t.get("train", 0) - t.get("inference", 0)
        t0 = time.perf_counter()
        write(folder / "input.json", data)
        meta["data_hash"] = digest((folder / "input.json").read_bytes())
        t["write"] = time.perf_counter() - t0
        stats = {}
        # Finish all decisions before opening the hidden outcome stream.
        for name, method in methods.items():
            t0 = time.perf_counter()
            decision = method(data, cfg)
            t[name] = time.perf_counter() - t0
            if decision["status"] not in VALID:
                raise ValueError(f"{name}: {decision['status']}")
            t0 = time.perf_counter()
            write(folder / f"{name}.json", decision)
            meta["decisions"][name] = digest((folder / f"{name}.json").read_bytes())
            t["write"] += time.perf_counter() - t0
            if name == "solve":
                explanation = m.explain(data, decision, cfg)
        if digest(dump(data)) != meta["data_hash"] or digest(dump(cfg)) != meta["config_hash"]:
            raise ValueError("Solver changed its inputs")
        write(folder / "run_manifest.json", meta)
        t0 = time.perf_counter()
        checks = audit_files(folder, final=False)
        t["validate"] = time.perf_counter() - t0
        write(folder / "validator.json", checks)
        if checks["violations"]:
            raise ValueError(f"Validation failed: {str(checks['issues'])[:500]}")
        t0 = time.perf_counter()
        for name in methods:
            d = read(folder / f"{name}.json")
            s = m.evaluate(data, d, copy.deepcopy(truth), cfg)
            if not math.isfinite(s["kpi"]):
                raise ValueError("Non-finite score")
            stats[name] = {
                **s,
                **{k: d.get(k) for k in ("objective", "status", "gap", "bound")},
                "runtime_s": t[name],
            }
        t["evaluate"] = time.perf_counter() - t0
        b = stats["baseline"]["kpi"]
        delta = stats["solve"]["kpi"] - b
        metrics = dict(
            project=pid,
            title=m.TITLE,
            unit=m.UNIT,
            kpi=m.KPI,
            methods=stats,
            delta=delta,
            delta_pct=100 * delta / b if b > 0 else None,
            violations=checks["violations"],
            example=explanation,
            disclaimer=DISCLAIMER,
        )
        write(folder / "metrics.json", metrics)
        write(
            folder / "test_report.json",
            dict(
                checks=[
                    "saved decisions",
                    "forecast and feasibility",
                    "input immutability",
                    "finite paired scores",
                ],
                test_suite="separate pytest run",
                passed=True,
            ),
        )
        for name in ("metrics", "test_report", "validator"):
            meta[f"{name}_hash"] = digest((folder / f"{name}.json").read_bytes())
        meta.update(exit_code=0, state="VERIFIED")
        return {**metrics, "meta": meta}
    except Exception as e:
        meta.update(exit_code=1, state="FAILED", error=f"{type(e).__name__}: {e}")
        write(folder / "test_report.json", dict(passed=False, error=meta["error"]))
        raise
    finally:
        meta.update(
            wall_s=time.perf_counter() - start,
            cpu_s=time.process_time() - cpu,
            resources=resources(),
        )
        write(folder / "run_manifest.json", meta)
        (folder / "command.log").write_text(
            " ".join(meta["command"]) + "\nexit=" + str(meta["exit_code"]), encoding="utf-8"
        )
        (folder / "integrity.sha256").write_text(integrity(folder), encoding="ascii")
