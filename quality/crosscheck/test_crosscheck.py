"""Independent tests using tiny records and the published, explicitly rejected P03 case."""

from copy import deepcopy
import gzip
from zipfile import ZipFile, ZIP_DEFLATED
import warnings

import numpy as np
import pytest

from .__main__ import main, matches
from . import storage as st
from .review import reason_for_exclusion
from .finance import fixed
from .operations import cashflows, factor_condition
from .storage import canonical, sha


def envelope(record):
    raw = canonical(record)
    compressed = gzip.compress(raw, mtime=0)
    metadata = dict(
        created="2026-12-27T00:00:00+00:00",
        study="pricing",
        scenario="base",
        seed=4601,
        code_hash=st.CODE_ID,
        sha256=sha(raw),
        compressed_sha256=sha(compressed),
        status="VERIFIED",
        timing=dict(solve_s=0.0, audit_s=0.1, peak_mib=2.5),
        versions=dict(numpy="2.2.6", python="3.10.7", scipy="1.15.3"),
        disclaimer=st.NOTICE,
    )
    return compressed, metadata


def read(blob, metadata):
    return st.capsule(
        "pricing", 4601, "base", blob, canonical(metadata) + b"\n", metadata["versions"], st.CODE_ID
    )


@pytest.fixture
def tiny():
    roster = st.METHODS["pricing"]
    return dict(
        seed=4601,
        scenario="base",
        input_hash="1" * 64,
        disclaimer=st.NOTICE,
        n=1000,
        unit="nghìn đồng / 12 tháng",
        decisions={k: [] for k in roster},
        methods={k: dict(score=0.0, violations=0) for k in roster},
    )


def test_no_timestamp_or_compression_in_identity(tiny):
    blob, m = envelope(tiny)
    record, key = read(blob, m)
    assert record == tiny and key == sha(canonical(tiny))
    m["created"] = "2026-12-27T09:12:13+00:00"
    m["timing"]["audit_s"] = 9.0
    other = gzip.compress(canonical(tiny), compresslevel=1, mtime=45)
    m["compressed_sha256"] = sha(other)
    assert other != blob and read(other, m) == (record, key)


@pytest.mark.parametrize(
    "field,value",
    [
        ("code_hash", st.NEW_CODE_ID),
        ("status", "STOPPED"),
        ("seed", True),
        ("seed", 4602),
        ("scenario", "shift"),
        ("created", "no clock"),
        ("study", "deposits"),
        ("disclaimer", ""),
        ("sha256", "0" * 64),
        ("compressed_sha256", "a" * 64),
        ("extra", 0),
    ],
)
def test_bad_manifest(tiny, field, value):
    blob, m = envelope(tiny)
    m[field] = value
    with pytest.raises(ValueError):
        read(blob, m)


@pytest.mark.parametrize(
    "field,value",
    [
        ("unit", "million"),
        ("input_hash", ""),
        ("seed", 1.0),
        ("n", 1000.0),
        ("scenario", "reversal"),
        ("decisions", {}),
        ("methods", {}),
    ],
)
def test_forged_metadata_after_rehash(tiny, field, value):
    tiny[field] = value
    with pytest.raises(ValueError):
        read(*envelope(tiny))


@pytest.mark.parametrize("key,bad", [("score", True), ("violations", True), ("violations", 1)])
def test_policy_impossible(tiny, key, bad):
    tiny["methods"]["candidate"][key] = bad
    with pytest.raises(ValueError):
        read(*envelope(tiny))


def test_zip_missing_crc_and_compression(tiny):
    blob, m = envelope(tiny)
    bad = blob[:-1]
    m["compressed_sha256"] = sha(bad)
    with pytest.raises((ValueError, EOFError, OSError)):
        read(bad, m)
    bad = gzip.compress(b"{}" + b" " * (8 * 1024**2), mtime=0)
    m["compressed_sha256"] = sha(bad)
    with pytest.raises(ValueError):
        read(bad, m)


@pytest.mark.parametrize(
    "flaw", ["valid", "duplicate", "compressed", "missing", "extra", "misplaced"]
)
def test_zip_members(tmp_path, flaw):
    path = tmp_path / "sample.zip"
    plan = {name: [4601] for name in st.METHODS}
    ids = {name: st.CODE_ID for name in st.METHODS}
    items = [
        f"{name}/4601/{case}/{file}"
        for name in st.METHODS
        for case in st.CASES
        for file in st.FILES
    ]
    if flaw == "duplicate":
        items[-1] = items[0]
    elif flaw == "missing":
        items.pop()
    elif flaw == "extra":
        items.append("extra")
    elif flaw == "misplaced":
        items[-1] = "../test"
    with ZipFile(path, "x") as z, warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        for key in items:
            z.writestr(key, b"stub", compress_type=ZIP_DEFLATED if flaw == "compressed" else 0)

    def read_zip():
        with st.open_source(path, plan, ids) as fetch:
            return fetch("pricing", 4601, "base")

    if flaw == "valid":
        assert read_zip() == [b"stub", b"stub"]
    else:
        with pytest.raises(ValueError):
            read_zip()


def test_changed_cluster_inputs(tiny):
    batch = {k: deepcopy(tiny) for k in st.CASES}
    fixed(batch)
    batch["shift"]["decisions"]["candidate"] = [2]
    with pytest.raises(ValueError):
        fixed(batch)


def test_old_p03_case_rejected_without_optimization():
    facts = reason_for_exclusion()
    assert facts["rejected"]
    assert facts["reference"] == pytest.approx(56190.620826, abs=1e-5)
    assert facts["challenger"] == pytest.approx(60248.803525, abs=1e-5)
    assert facts["difference"] == pytest.approx(4058.182699, abs=1e-5)


def test_plan_identity_and_revision_rules(tmp_path, monkeypatch):
    plan = {
        k: list(range(20_000_000 + 100 * i, 20_000_100 + 100 * i)) for i, k in enumerate(st.METHODS)
    }
    altered = deepcopy(plan)
    altered["deposits"] = list(range(22_000_000, 22_000_100))
    path = tmp_path / "plan.json"
    key = tmp_path / "pilots" / "plan-2.sha256"
    key.parent.mkdir()
    monkeypatch.setattr(st, "ROOT", tmp_path)
    monkeypatch.setattr(st, "load_plan", lambda _: plan)

    def commit(data):
        raw = canonical(data)
        path.write_bytes(raw)
        key.write_text(sha(raw), encoding="utf8")
        monkeypatch.setattr(st, "NEW_PLAN_ID", sha(raw))

    commit(altered)
    assert st.replacement(path) == altered
    path.write_bytes(b"{}")
    with pytest.raises(ValueError):
        st.replacement(path)
    for kind in ("pricing", "deposits"):
        bad = deepcopy(altered)
        bad[kind][0] = plan["deposits"][3]
        commit(bad)
        with pytest.raises(ValueError):
            st.replacement(path)


def test_raw_cashflow_on_empty_route():
    start = np.zeros(180, int)
    initial = start.copy()
    initial[0] = 3
    demand = np.zeros((180, 14), int)
    demand[0, 2] = 2
    demand[1, 7] = 2
    # 3 + 3 + 12 idle bundle-days and 2 lost units. Add a paid but empty trip on day 0.
    feedback = [dict(factor=1.0) for _ in range(4)]
    example = initial, 100 * start, start, dict(base=demand)
    actual = cashflows("baseline", [[0, 0, 2]], feedback, example, "base", np.ones((180, 14)))
    assert actual == -(18 + 24 + 25)


def test_censored_multiplier_slope_and_raw_ratio():
    # At zero supply a censored count is uninformative. With no other count
    # the centered penalty places its mode at 1. The naive ratio gives 1/3.
    forecast = np.ones((4, 1))
    counts = np.zeros((4, 1), dtype=int)
    factor_condition("candidate", 1.0, forecast, counts, counts)
    factor_condition("naive", 1 / 3, forecast, counts, counts)
    with pytest.raises(ValueError):
        factor_condition("candidate", 1 / 3, forecast, counts, counts)


def test_incomplete_release_disallowed(tmp_path):
    assert main(["--source", str(tmp_path), "--first-four", "--write"]) == 1
    assert main(["--source", str(tmp_path)]) == 1


def test_strict_snapshot_types():
    assert not matches(True, 1)
    assert not matches(dict(score=1.0), dict(score=1))
    assert not matches(dict(score=2.0), dict(score=1.0))
    assert matches(dict(score=1.0 + 1e-12), dict(score=1.0))
