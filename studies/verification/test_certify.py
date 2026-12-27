"""Negative tests for the v1.1.0 post-processing checks. No prior local runs needed."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import pytest

from retail_lab import engine, integrated
from retail_lab.world import make_world
from studies.verification.certify import check_integrated, compare, verify_folder, PROJECTS, _p09
from studies.verification.probe_v1 import _input, _plain, queue_checks, scenario_changes


@pytest.mark.parametrize("pid", PROJECTS)
def test_bound_gap_and_false_claims(pid):
    model, data, cfg, _ = _input(pid)
    baseline = _plain(model.baseline(data, cfg))
    better = _plain(model.solve(data, cfg))
    raw = _plain(data)
    original = {"baseline": baseline, "solve": better}
    assert compare(pid, raw, original, cfg) == []
    assert better["objective"] > baseline["objective"] + 1e-7
    for edit in (
        dict(gap=-1e-6),
        dict(status="OPTIMAL", bound=baseline["objective"], gap=0),
        dict(gap=0, bound=baseline["objective"] - 1),
        dict(bound=1, gap=None),
        dict(objective=baseline["objective"] + 1),
        dict(bound=True, gap=False),
    ):
        changed = {**original, "baseline": {**baseline, **edit}}
        assert compare(pid, raw, changed, cfg), (pid, edit)
    assert compare(pid, raw, {**original, "baseline": None}, cfg)


def test_p06_scoped_comparator():
    model, data, cfg, _ = _input("P06")
    plans = {
        "best_flat": _plain(model.best_flat(data, cfg)),
        "solve": _plain(model.solve(data, cfg)),
    }
    assert compare("P06", _plain(data), plans, cfg) == []


def test_p09_rework_and_future_prefix():
    probe = queue_checks()
    assert set(probe["counts"].values()) == {24}
    assert probe["toy"]["on_time_omitted_rework"] > probe["toy"]["on_time_required_rework"]
    model, data, cfg, truth = _input("P09")
    plan = model.solve(data, cfg)
    outcome = model.evaluate(data, plan, deepcopy(truth), cfg)
    _p09(data, plan, truth, outcome)
    with pytest.raises(ValueError, match="trace hash"):
        _p09(data, plan, truth, dict(outcome, trace_sha256="a" * 64))
    with pytest.raises(ValueError, match="rework metrics"):
        _p09(data, plan, truth, dict(outcome, repeat_required=1000))


def test_scoring_shift_does_not_change_precommitted_plan():
    for result in scenario_changes().values():
        assert result["same_plan"] == result["different_score"] == result["n"] == 3


def test_independent_settlement():
    data = integrated.build("smoke", 3601, {})
    outcome = integrated.coordinate(data)
    _, truth = make_world(data["n"], 3601)
    for key in ("joint", "repaired"):
        plan = outcome[key]
        plan.update(integrated.settle(data, plan, truth))
        assert not check_integrated(data, plan, truth)
        for field in (
            "simulated_net",
            "simulated_spend",
            "remaining_conflicts",
            "peak_load",
            "violations",
        ):
            assert check_integrated(data, {**plan, field: plan[field] + 1}, truth), field


def test_saved_run_replay_rejects_resealed_score():
    tmp = Path(__file__).resolve().parents[2] / ".cache/verification"
    tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        engine.execute("P04", "smoke", 3601, Path(folder))
        path = Path(folder) / "P04"
        report = verify_folder(path)
        assert report["verified"] and not report["global_optimality_proven"]
        manifest = path / "run_manifest.json"
        metrics = path / "metrics.json"
        meta = json.loads(manifest.read_bytes())
        info = json.loads(metrics.read_bytes())
        info["methods"]["baseline"]["kpi"] += 1
        engine.write(metrics, info)
        meta["metrics_hash"] = sha256(metrics.read_bytes()).hexdigest()
        engine.write(manifest, meta)
        (path / "integrity.sha256").write_text(engine.integrity(path), encoding="ascii")
        assert not engine.audit_files(path)["violations"]
        with pytest.raises(ValueError, match="baseline.kpi"):
            verify_folder(path)
