"""Non-destructive reproduction and fault injection for the release commands.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from contextlib import contextmanager
from copy import deepcopy
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tools import release, report_guard as guard


ROOT = Path(__file__).resolve().parents[1]
FINAL = ("FINAL.md", "runs/summary.csv", "reports/extended/summary.csv", "reports/extended/README.md")
CORE = "reports/evaluation.json"
EXTRA = "reports/extended/P13.json"
LOADS = "reports/loads.json"
LIMITS = "reports/time_limit.json"
CLI = "reports/acceptance.json"
ABSENT = object()


@pytest.fixture(scope="module")
def mirror(tmp_path_factory):
    """Transfer only public inputs. No git, demo catalog, prior reports or private runs."""
    dst = tmp_path_factory.mktemp("P01 P16") / "app"
    paths = {"lab.py", "extended.py", "requirements.lock", "pytest.ini", "quality/__init__.py",
             CORE, LOADS, LIMITS, CLI, "reports/reconciliation.json"}
    for pattern in ("configs/*.json", "src/retail_lab/*.py", "extensions/*.py",
                    "quality/acceptance/*.py", "projects/P*/**/*.py", "projects/P*/study.csv",
                    "tests/independent/**/*.py", "tests/extended/*.py", "tools/*.py",
                    "reports/reviews/*/*", "reports/extended/reviews/*/*", "reports/scale/**/*",
                    "reports/extended/P1[3-6].json"):
        paths.update(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern) if p.is_file())
    assert set(FINAL).isdisjoint(paths)
    for name in sorted(paths):
        (dst/name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT/name, dst/name)
    return dst


@contextmanager
def change(root, file, path="", value=ABSENT):
    target = root/file
    raw = target.read_bytes()
    try:
        if not path:
            if value is ABSENT:
                target.unlink()
            else:
                target.write_bytes(value(raw))
        else:
            obj = json.loads(raw)
            keys = [int(x) if x.isdigit() else x for x in path.split(".")]
            item = obj
            for k in keys[:-1]:
                item = item[k]
            field = keys[-1]
            if value is ABSENT:
                del item[field]
            else:
                old = item[field]
                item[field] = value(old) if callable(value) else value
            target.write_bytes(guard.orjson.dumps(obj))
        assert not target.exists() or target.read_bytes() != raw
        yield
    finally:
        target.write_bytes(raw)


def invoke(root, script="release", *args):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", f"tools/{script}.py", *args],
                          cwd=root, env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"),
                          capture_output=True, encoding="utf8", timeout=120)


def output_state(root):
    return {name: ((root/name).read_bytes(), (root/name).stat().st_mtime_ns)
            for name in FINAL if (root/name).exists()}


def test_clean_rebuild_without_outputs(mirror):
    assert not (mirror/"docs/catalog.json").exists()
    for name in FINAL:
        (mirror/name).unlink(missing_ok=True)
    assert not output_state(mirror)
    checked = guard.preflight(mirror)
    assert len(checked["groups"]) == 12 and len(checked["extended"]) == 4
    assert len(checked["checks"]) == 85
    assert not output_state(mirror)
    for script, files in (("extended_release", FINAL[2:]), ("release", FINAL)):
        job = invoke(mirror, script)
        assert job.returncode == 0, job.stderr
        assert guard.NOTICE in job.stdout
        for name in files:
            got = guard.lf(mirror/name)
            source = guard.lf(ROOT/name)
            if name.endswith(".csv") and got != source:
                # On Python >=3.11 sample standard deviations are correctly rounded once.
                # The 3.10 archive used two rounds. All other columns must match exactly.
                def parse(b):
                    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
                left, right = parse(got), parse(source)
                assert len(left) == len(right)
                for a, b in zip(left, right):
                    for key in ("sd", "lower", "upper"):
                        assert float(a.pop(key)) == pytest.approx(float(b.pop(key)), rel=1e-13, abs=1e-13)
                    assert a == b
            else:
                assert got == source


def test_fresh_run_ids_and_measurements_do_not_need_published_pins(mirror):
    with change(mirror, CORE, "projects.P01.evidence", "20261225T000000Z_holdout_P01_01234567"), \
         change(mirror, CORE, "projects.P01.runs.0.wall_s", lambda x:x+2), \
         change(mirror, EXTRA, "runs.0.meta.wall_s", lambda x:x+1), \
         change(mirror, LIMITS, "runs.1.manifest.wall_s", lambda x:x+1), \
         change(mirror, LOADS, "runs.0.wall_s", lambda x:x+3):
        proof = guard.preflight(mirror)
        assert proof["groups"]["P01"]["evidence"].endswith("01234567")


@pytest.mark.parametrize("file,path,value", [
    (CORE, "state", "FAILED"),
    (CORE, "projects.P01.runs.0.input_hash", ABSENT),
    (CORE, "projects.P02.runs.0.decision_hashes.solve", ""),
    (CORE, "projects.P07.runs.0.violations", False),
    (CORE, "projects.P01.runs.0.details.solve.status", "FAILED"),
    (CORE, "projects.P04.runs.0.details.solve.excess_capital", lambda x:x+1),
    (CORE, "projects.P12.runs.0.details.solve.null_fwer", lambda x:x+0.00001),
    (CORE, "projects.P12.runs.0.details.solve.replications", 0),
    (CORE, "projects.P09.runs.0.details.solve.trace_violations", 1),
    ("reports/reviews/P01/review.json", "passed", 9999),
    ("reports/reviews/integrated/review.json", "review_exit", 1),
    ("reports/reviews/integrated/pytest.txt", "", ABSENT),
    ("reports/reconciliation.json", "checks.0.reported", lambda x:x+5),
    ("reports/reconciliation.json", "checks.0.error", -1),
    (EXTRA, "runs.0.meta.state", "FAILED"),
    (EXTRA, "runs.0.meta.exit_code", False),
    (EXTRA, "runs.0.meta.decisions", ABSENT),
    (EXTRA, "runs.0.meta.metrics_hash", "e"*64),
    (EXTRA, "runs.0.meta.validator_hash", "a"*64),
    (EXTRA, "runs.0.meta.config_hash", "a"*64),
    (EXTRA, "runs.0.meta.wall_s", -1),
    (EXTRA, "runs.0.methods.baseline.status", "FAILED"),
    (EXTRA, "runs.0.violations", None),
    ("reports/extended/reviews/P13/review.json", "log_sha256", "0"*64),
    (CLI, "commands.13.command", "python lab.py doctor"),
    (CLI, "commands.0.exit", False),
    (CLI, "learning.metrics.logit.ece", lambda x:x+0.001),
    (CLI, "integration.0.manifest.state", "FAILED"),
    (CLI, "integration.0.manifest.exit_code", 1),
    (CLI, "integration.0.metrics.independent.status.P02", "FAILED"),
    (CLI, "integration.2.manifest.params.budget_each", 10),
    (CLI, "integration.0.metrics.joint.remaining_conflicts", 1),
    (LOADS, "runs.0.n", 0),
    (LOADS, "runs.0.violations", False),
    (LOADS, "runs.0.methods.solve.status", "FAILED"),
    (LOADS, "runs.1.methods.coordinate.status", "FAILED"),
    (LOADS, "runs.2.methods.solve.kpi", None),
    (LOADS, "runs.3.decisions.solve", "missing"),
    (LOADS, "runs.4", ABSENT),
    (LOADS, "evidence", ABSENT),
    (LIMITS, "runs.0.manifest.state", "FAILED"),
    (LIMITS, "runs.1.manifest.exit_code", 1),
    (LIMITS, "runs.1.manifest.decisions.density", "a"*64),
    (LIMITS, "runs.0.metrics.methods.solve.status", "FAILED"),
    (LIMITS, "runs.0.metrics.violations", 1),
    (LIMITS, "runs.1.manifest.data_hash", "0"*64),
    (LIMITS, "runs.1.manifest.test_report_hash", "0"*64),
    (LIMITS, "delta_k", lambda x:x+0.001),
    ("projects/P01/study.csv", "", lambda raw: raw.replace(b"OPTIMAL", b"FAILED", 1)),
    ("projects/P01/study.csv", "", lambda raw: b"".join(
        r for r in raw.splitlines(keepends=True) if b",no_risk," not in r)),
    ("reports/scale/single.json", "manifest.state", "FAILED"),
    ("reports/scale/million/P01/validator.json", "violations", 1),
    ("reports/scale/ten-million/P01/blocks.jsonl", "", lambda raw: raw.replace(b"FEASIBLE", b"FAILED", 1)),
    ("reports/scale/ten-million/P01/metrics.json", "", ABSENT),
])
def test_inputs_fail_closed_without_writes(mirror, file, path, value):
    before = output_state(mirror)
    with change(mirror, file, path, value), pytest.raises(ValueError):
        guard.preflight(mirror)
    assert output_state(mirror) == before


def test_direct_summarizer_cannot_hide_failure():
    raw = guard.read(ROOT/CORE)["projects"]["P01"]
    for k in ("baseline", "solve"):
        bad = deepcopy(raw)
        bad["runs"][0]["details"][k]["status"] = "FAILED"
        with pytest.raises(ValueError):
            release.summarize_project("P01", bad)


def test_resealed_time_control_cannot_change_without_the_policy(mirror):
    raw = guard.read(mirror/LIMITS)
    trial = raw["runs"][1]
    trial["metrics"]["methods"]["density"]["kpi"] += 1
    trial["manifest"]["metrics_hash"] = guard.digest(guard.orjson.dumps(trial["metrics"]))
    with change(mirror, LIMITS, value=lambda _:guard.orjson.dumps(raw)), pytest.raises(ValueError):
        guard.preflight(mirror)


@pytest.mark.parametrize("path,artifact", [
    ("reports/reviews/P01", "greedy.json"),
    ("reports/reviews/integrated", "staff_bottleneck.json"),
    ("reports/extended/reviews/P13", "wrong_value.json"),
])
def test_even_a_consistently_removed_attachment_blocks_publication(mirror, path, artifact):
    review = f"{path}/review.json"
    raw = guard.read(mirror/review)
    del raw["artifacts_sha256"][artifact]
    with change(mirror, f"{path}/{artifact}"), change(mirror, review, value=lambda _:guard.orjson.dumps(raw)):
        with pytest.raises(ValueError, match="thiếu minh chứng"):
            guard.preflight(mirror)


@pytest.mark.parametrize("script,file,path,value", [
    ("release", CORE, "projects.P01.runs.0.details.solve.status", "FAILED"),
    ("release", EXTRA, "runs.0.methods.solve.status", "FAILED"),
    ("extended_release", EXTRA, "runs.0.methods.solve.status", "FAILED"),
    ("release", LIMITS, "", ABSENT),
    ("release", "reports/scale/ten-million/P01/metrics.json", "", ABSENT),
    ("release", LOADS, "runs.0.methods.solve.status", "FAILED"),
])
def test_cli_cannot_write_even_the_appendix_on_error(mirror, script, file, path, value):
    before = output_state(mirror)
    with change(mirror, file, path, value):
        out = invoke(mirror, script)
        assert out.returncode == 1 and "PASS" not in out.stdout and "Verified" not in out.stdout
    assert output_state(mirror) == before


def test_no_export_without_complete_local_reviews(mirror):
    before = output_state(mirror)
    out = invoke(mirror,"extended_release","--export")
    assert out.returncode == 1 and "P13" in out.stderr
    assert output_state(mirror) == before


def test_latest_export_review_requires_matching_series(mirror):
    before = output_state(mirror)
    path = mirror/"runs/reviewer_P13_20261226T010203111222Z"
    shutil.copytree(mirror/"reports/extended/reviews/P13", path)
    try:
        assert guard._witness(mirror, "P13")["folder"] == path
        with pytest.raises(ValueError):
            guard.preflight(mirror, extension_only=True, exporting=True)
        with change(mirror, path/"review.json", "review_exit", 1):
            out = invoke(mirror, "extended_release", "--export")
            assert out.returncode == 1 and "review_exit" in out.stderr
    finally:
        shutil.rmtree(path)
    assert output_state(mirror) == before


def test_disk_error_rolls_back_already_replaced_files(tmp_path, monkeypatch):
    first, second, third = [tmp_path/name for name in ("keep.csv","new.md","blocked.md")]
    first.write_bytes(b"original")
    third.write_bytes(b"unavailable")
    real = os.replace

    def interrupt(a,b):
        if b == third:
            raise PermissionError("simulated file in use")
        real(a,b)

    monkeypatch.setattr(os,"replace",interrupt)
    with pytest.raises(PermissionError):
        guard.publish(tmp_path, {first:b"first", second:b"second", third:b"third"})
    assert first.read_bytes() == b"original" and third.read_bytes() == b"unavailable"
    assert not second.exists() and sorted(tmp_path.iterdir()) == sorted([first, third])
