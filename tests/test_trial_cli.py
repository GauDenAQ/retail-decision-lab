import json
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pytest

from tools import trial
from quality.portability import values
from research.trial_revision.drift import validate_draw


NAME = "20261227T065459Z_run_b5a6937f"


def stdout(name=NAME):
    return trial.NOTICE + "\nruns/" + name + "\nP12 summary\n"


@pytest.mark.parametrize("value", [-1, 2**31, 4.0, True, None])
def test_bad_seed(value):
    with pytest.raises(ValueError):
        trial.run("small", value)


@pytest.mark.parametrize(
    "output",
    [
        stdout("../" + NAME),
        stdout(NAME + "_extra"),
        stdout(NAME.replace("run", "verify")),
        stdout() + "duplicate\n",
        stdout().replace("P12", "P11"),
        "no run",
    ],
)
def test_unexpected_path(output):
    with pytest.raises(ValueError):
        trial.locate(output)


def test_receipt_separate_and_not_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "ROOT", tmp_path)
    folder = tmp_path / "runs" / NAME / "P12"
    folder.mkdir(parents=True)
    manifest = dict(
        profile="small",
        run_id=NAME,
        command=["python", "lab.py", "run", "P12", "--profile", "small", "--seed", "42"],
    )
    record = folder / "run_manifest.json"
    record.write_text(json.dumps(manifest))

    def simulated(*args, **kwargs):
        assert kwargs["check"] and kwargs["cwd"] == tmp_path
        return SimpleNamespace(stdout=stdout())

    monkeypatch.setattr(trial.subprocess, "run", simulated)
    verified = dict(verified=True, seed=42)
    monkeypatch.setattr(trial, "run_folder", lambda _: verified)
    receipt = tmp_path / trial.run("small", 42)["receipt"]
    assert receipt.parent == folder.parent
    assert json.loads(receipt.read_bytes())["verified"] is True

    assert json.loads(record.read_bytes()) == manifest
    with pytest.raises(FileExistsError):
        trial.run("small", 42)
    for profile, seed in [("standard", 42), ("small", 43)]:
        with pytest.raises(ValueError):
            trial.run(profile, seed)
    verified["verified"] = False
    with pytest.raises(ValueError):
        trial.run("small", 42)


def test_portable_mode_accepts_small_drift_and_reports_both_digests():
    seed = int(next(iter(values.reference()["noise"])))
    x = values.noise(seed)
    ref = values.reference()["noise"][str(seed)]["raw"]

    def digest():
        return sha256(x.astype("<f8").tobytes()).hexdigest()

    x.flat[0] = np.nextafter(x.flat[0], np.inf)
    raw = digest()
    assert raw != ref
    with pytest.raises(ValueError):
        validate_draw(seed, x, raw, ref)
    changed = []
    validate_draw(seed, x, raw, ref, changed)
    assert changed == [dict(seed=seed, local=raw, reference=ref)]
    with pytest.raises(ValueError):
        validate_draw(seed, x, raw, "0" * 64, [])
    x.flat[2] += 1e-6
    with pytest.raises(ValueError):
        validate_draw(seed, x, digest(), ref, [])
