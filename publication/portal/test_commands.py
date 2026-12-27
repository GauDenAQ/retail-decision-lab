"""Stored examples supply numbers only, never an executable command."""

import json
from pathlib import Path

import pytest

from tools.offline.lab_variants import before_example_commands
from .commands import DOCS, refresh


def test_snapshot_numeric_grid_is_current():
    source = (DOCS / "app.js").read_text("utf-8")
    assert refresh(source) == source
    assert "snapshotOptions" not in before_example_commands(source)
    assert "replayCommand(" not in before_example_commands(source)
    # Source changes cannot be hidden when projecting the legacy ZIP.
    for part in ("const snapshotOptions", "const command=replayCommand(v,request)"):
        with pytest.raises(ValueError):
            before_example_commands(source.replace(part, part + " ", 1))


@pytest.mark.parametrize("change", [
    "launcher", "script", "decimal", "extra", "seed", "off_grid", "version",
    "duplicate_flag", "wrong_run", "command_text",
])
def test_reject_changed_manifest_before_generating_source(monkeypatch, change):
    source = (DOCS / "app.js").read_text("utf-8")
    target = DOCS / "evidence/P043.json"
    read = Path.read_bytes
    record = json.loads(read(target))
    manifest = record["manifest"]
    argv = manifest["command"]
    if change == "launcher":
        argv[0] = "other"
    elif change == "script":
        argv[1] = "another.py"
    elif change == "decimal":
        argv[-1] = "pd_shock=1"
    elif change == "extra":
        argv[-1] += " && echo"
    elif change == "seed":
        argv[7] = "57"
    elif change == "off_grid":
        argv[-1] = "pd_shock=1.5"
    elif change == "version":
        manifest["data_hash"] = "0" * 64
    elif change == "duplicate_flag":
        argv.extend(argv[-2:])
    elif change == "wrong_run":
        manifest["run_id"] = "another"
    else:
        manifest["command"] = " ".join(argv)
    monkeypatch.setattr(Path, "read_bytes",
                        lambda p: json.dumps(record).encode() if p == target else read(p))
    with pytest.raises(ValueError, match="P043.json"):
        refresh(source)
