"""Application evidence must distinguish complete, altered and interrupted runs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


@pytest.fixture(scope="module")
def stored(tmp_path_factory):
    from retail_lab.engine import execute
    fresh = tmp_path_factory.mktemp("Đánh giá độc lập")
    execute("P01", "smoke", 33008, fresh)
    return fresh / "P01"


def cli_audit(folder):
    return subprocess.run([sys.executable, "lab.py", "audit", str(folder)], capture_output=True,
                          encoding="utf-8", timeout=20, cwd=Path(__file__).resolve().parents[2],
                          env=dict(os.environ, PYTHONUTF8="1"))


def test_original_run(stored):
    result = cli_audit(stored)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("modification", [
    "config", "input", "solve", "metrics", "stale_code", "interrupted", "missing_report",
    "missing_metrics", "missing_validator", "missing_extra",
    "seed", "n", "profile", "command", "missing_log",
])
def test_audit_rejects_incomplete_or_changed_evidence(stored, tmp_path, modification):
    folder = shutil.copytree(stored, tmp_path / "P01")

    def change(file, key, value):
        path = folder / (file + ".json")
        obj = json.loads(path.read_text(encoding="utf-8"))
        obj[key] = value
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    if modification == "config":
        change("config", "cash_per_client", 999)
    elif modification == "input":
        change("input", "budget", 999)
    elif modification == "solve":
        change("solve", "objective", 999)
    elif modification == "metrics":
        change("metrics", "delta", 999)
    elif modification == "stale_code":
        change("run_manifest", "code_hash", "0" * 64)
    elif modification == "interrupted":
        change("run_manifest", "state", "RUNNING")
        change("run_manifest", "exit_code", None)
    elif modification in {"seed", "n", "profile", "command"}:
        changes = dict(seed=23008, n=809, profile="small", command=["python", "lab.py", "list"])
        change("run_manifest", modification, changes[modification])
    elif modification == "missing_log":
        (folder / "command.log").rename(folder / "withheld.log")
    else:
        excluded = {"missing_report": "test_report", "missing_metrics": "metrics",
                    "missing_validator": "validator", "missing_extra": "greedy"}
        (folder / (excluded[modification] + ".json")).rename(folder / "withheld.json")
    result = cli_audit(folder)
    from retail_lab.engine import code_hash
    assert json.loads((stored / "run_manifest.json").read_text(encoding="utf-8"))["code_hash"] == code_hash("P01"), (
        "Source changed during audit. Re-run once the code is stable.")
    assert result.returncode != 0, result.stdout + result.stderr
