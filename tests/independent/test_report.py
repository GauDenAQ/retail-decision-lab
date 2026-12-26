"""Report all projects after interrupted or inconsistent foreground runs."""
import csv
import os

import pytest


def read_summary(runs):
    with (runs / "latest.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 12
    return {r["project"]: r for r in rows}


def test_latest_foreground_and_interrupted_run(tmp_path):
    from retail_lab import report
    from retail_lab.engine import execute

    earlier = tmp_path / "20261226T180100Z_run_78b0a2c0"
    result = execute("P01", "smoke", 36190, earlier)
    control = execute("P03", "smoke", 36191, earlier)
    assert report.report(tmp_path) == 0
    rows = read_summary(tmp_path)
    assert rows["P01"]["status"] == "VALIDATED_RUN"
    assert float(rows["P01"]["delta"]) == pytest.approx(result["delta"])
    assert rows["P02"]["status"] == "MISSING"
    assert rows["P03"]["status"] == "VALIDATED_RUN"
    assert float(rows["P03"]["delta"]) == pytest.approx(control["delta"])

    later = tmp_path / "20261226T180200Z_verify_f345bfd1"
    (later / "P01").mkdir(parents=True)
    assert report.report(tmp_path) != 0
    rows = read_summary(tmp_path)
    assert rows["P01"]["status"] == "FAILED" and rows["P01"]["delta"] == ""
    assert rows["P03"]["status"] == "VALIDATED_RUN"
    # A read-back, copy or extraction may change the directory mtime.
    modified = (later / "P01").stat().st_mtime + 3600
    os.utime(earlier / "P01", (modified, modified))
    assert report.report(tmp_path) != 0
    assert read_summary(tmp_path)["P01"]["status"] == "FAILED"


@pytest.mark.parametrize("body", ["{", "[]", "null", '{"state":"VERIFIED"}'])
def test_invalid_manifest_does_not_break_other_rows(tmp_path, body):
    from retail_lab import report
    p = tmp_path / "20261226T180307Z_run_78b0a2cb" / "P11"
    p.mkdir(parents=True)
    (p / "run_manifest.json").write_text(body, encoding="utf-8")
    assert report.report(tmp_path) != 0
    rows = read_summary(tmp_path)
    assert rows["P11"]["status"] == "FAILED"
    assert rows["P12"]["status"] == "MISSING"
