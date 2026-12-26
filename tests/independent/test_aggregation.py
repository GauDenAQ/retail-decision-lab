"""Independent numerical and evidence-pinning checks for paired summaries."""
import hashlib
import json
from math import sqrt
from pathlib import Path

import pytest


def test_paired_mean_ci_and_indifference_band():
    from retail_lab.benchmark import summarize
    stats = summarize([-2., 0., 1., 5., 6.])
    assert stats["mean"] == 2.
    assert stats["sd"] == pytest.approx(sqrt(46 / 4))
    assert stats["worst"] == -2. and stats["best"] == 6.
    assert [stats[key] for key in ("wins", "ties", "losses")] == [3, 1, 1]
    # Student t(4), 97.5th percentile.
    half = 2.776445105 * sqrt(46 / 20)
    assert stats["ci95"] == pytest.approx([2. - half, 2. + half])
    unique = summarize([2.])
    assert unique["sd"] is None and unique["ci95"] is None


def test_evidence_checker_does_not_select_older_success(tmp_path, monkeypatch):
    from . import review
    app = "testcode"
    sources = {"model": "test"}
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(review, "signatures", lambda _: sources)
    monkeypatch.setattr(review, "code_hash", lambda _: app)
    base = Path("runs")
    previous = base / "reviewer_P01_20261226T185212123456Z"
    previous.mkdir(parents=True)
    fixture = previous / "dummy.txt"
    fixture.write_text("Example only", encoding="utf8")
    fake_manifest = dict(project="P01", review_exit=0, pytest_exit=0, stable_sources=True,
                         skipped_or_xfail=False, passed=3, sources_sha256_lf=sources, code_hash=app,
                         artifacts_sha256={fixture.name: hashlib.sha256(fixture.read_bytes()).hexdigest()})
    (previous / "review.json").write_text(json.dumps(fake_manifest), encoding="utf-8")
    assert review.check_latest("P01") == 0
    fixture.write_text("Changed", encoding="utf-8")
    assert review.check_latest("P01") != 0
    fixture.write_text("Example only", encoding="utf-8")
    newer = base / "reviewer_P01_20261226T185213123456Z"
    newer.mkdir()
    assert review.check_latest("P01") != 0
