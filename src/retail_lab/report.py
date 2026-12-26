"""Evidence views. Local runs never silently replace the frozen release evaluation."""

import csv
from pathlib import Path

from .engine import IDS, RUNS, audit_files, code_hash, load, read


def latest(pid: str, runs: Path) -> dict:
    """Choose only the newest foreground run. A failure supersedes older successes."""
    folders = sorted(
        (
            d / pid
            for d in runs.glob("????????T??????Z_*")
            if (d / pid).is_dir() and d.name.split("_")[1] in ("run", "verify", "learn", "demo")
        ),
        key=lambda p: (p.parent.name[:16], p.stat().st_mtime_ns),
    )
    default = dict(
        project=pid,
        status="MISSING",
        profile="",
        seed="",
        n="",
        baseline="",
        solve="",
        delta="",
        violations="",
        wall_s="",
        evidence="",
        notes="",
    )
    try:
        load(pid)
    except (ImportError, SyntaxError) as e:
        return dict(default, notes=str(e))
    if not folders:
        return default
    folder = folders[-1]
    default["evidence"] = folder.relative_to(runs).as_posix()
    try:
        meta = read(folder / "run_manifest.json")
        if not isinstance(meta, dict):
            raise ValueError("Expected a manifest object")
        default.update({k: meta.get(k) for k in ("profile", "seed", "n")})
        if meta["project"] != pid or meta["state"] != "VERIFIED" or meta.get("exit_code") != 0:
            return dict(default, status="FAILED", notes=meta.get("error", "Incomplete evidence"))
        if code_hash(pid) != meta["code_hash"]:
            return dict(default, status="STALE", notes="Different version")
        checks = audit_files(folder)
        if checks["violations"]:
            return dict(default, status="FAILED", violations=checks["violations"])
        scores = read(folder / "metrics.json")
        return dict(
            default,
            status="VALIDATED_RUN",
            baseline=scores["methods"]["baseline"]["kpi"],
            solve=scores["methods"]["solve"]["kpi"],
            delta=scores["delta"],
            violations=0,
            wall_s=meta["wall_s"],
        )
    except (ValueError, TypeError, KeyError, OSError, IndexError, ArithmeticError) as e:
        return dict(
            default, status="FAILED", notes=f"{type(e).__name__}: incomplete or invalid evidence"
        )


def report(runs=RUNS):
    runs.mkdir(exist_ok=True)
    rows = [latest(pid, runs) for pid in IDS]
    with (runs / "latest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print("Lượt chạy gần nhất trên máy • xem runs/latest.csv")
    for r in rows:
        print(r["project"], r["status"], r["evidence"], r["notes"])
    print("Báo cáo phát hành và chuỗi đánh giá độc lập nằm riêng trong FINAL.md, runs/summary.csv.")
    return int(any(r["status"] == "FAILED" for r in rows))
