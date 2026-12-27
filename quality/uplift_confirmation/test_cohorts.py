"""Only the two documented historical cohorts may receive the extra review."""

from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from . import cohorts
from .inputs import read
from .panel import build, signature


@pytest.fixture(scope="module")
def data():
    return read()[0]


@pytest.mark.parametrize("key", list(cohorts.SPECIAL))
def test_two_original_cohorts_checked_against_archive(data, key):
    seed, period = key
    idx, n, exact, ubuntu = cohorts.SPECIAL[key]
    assert exact != ubuntu and data[idx]["seed"] == seed
    panel, _ = build(seed, period)
    assert panel.n == n
    assert cohorts.check(panel, data[idx], period, verbose=True) == exact
    assert signature(panel.raw) == panel.digest


@pytest.fixture
def original():
    return cohorts.reference((4078390027, 0))


def test_exception_requires_registered_bytes_and_linux(data, original, monkeypatch):
    key = 4078390027, 0
    idx, n, exact, _ = cohorts.SPECIAL[key]
    raw = deepcopy(original)
    raw["level"][0] = np.nextafter(raw["level"][0], 1.0)
    local = SimpleNamespace(n=n, raw=raw, digest=signature(raw))
    monkeypatch.setattr(cohorts, "sys", SimpleNamespace(platform="linux"))
    with pytest.raises(ValueError, match="unknown signature"):
        cohorts.check(local, data[idx], 0)
    # Simulate a registered one-cell contrast in memory. Never add it to the live table.
    monkeypatch.setitem(cohorts.SPECIAL, key, (idx, n, exact, local.digest))
    assert cohorts.check(local, data[idx], 0) == exact
    assert signature(raw) == local.digest != exact
    monkeypatch.setattr(cohorts, "sys", SimpleNamespace(platform="win32"))
    with pytest.raises(ValueError, match="unknown signature"):
        cohorts.check(local, data[idx], 0)


@pytest.mark.parametrize(
    "name",
    [
        "spend",
        "uid",
        "recent",
        "segment",
        "consent",
        "day",
        "digital",
        "level",
        "decline",
        "two",
        "stratum",
    ],
)
def test_scope_and_discrete_values(original, name):
    raw = deepcopy(original)
    if name == "two":
        raw["level"][0] = np.nextafter(raw["level"][0], 1.0)
        raw["decline"][1] = np.nextafter(raw["decline"][1], 0.0)
    elif name == "stratum":
        original["digital"][0] = 0.5
        raw["digital"][0] = np.nextafter(0.5, 0.0)
    elif name == "day":
        raw["day"] = raw["day"] + 1
    elif name == "digital":
        raw[name][np.flatnonzero(np.isnan(raw[name]))[0]] = 0.5
    elif name in ("level", "decline"):
        raw[name][1] += 1e-13
    elif name == "spend":
        raw[name][0] = np.nextafter(raw[name][0], 0.0)
    elif name == "consent":
        raw[name][0] = not raw[name][0]
    else:
        raw[name][0] += 1
    with pytest.raises(ValueError):
        cohorts.compare(raw, original)


def test_other_seed_never_receives_a_tolerance(data):
    row = data[3]
    panel, _ = build(row["seed"], 0)
    panel.raw["level"][1] = np.nextafter(panel.raw["level"][1], 0.0)
    panel.digest = signature(panel.raw)
    with pytest.raises(ValueError, match="Inputs.train"):
        cohorts.check(panel, row, 0)
