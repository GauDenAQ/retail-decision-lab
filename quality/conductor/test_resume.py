"""Interrupted batch recovery, exact replay, model drift and run identities."""

from copy import deepcopy
import gzip
import json

import pytest

from workbench import pilots as p

from .conftest import alter, commitment, edit_json, pack


@pytest.mark.parametrize(
    "case", ["duplicate", "drop", "bool", "different_commitment", "old", "first", "wrong_name"]
)
def test_reject_wrong_seed_table(lab, case):
    plan = deepcopy(lab.seeds)
    assert p.load_seeds(lab.plan) == plan
    seed = plan["pricing"]
    if case == "drop":
        seed.pop()
    elif case == "duplicate":
        seed[0] = plan["refill"][0]
    elif case == "bool":
        seed[0] = True
    elif case == "old":
        seed[0] = 12_000_000
    elif case == "first":
        seed[0] = 11_000_500
    elif case == "wrong_name":
        plan["other"] = plan.pop("refill")
    if case == "different_commitment":
        lab.plan.write_bytes(b"{}")
    else:
        commitment(lab.plan, plan, lab.base / "pilots/plan.sha256")
    with pytest.raises(ValueError):
        p.load_seeds(lab.plan)


@pytest.mark.parametrize(
    "file",
    [
        "workbench/pilots.py",
        "quality/adaptive/reference.py",
        "quality/adaptive/verify.py",
        "pilots/CONTRACT.md",
        "pilots/reserves/api.py",
        "pilots/refill/PROTOCOL.md",
        "requirements.lock",
        "projects/P02/market.py",
        "configs/config.json",
        "src/retail_lab/world.py",
        "studies/capital/model.py",
    ],
)
def test_content_lock(lab, file):
    path = lab.base / file
    with alter(path, lambda raw: raw.replace(b"\n", b"\r\n")):
        assert p.identity() == lab.frozen
    with alter(path, lambda raw: raw + b"changed"):
        with pytest.raises(ValueError):
            p.batch(lab.source, "pricing", [4601], lab.frozen)
        assert not lab.source.exists()


def batch(lab, seeds=None):
    p.batch(lab.source, "pricing", seeds if seeds is not None else [4601, 4602], lab.frozen)


def progress(lab):
    return p.read(lab.source / "pricing" / "progress.json")


def test_restart_uses_and_resolves_the_saved_pair(lab, monkeypatch):
    fake = lab.fake["pricing"]
    run = fake.run

    def interrupt(seed, case):
        if case == "shift":
            raise KeyboardInterrupt("forced")
        return run(seed, case)

    with monkeypatch.context() as m:
        m.setattr(fake, "run", interrupt)
        with pytest.raises(KeyboardInterrupt):
            batch(lab)
    state = progress(lab)
    assert state["checked"] == 1 and state["state"] == "STOPPED"
    assert json.loads((lab.source / "pricing" / "failures.jsonl").read_bytes()) == state
    assert not (lab.source / "pricing" / "index.json").exists()
    saved = (lab.loc(seed=4601) / "manifest.json").read_bytes()
    batch(lab)
    state = progress(lab)
    assert state["reused"] == 1 and state["checked"] == 6 and state["state"] == "VERIFIED"
    assert fake.solved == 7 and fake.audited >= 7
    assert (lab.loc(seed=4601) / "manifest.json").read_bytes() == saved
    batch(lab)
    assert progress(lab)["reused"] == 6 and fake.solved == 13


def test_interrupted_before_manifest_replaces_incomplete_case(lab, monkeypatch):
    real = p.put

    def stop(path, value):
        if path.name == "manifest.json":
            raise OSError("simulated incomplete pair")
        real(path, value)

    with monkeypatch.context() as m:
        m.setattr(p, "put", stop)
        with pytest.raises(OSError):
            batch(lab)
    folder = lab.loc(seed=4601)
    assert not (folder / "manifest.json").exists()
    assert progress(lab)["state"] == "STOPPED"
    batch(lab)
    assert progress(lab)["reused"] == 0 and progress(lab)["checked"] == 6


def test_mixed_seeds_and_versions_refused_before_reuse(lab):
    batch(lab)
    before = progress(lab)
    with pytest.raises(ValueError):
        batch(lab, [4602, 4601])
    with edit_json(lab.source / "pricing" / "spec.json", lambda s: s["versions"].update(numpy="0")):
        with pytest.raises(ValueError):
            batch(lab)
    assert before == progress(lab)


def test_changes_after_solver_call_abort_batch(lab, monkeypatch):
    step = p.step

    def touch(*a, **kw):
        result = step(*a, **kw)
        (lab.base / "pilots/refill/api.py").write_bytes(b"# changed")
        return result

    monkeypatch.setattr(p, "step", touch)
    with pytest.raises(ValueError):
        batch(lab)
    assert progress(lab)["state"] == "STOPPED"


def test_one_writer_only(lab):
    with p.lease(lab.source / "pricing"), pytest.raises(ValueError):
        batch(lab)
    batch(lab)
    assert progress(lab)["state"] == "VERIFIED"


@pytest.mark.parametrize("field", ["version", "timing"])
def test_reuse_preserves_verified_measurements(lab, field):
    batch(lab)
    path = lab.loc(seed=4601) / "manifest.json"
    edit = (
        (lambda m: m["versions"].update(scipy="97.93.11"))
        if field == "version"
        else (lambda m: m["timing"].update(audit_s=2e6))
    )
    with edit_json(path, edit), pytest.raises(ValueError):
        batch(lab)


@pytest.mark.parametrize("item", ["decision", "score"])
def test_recomputed_hashes_still_require_exact_resolve(lab, item):
    batch(lab)
    folder = lab.loc(seed=4601)
    path = folder / "record.json.gz"
    meta = folder / "manifest.json"
    data = json.loads(gzip.decompress(path.read_bytes()))
    if item == "decision":
        data["decisions"]["candidate"][0] += 1
    else:
        data["methods"]["candidate"]["score"] += 1
    blob, raw = pack(data, p.read(meta))
    path.write_bytes(blob)
    meta.write_bytes(raw)
    # Fake audit only checks bounds. A feasible-looking record, including
    # recalculated digests, must never be reused without calling the solver.
    assert lab.fake["pricing"].audit(data) == []
    with pytest.raises(ValueError):
        batch(lab)
    assert progress(lab)["state"] == "STOPPED"
