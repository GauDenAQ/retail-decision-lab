"""Negative controls for the secondary run. Never normalize solver or ledger data."""

from hashlib import sha256
from math import inf, nan, nextafter
from zipfile import ZipFile

import pytest
from dispatch.market import canonical
from . import compare as mod


def pair(x, *, upstream="P03", field="value", amount=17, score=9.0):
    row = dict(group=0, months=3, bp=10)
    raw = canonical({"choices": [{**row, "cost": x, "value": 9.0}]})
    policy = dict(rows=[row], objective=score, bound=9.0, gap=0.0, status="OPTIMAL")
    token = sha256(raw).hexdigest()
    record = dict(
        original={"budget": amount},
        source={
            "offers": [{"source": upstream, field: x}],
            "upstream": {"P03": {"input_sha256": token, "policy": policy}},
        },
    )
    return record, raw


def test_two_validated_fingerprints():
    old, a = pair(1.0)
    new, b = pair(nextafter(1.0, 2.0))
    diff = mod.Difference()
    before = canonical([old, new])
    diff.compare_books(old, new, a, b)
    assert diff.count == {
        "p03_raw_hash": 1,
        "p03.choices[].cost": 1,
        "book.source.offers[].value": 1,
    }
    assert canonical([old, new]) == before
    for old_raw, new_raw in ((b, b), (a, a), (b, a), (a, b + b" ")):
        with pytest.raises(ValueError, match="input digest"):
            diff.compare_books(old, new, old_raw, new_raw)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(upstream="P02"),
        dict(upstream="P04"),
        dict(field="gain"),
        dict(field="minutes"),
        dict(field="budget"),
    ],
)
def test_drift_restricted(kwargs):
    old, a = pair(1.0, **kwargs)
    new, b = pair(nextafter(1.0, 2.0), **kwargs)
    with pytest.raises(ValueError):
        mod.Difference().compare_books(old, new, a, b)


@pytest.mark.parametrize(
    "change",
    [
        dict(amount=18),
        dict(amount=17.0),
        dict(score=9.000000000000002),
    ],
)
def test_other_values_strict(change):
    old, a = pair(1.0)
    new, b = pair(1.0, **change)
    with pytest.raises(ValueError):
        mod.Difference().compare_books(old, new, a, b)


@pytest.mark.parametrize(
    "x,y",
    [
        (1, True),
        (0.0, -0.0),
        (1.0, 1.0 + 2 * mod.LIMIT),
        (inf, inf),
        (nan, nan),
        ([], [1]),
        ({"a": 1}, {}),
    ],
)
def test_raw_tolerance_limits(x, y):
    with pytest.raises(ValueError):
        mod.Difference().compare(x, y, "p03.choices[].cost")


def test_controlled_archive(tmp_path):
    path = tmp_path / "sample.zip"
    with ZipFile(path, "x") as z:
        z.writestr("42.json", b"xyz")
    with pytest.raises(ValueError, match="digest"):
        mod.container(path, [42], size_mb=1, checksum="0" * 64)
    with pytest.raises(ValueError, match="entries"):
        mod.container(path, [43], size_mb=1)
    with mod.container(path, [42], size_mb=1) as z:
        with pytest.raises(ValueError, match="size"):
            mod.retrieve(z, 42, 2)
        assert mod.retrieve(z, 42, 3) == b"xyz"
