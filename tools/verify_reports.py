"""Read-only checks for report inputs and the newest local run of each requested core model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import lab  # noqa: F401  # The frozen lab entry point sets import paths and thread limits.
from retail_lab.report import latest
from quality.acceptance.records import CORE, EXT, NOTICE, VALID, finite, need, read
from tools.report_guard import preflight

ROOT = Path(__file__).resolve().parents[1]


def local(pids, runs):
    """Use the same selection as lab.py report. Refuse missing, stale or unverified runs."""
    need(pids and len(set(pids)) == len(pids) and set(pids) <= set(CORE),
         "Chọn mỗi bài P01–P12 đúng một lần")
    rows = []
    for pid in pids:
        row = latest(pid, runs)
        state = row["status"]
        need(state == "VALIDATED_RUN", f"{pid} · {state}")
        folder = runs/row["evidence"]
        meta = read(folder/"run_manifest.json")
        solution = read(folder/"metrics.json")["methods"]["solve"]
        need(meta["state"] == "VERIFIED" and type(meta["exit_code"]) is int
             and meta["exit_code"] == 0 and solution["status"] in VALID,
             f"{pid} · trạng thái")
        need(finite(row["baseline"]) and finite(row["solve"]) and finite(row["delta"])
             and solution["kpi"] == row["solve"]
             and row["delta"] == row["solve"]-row["baseline"], f"{pid} · điểm")
        rows.append({"project": pid, "evidence": row["evidence"], "state": state,
                     "solver": solution["status"], "seed": row["seed"],
                     "delta_vs_baseline": row["delta"]})
    return rows


def main(args=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--extensions", action="store_true", help="P13–P16 only")
    scope.add_argument("--local", nargs="+", choices=CORE, help="Latest local core runs")
    opts = parser.parse_args(args)
    mode = "local" if opts.local else "extensions" if opts.extensions else "publication-inputs"
    result = dict(notice=NOTICE, scope=mode, verified=False)
    try:
        if opts.local:
            result["local"] = local(opts.local, root/"runs")
        else:
            evidence = preflight(root, extension_only=opts.extensions)
            groups = dict(evidence["extended"])
            if not opts.extensions:
                groups.update(evidence["groups"])
            expected = EXT if opts.extensions else (*CORE, *EXT)
            need(set(groups) == set(expected), "Thiếu bài")
            result["pairs"] = {p: len(groups[p]["runs"]) for p in expected}
            result["total"] = sum(result["pairs"].values())
        result["verified"] = True
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError, LookupError,
            RuntimeError, AttributeError) as exc:
        result["reason"] = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
