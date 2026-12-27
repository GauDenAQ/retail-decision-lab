"""End-to-end contract, tamper and recovery tests for local studies."""

import math
import pytest

import lab  # noqa: F401
from workbench.registry import STUDIES, canonical, load_plan
from workbench.runner import batch, one, perform, read, replay, lease
from workbench.statistics import paired, holm, summarize


@pytest.mark.parametrize("study", list(STUDIES))
def test_round_trip_each_api(tmp_path, monkeypatch, study):
    monkeypatch.setattr("workbench.runner.new_run", lambda prefix: tmp_path)
    index = ["retention", "portfolio", "capital", "queueing", "inventory", "coordination"].index(
        study
    )
    seed = (3101, 3201, 3301, 3401, 3501, 3701)[index]
    payload = one(study, seed, "base")
    rec, meta = replay(tmp_path)
    assert payload["record"]["methods"] == rec["methods"]
    assert meta["exit_code"] == 0
    target = tmp_path / "record.json.gz"
    target.write_bytes(target.read_bytes() + b"x")
    with pytest.raises(ValueError, match="checksum"):
        replay(tmp_path)


def test_empty_and_constant():
    with pytest.raises(ValueError):
        paired([2])
    with pytest.raises(ValueError):
        paired([2, math.nan])
    d = paired([0.0, 0.0, 0.0])
    assert d["ci95"] is None and d["ties"] == 3 and d["p_two_sided"] is None
    assert paired([0.0, 1.0, 2.0])["ci95"] == pytest.approx([-1.484137712, 3.484137712])
    assert paired([-1.0, -1e-9, 0.0, 2.0])["ties"] == 2


def test_ordered_holm_monotonic():
    assert holm({"x": 0.04, "y": 0.01, "z": 0.041, "s": None}) == pytest.approx(
        {"x": 0.12, "y": 0.04, "z": 0.12, "s": None}
    )
    assert holm({"a": None, "b": None}) == {"a": None, "b": None}
    with pytest.raises(ValueError):
        holm({"a": -1})


def test_refuse_old_plan(tmp_path):
    bad = tmp_path / "plan.json"
    bad.write_text("{}", encoding="utf8")
    with pytest.raises(ValueError, match="commitment"):
        load_plan(bad)


@pytest.mark.parametrize("seed", [True, None, 1.0, -1, 2**31])
def test_invalid_seed(seed):
    with pytest.raises(ValueError):
        perform("capital", seed, "base")


def test_invalid_study_scenario():
    with pytest.raises(ValueError):
        perform("missing", 42, "base")
    with pytest.raises(ValueError):
        perform("capital", 42, "stress")


def test_exclusive_lock(tmp_path):
    with lease(tmp_path):
        with pytest.raises(ValueError, match="active"):
            with lease(tmp_path):
                pytest.fail("Multiple writers")
    with lease(tmp_path):
        assert True


def test_resume_interrupted_after_one(tmp_path, monkeypatch):
    from workbench import runner

    store = runner.store_record
    tries = []

    def stop(*args):
        if tries:
            raise KeyboardInterrupt
        tries.append(args[0])
        return store(*args)

    root = tmp_path / "Dữ liệu có dấu"
    seeds = [3104, 3105]
    monkeypatch.setattr(runner, "store_record", stop)
    with pytest.raises(KeyboardInterrupt):
        batch("retention", seeds, root)
    study = root / "retention"
    assert read(study / "progress.json")["state"] == "FAILED"
    good = (tries[0] / "record.json.gz").read_bytes()
    monkeypatch.setattr(runner, "store_record", store)
    batch("retention", seeds, root)
    progress = read(study / "progress.json")
    assert progress["reused"] == 1 and progress["checked"] == 4 and progress["state"] == "VERIFIED"
    assert good == (tries[0] / "record.json.gz").read_bytes()
    assert len((study / "failures.jsonl").read_text().splitlines()) == 1
    with pytest.raises(ValueError, match="Resume"):
        batch("retention", seeds[::-1], root)
    with pytest.raises(ValueError, match="frozen"):
        batch("retention", seeds, root, frozen={"code_hash": "wrong"})
    manifest = tries[0] / "run_manifest.json"
    meta = read(manifest)
    meta["code_hash"] = "0" * 64
    manifest.write_bytes(canonical(meta))
    with pytest.raises(ValueError, match="version"):
        batch("retention", seeds, root)


def test_do_not_pool():
    with pytest.raises(ValueError):
        summarize([dict(seed=1), dict(seed=1)])
    with pytest.raises(ValueError):
        summarize([dict(seed=1, unit="A"), dict(seed=2, unit="B")])
