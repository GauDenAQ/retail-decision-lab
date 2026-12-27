"""Read-only regressions for the v2.4.1 source lock, embedded cases and canonical ZIP."""

import csv
import io
import json
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from tools.offline import build as core
from tools.portable_desk import manifest, SUMS
from . import build, sources


@pytest.fixture(scope="module")
def bundle():
    return build.payload()


@pytest.fixture
def folder():
    with TemporaryDirectory(dir=Path(__file__).parent) as base:
        yield Path(base).resolve()


def test_reproducible_zip_never_overwrites(bundle, folder, monkeypatch):
    # Exercise the normal public builder, including re-reading all sources on a fresh pass.
    target = folder / "Thư mục có dấu" / "Lab-offline-v2.4.1.zip"
    result = build.build(target)
    raw = target.read_bytes()
    assert result["verified"] and result["files"] == 76
    assert result["sha256"] == sha256(raw).hexdigest()
    assert raw == core.archive(bundle)
    with ZipFile(target) as zipfile:
        assert zipfile.testzip() is None
        assert zipfile.namelist() == sorted(bundle)
        for info in zipfile.infolist():
            assert info.date_time == (1980, 1, 1, 0, 0, 0)
            assert info.filename.isascii() and "\\" not in info.filename
            assert not info.extra and not info.comment
            assert zipfile.read(info) == bundle[info.filename]
    # Check the existing archive using the already built payload in the rest of this test.
    monkeypatch.setattr(build, "payload", lambda _: bundle)
    assert build.build(target, check=True) == result
    old = folder / "old.zip"
    damaged = raw + b"extra"
    old.write_bytes(damaged)
    for check in (True, False):
        with pytest.raises(ValueError, match="Noncanonical"):
            build.build(old, check=check)
        assert old.read_bytes() == damaged
    missing = folder / "missing.zip"
    with pytest.raises(FileNotFoundError):
        build.build(missing, check=True)
    assert not missing.exists()


@pytest.mark.parametrize("stem", ["v2.0", "v2.1", "v2.2", "v2.3", "v2.3.0", "v2.4.0"])
def test_old_release_name_is_reserved(stem, folder):
    target = folder / f"Lab-offline-{stem}.zip"
    with pytest.raises(ValueError, match="previous"):
        build.build(target)
    assert not target.exists()


def test_no_writes_to_source_directory_or_other_suffix(bundle, folder, monkeypatch):
    monkeypatch.setattr(build, "payload", lambda _: bundle)
    docs = folder / "docs"
    for target in (docs / "other.zip", folder / "data.js"):
        with pytest.raises(ValueError, match="ZIP target"):
            build.build(target, docs=docs)
        assert not target.exists()


def test_reject_modified_legacy_package(bundle, monkeypatch):
    changed = dict(bundle)
    changed[SUMS] = manifest(changed)
    monkeypatch.setattr(build.prior, "payload", lambda _: changed)
    with pytest.raises(ValueError, match="Previous edition"):
        build.payload()


def test_lock_normalizes_line_endings_but_not_a_changed_byte(folder):
    for key in sources.LOCK:
        source = (core.DOCS.parent / key).read_bytes()
        target = folder / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    reference = sources.read(core.DOCS)
    assert sources.read(folder / "docs") == reference
    for key in sources.LOCK:
        target = folder / key
        old = target.read_bytes()
        target.write_bytes(old + b" ")
        with pytest.raises(ValueError, match="Unexpected source"):
            sources.read(folder / "docs")
        target.write_bytes(old)


def test_paired_decision_table_is_complete_and_uses_unrounded_scores(bundle):
    table = json.loads(bundle["portfolio.json"])
    ledger = json.loads((core.DOCS.parent / "publication/evidence/index.json").read_bytes())
    assert table["notice"] == core.NOTICE and table["summary"] == ledger["summary"]
    csv_rows = list(csv.DictReader(io.StringIO(bundle["portfolio.csv"].decode("utf-8-sig"))))
    scores = {(row["project"], int(row["seed"]), row["method"]): row for row in csv_rows}
    assert len(csv_rows) == len(scores) == 335
    pairs = set()
    for project in ledger["projects"]:
        code = project["project"]
        small = json.loads(bundle[f"portfolio/{code}.json"])
        assert small["project"] == code and small["notice"] == core.NOTICE
        for original, packaged in zip(project["runs"], small["runs"], strict=True):
            assert original["scores"] == packaged["scores"]
            pairs.add((code, original["seed"]))
            for method, value in original["scores"].items():
                row = scores[code, original["seed"], method]
                assert row["notice"] == core.NOTICE
                assert float(row["score"]) == value
                assert int(row["n"]) == project["n"]
                assert row["unit"] == project["unit"] and row["n_unit"] == project["n_unit"]
                assert row["classification"] == project["outcome"]
                assert row["input_sha256"] == original["input_hash"]
                assert row["decision_sha256"] == original["decision_hashes"][method]
                if method == "solve":
                    assert row["solve_minus_method"] == "" and row["role"] == "proposal"
                else:
                    assert float(row["solve_minus_method"]) == original["scores"]["solve"] - value
                    role = "strongest" if method == project["comparator"] else "reference"
                    assert row["role"] == role
    assert len(pairs) == 100


def test_reject_pair_shift_even_if_sources_were_relocked(bundle):
    src = sources.read(core.DOCS)
    for key in ("seed", "input_hash", "decision_hashes", "scores"):
        doc = json.loads(src["publication/evidence/index.json"])
        a, b = doc["projects"][12]["runs"][:2]
        a[key], b[key] = b[key], a[key]
        variant = dict(src, **{"publication/evidence/index.json": json.dumps(doc)})
        with pytest.raises(ValueError, match="Different run"):
            sources.portfolio(variant, bundle)


def test_modified_markup_or_routes_rejected_even_after_manifest_refresh(bundle):
    changes = (
        (b"</title>", b"https://example.invalid</title>"),
        (b"</title>", b"file:///dummy/test</title>"),
        (b"</title>", b"fetch</title>"),
        (b"href=\"classic.html\"", b"href=\"absent.html\""),
        (b"href=\"classic.html\"", b"href=\"../index.html\""),
        (b"</body>", b"<iframe></iframe></body>"),
        (b"</script>", b" </script>"),
    )
    html = bundle["index.html"]
    for old, new in changes:
        assert old in html
        modified = dict(bundle)
        modified["index.html"] = html.replace(old, new)
        modified[SUMS] = manifest(modified)
        with pytest.raises(ValueError):
            build.verify(modified)


def test_swapped_case_file_and_altered_table_are_rejected(bundle):
    variant = dict(bundle)
    variant["portfolio/P09.json"] = variant["portfolio/P13.json"]
    with pytest.raises(ValueError, match="Inconsistent manifest"):
        build.verify(variant)
    variant[SUMS] = manifest(variant)
    with pytest.raises(ValueError, match="Unexpected contents"):
        core.check_zip(core.archive(variant), bundle)


def test_static_local_routes_protocols_and_no_unrestricted_scripts(bundle):
    assert bundle[SUMS] == manifest(bundle)
    assert len(bundle[SUMS].splitlines()) == 75
    for path, raw in bundle.items():
        if not path.endswith(".html"):
            continue
        text = raw.decode("utf8")
        assert text.count("Content-Security-Policy") == 1
        assert all(s in text for s in ("default-src 'none'", "form-action 'none'", core.NOTICE))
        assert not re.search(r'(?i)\b(?:src|href)\s*=\s*["\'](?:/|[a-z]+:(?!image/svg))', text)
        assert not re.search(r"(?i)https?:|ftp:|file:/|github|localhost|www\.|[a-z]:\\", text)
    protocol = bundle["adaptive/protocols.html"].decode()
    for name in sources.PILOTS:
        assert f'id="{name}"' in protocol
    assert "P03" in protocol and "100 hạt" in protocol
    assert "Chép thiết lập" in bundle["adaptive/index.html"].decode()
    assert "Chép liên kết web" not in bundle["adaptive/index.html"].decode()
