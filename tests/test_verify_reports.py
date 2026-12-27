"""Command contract for report inputs and local run selection."""
import json

import pytest

from retail_lab.engine import execute, read, write
from tools import verify_reports as checker


@pytest.mark.parametrize("args,total", [([], 100), (["--extensions"], 20)])
def test_read_evidence(capsys, args, total):
    assert checker.main(args) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["verified"] is True and sum(data["pairs"].values()) == data["total"] == total


def test_failure_even_when_latest_was_previously_good(tmp_path,capsys):
    runs = tmp_path/"runs"
    folder = runs/"20261225T010203Z_run_1111"
    cmd = ["--local", "P01"]
    execute("P01", "smoke", 71992, folder)
    capsys.readouterr()
    assert checker.main(cmd, tmp_path) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["verified"] and data["local"][0]["seed"] == 71992
    assert checker.main([*cmd,"P07"], tmp_path) == 1
    assert "P07 · MISSING" in capsys.readouterr().out
    broken = runs/"20261225T010204Z_run_2222"/"P01"
    broken.mkdir(parents=True)
    write(broken/"run_manifest.json", {"project":"P01", "state":"FAILED", "exit_code":1})
    assert checker.main(cmd, tmp_path) == 1
    assert "P01 · FAILED" in capsys.readouterr().out
    assert not (runs/"latest.csv").exists()


def test_reject_outdated_and_duplicate_rows(tmp_path,capsys):
    folder = tmp_path/"runs"/"20261225T010203Z_run_1111"
    execute("P01", "smoke", 42, folder)
    capsys.readouterr()
    manifest = folder/"P01"/"run_manifest.json"
    data = read(manifest)
    data["code_hash"] = "0"*64
    write(manifest, data)
    assert checker.main(["--local", "P01"], tmp_path) == 1
    assert "STALE" in capsys.readouterr().out
    assert checker.main(["--local","P01","P01"], tmp_path) == 1
    assert json.loads(capsys.readouterr().out)["verified"] is False


def test_no_fallback_to_old_reports(tmp_path, capsys):
    assert checker.main([], tmp_path) == 1
    assert json.loads(capsys.readouterr().out)["verified"] is False
    assert not list(tmp_path.iterdir())
