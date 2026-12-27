"""Check the published tables and fail closed on missing or changed artifacts."""

from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import gzip
import json
import pytest

import lab  # noqa: F401
from workbench import publication as pack
from workbench.registry import ROOT, canonical, digest
from workbench.runner import store_record, read


def test_regenerate_tables_and_report():
    pack.verify()


def test_archived_decision_must_match_ledger(tmp_path):
    seed = 5513
    code = "a" * 64
    row, meta = store_record(tmp_path, "retention", seed, "shift", code)
    raw = (tmp_path / "record.json.gz").read_bytes()

    def check(m, b):
        return pack.check_record("retention", seed, "shift", code, canonical(m), b, True)

    assert check(meta, raw) == (row, meta)
    with pytest.raises(ValueError):
        check(meta, raw + b"corrupt")
    for key, value in [
        ("seed", seed + 1),
        ("study", "capital"),
        ("status", "FAILED"),
        ("record_hash", "0" * 64),
    ]:
        with pytest.raises(ValueError):
            check(dict(meta, **{key: value}), raw)
    obj = json.loads(gzip.decompress(raw))
    obj["record"]["methods"]["candidate"]["score"] += 100
    raw2 = canonical(obj)
    blob2 = gzip.compress(raw2)
    with pytest.raises(ValueError, match="Audit rejected"):
        check(dict(meta, record_hash=digest(raw2), file_hash=digest(blob2)), blob2)


def test_untrusted_archive_is_never_extracted():
    with ZipFile(BytesIO(), "w") as z:
        z.writestr("b", b"123")
        z.writestr("c", b"123", compress_type=ZIP_DEFLATED)
        assert pack.take(z, "b", 3) == b"123"
        for key, limit in [("b", 2), ("c", 3)]:
            with pytest.raises(ValueError):
                pack.take(z, key, limit)


def test_decline_changed_archive(tmp_path):
    p = tmp_path / "empty.zip"
    p.write_bytes(b"")
    with pytest.raises(ValueError, match="Archive checksum mismatch"):
        pack.verify(p)


def test_reject_inconsistent_deltas():
    content = (ROOT / "evidence/paired.csv").read_bytes()
    first = pack.parse_csv(content)[0]
    with pytest.raises(ValueError, match="Incorrect difference"):
        pack.parse_csv(pack.tabulate([dict(first, delta=first["delta"] + 10)]))


def test_only_replaced_study_sources_differ():
    versions = read(ROOT / "evidence/freeze.json")
    original = read(ROOT / "evidence/round1/freeze.json")
    assert versions.keys() == original.keys()
    assert {name for name in versions if versions[name] != original[name]} == {"coordination"}
    old = original["coordination"]["sources"]
    new = versions["coordination"]["sources"]
    assert set(old) == set(new)
    assert {k for k in old if old[k] != new[k]} == {"studies/coordination/solver.py"}
    assert read(ROOT / "evidence/round1/failure.json")["state"] == "FAILED"
