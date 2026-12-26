"""Explicit commands with a nonzero exit status for missing or invalid evidence."""

import argparse
import math
import sys

from .engine import DISCLAIMER, IDS, PROFILES, ROOT, audit_files, execute, load, new_run


def overrides(items):
    result = {}
    for item in items:
        k, v = item.split("=", 1)
        if k in result:
            raise ValueError(f"Trùng tham số {k}")
        result[k] = float(v) if any(ch in v for ch in ".eE") else int(v)
        if not math.isfinite(result[k]):
            raise ValueError("Nonfinite value")
    return result


def main():
    p = argparse.ArgumentParser(description="Retail Decision Lab • chỉ dữ liệu giả lập")
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in (
        "doctor",
        "list",
        "report",
        "demo",
        "exercise",
        "verify",
        "run",
        "benchmark",
        "integrated",
        "data",
        "audit",
        "learn",
    ):
        c = sub.add_parser(cmd)
        if cmd in ("run", "verify", "benchmark", "exercise"):
            c.add_argument("pid", choices=IDS + (("all",) if cmd == "verify" else ()))
        if cmd in ("run", "verify", "benchmark", "integrated", "data", "learn"):
            c.add_argument(
                "--profile", choices=PROFILES, default="standard" if cmd == "benchmark" else "small"
            )
            c.add_argument("--seed", type=int, default=42)
            c.add_argument(
                "--set", dest="items", action="append", default=[], metavar="NAME=NUMBER"
            )
        if cmd == "exercise":
            c.add_argument("--new", action="store_true", required=True)
        if cmd == "demo":
            c.add_argument("--port", type=int, default=8765)
            c.add_argument("--no-browser", action="store_true")
        if cmd == "benchmark":
            c.add_argument("--count", type=int)
        if cmd == "audit":
            c.add_argument("folder", type=__import__("pathlib").Path)
    a = p.parse_args()
    print(DISCLAIMER, flush=True)
    if a.cmd == "doctor":
        from .doctor import doctor

        return doctor(ROOT)
    if a.cmd == "list":
        for pid in IDS:
            try:
                m, _ = load(pid)
                print(pid, m.TITLE, "|", m.KPI, "|", m.UNIT, "|", ", ".join(m.CONTROLS))
            except ImportError as e:
                print(pid, "Chưa có mô-đun", e)
        return 0
    if a.cmd == "audit":
        checks = audit_files(a.folder)
        print(checks)
        return int(bool(checks["violations"]))
    if a.cmd == "report":
        from .report import report

        return report()
    if a.cmd == "demo":
        from .web import serve

        return serve(a.port, not a.no_browser)
    if a.cmd == "exercise":
        from .exercise import prepare

        return prepare(a.pid)
    params = overrides(a.items)
    if a.cmd == "integrated":
        from .integrated import run

        return run(a.profile, a.seed, params)
    if a.cmd == "benchmark":
        from .benchmark import benchmark

        return benchmark(a.pid, a.profile, a.seed, params, a.count)
    if a.cmd == "data":
        from .world import export_tables

        if PROFILES[a.profile] > 10000:
            raise ValueError("CSV capped at 10,000; run stress via benchmark")
        target = new_run("data") / "world"
        export_tables(target, PROFILES[a.profile], a.seed)
        print(target.relative_to(ROOT))
        return 0
    if a.cmd == "learn":
        from .learn import run

        return run(a.profile, a.seed, params)
    folder = new_run(a.cmd)
    print(folder.relative_to(ROOT), flush=True)
    errors = 0
    for pid in IDS if a.pid == "all" else [a.pid]:
        try:
            out = execute(pid, a.profile, a.seed, folder, params, mode=a.cmd)
            scores = "  ".join(f"{key}={v['kpi']:,.4f}" for key, v in out["methods"].items())
            print(
                f"{pid} {out['title']} | {scores} {out['unit']} | violations={out['violations']} | {out['meta']['wall_s']:.3f}s",
                flush=True,
            )
        except Exception as e:
            errors += 1
            print(f"{pid} FAILED {type(e).__name__}: {e}", file=sys.stderr)
    return int(errors > 0)
