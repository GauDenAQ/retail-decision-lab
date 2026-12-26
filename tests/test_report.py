from retail_lab.engine import execute, write
from retail_lab.report import latest, report


def test_report_incomplete_or_failed(tmp_path):
    assert latest("P12", tmp_path)["status"] == "MISSING"
    first = tmp_path / "20261225T010203Z_run_1111"
    execute("P01", "smoke", 901, first)
    assert latest("P01", tmp_path)["status"] == "VALIDATED_RUN"
    broken = tmp_path / "20261225T010204Z_run_2222" / "P01"
    broken.mkdir(parents=True)
    write(broken / "run_manifest.json", dict(project="P01", state="FAILED", exit_code=1))
    assert report(tmp_path) == 1
    text = (tmp_path / "latest.csv").read_text(encoding="utf-8-sig")
    assert "P01,FAILED" in text and "P12,MISSING" in text and len(text.splitlines()) == 13
