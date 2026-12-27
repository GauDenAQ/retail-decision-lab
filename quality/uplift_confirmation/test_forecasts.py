"""A portable result may differ in last bits. Integer benefits and actions may not."""

from copy import deepcopy

import numpy as np
import pytest

from . import decision, forecasts
from .inputs import need, read
from .panel import build, signature


@pytest.fixture(scope="module")
def confirmation():
    return read()[0]


def test_all_target_witnesses_and_actions(confirmation):
    """A full panel check, in addition to the three existing full-pipeline replays."""
    trials = 0
    for r in confirmation:
        x, _ = build(r["seed"], 2)
        actions, _, _ = decision.decide(x, r["fit"], r["fit"]["selected"], r)
        assert set(actions) == set(r["actions"])
        trials += x.n
    assert trials == forecasts.ROWS


def test_original_archive_rejects_replacement():
    blob = forecasts.FILE.read_bytes()
    for changed in (blob[:-1], blob + b"X", blob[:-1] + bytes([blob[-1] ^ 1])):
        with pytest.raises(ValueError, match="Forecasts"):
            forecasts.unpack(changed)


def test_one_ulp_is_observable_and_forbidden_in_exact_mode(confirmation):
    record = confirmation[0]
    x, _ = build(record["seed"], 2)
    witness = forecasts.original(x, record)
    assert signature(witness) == record["forecasts_sha256"]
    assert forecasts.compare(x, record, witness, strict=True) == (True, 0, 0.0)
    local = deepcopy(witness)
    local["T"][0, 1] = np.nextafter(local["T"][0, 1], 1.0)
    match, n, error = forecasts.compare(x, record, local, strict=False)
    assert not match and n == 1 and 0 < error <= np.finfo(float).eps
    with pytest.raises(ValueError, match="exact Windows"):
        forecasts.compare(x, record, local, strict=True)


def test_platform_gate_and_exact_commitment(confirmation, monkeypatch):
    r = confirmation[49]
    x, _ = build(r["seed"], 2)
    fields = deepcopy(forecasts.original(x, r))
    fields["nuisance"][4, 1] = np.nextafter(fields["nuisance"][4, 1], 0.0)
    monkeypatch.setattr(forecasts, "sys", type("Platform", (), {"platform": "linux"}))
    assert forecasts.check(x, r, fields)[1] == 1
    with pytest.raises(ValueError, match="Forecasts identity"):
        forecasts.check(x, dict(r, forecasts_sha256=signature(fields)), fields)
    monkeypatch.setattr(forecasts, "sys", type("Platform", (), {"platform": "win32"}))
    with pytest.raises(ValueError, match="exact Windows"):
        forecasts.check(x, r, fields)


@pytest.mark.parametrize("name", forecasts.NAMES)
def test_one_row_exceeds_allowed_error(confirmation, name):
    r = confirmation[99]
    x, _ = build(r["seed"], 2)
    local = deepcopy(forecasts.original(x, r))
    local[name][12, 0] += 1e-13
    with pytest.raises(ValueError, match="exceeds"):
        forecasts.compare(x, r, local, strict=False)


@pytest.mark.parametrize(
    "kind,match",
    [("money", "rounded gains"), ("rank", "risk ordering"), ("bin", "calibration bin")],
)
def test_small_but_decisive_errors_are_rejected(confirmation, monkeypatch, kind, match):
    r = confirmation[0]
    x, _ = build(r["seed"], 2)
    # Bring a test-only input to a discontinuity. Do not rely on real panel rows being marginal.
    ref = deepcopy(forecasts.original(x, r))
    if kind == "money":
        x.margin[0] = 128.0
        ref["T"][0, 0] = 0.25
        ref["T"][0, 1] = 0.25 + 0.5 / 128000.0
    if kind == "rank":
        ref["T"][:2, 0] = 0.5
    if kind == "bin":
        ref["T"][0, 1] = 0.2
    local = deepcopy(ref)
    if kind == "money":
        ref["T"][0, 1] -= 5e-16
        local["T"][0, 1] += 5e-16
    if kind == "rank":
        local["T"][0, 0] = np.nextafter(0.5, 1.0)
    if kind == "bin":
        local["T"][0, 1] = np.nextafter(0.2, 0.0)
    monkeypatch.setattr(forecasts, "original", lambda *_: ref)
    need(
        np.all(np.abs(local["T"] - ref["T"]) <= forecasts.bounds(x, r["fit"])["T"]), "Test fixture"
    )
    with pytest.raises(ValueError, match=match):
        forecasts.compare(x, r, local, strict=False)
