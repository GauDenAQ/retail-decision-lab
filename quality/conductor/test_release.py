"""A real 3,000-member ZIP, five fake policies and 500 invented clusters."""

from contextlib import ExitStack
from zipfile import ZipFile

import pytest

from workbench import pilots as p

from .conftest import alter, edit_json, rewrite


def test_complete_synthetic_release(archive):
    report = p.read(archive.public / "summary.json")
    assert report["rows"] == 8700
    assert report["archive_sha256"] == p.digest(archive.archive.read_bytes())
    with ZipFile(archive.archive) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 3000
    before = [(m.solved, m.audited) for m in archive.fake.values()]
    p.verify(archive.public, None)
    p.verify(archive.public, archive.archive, resolve=True)
    for (old_s, old_a), m in zip(before, archive.fake.values(), strict=True):
        assert m.solved - old_s == 300
        assert m.audited - old_a >= 300


def test_mixed_package_versions_and_untrusted_index(archive, tmp_path):
    with ExitStack() as entered:
        changed = archive.source / "pricing"
        entered.enter_context(
            edit_json(changed / "spec.json", lambda spec: spec["versions"].update(numpy="0.legacy"))
        )
        entered.enter_context(
            edit_json(
                archive.loc() / "manifest.json", lambda meta: meta["timing"].update(solve_s=2e6)
            )
        )
        entered.enter_context(edit_json(changed / "index.json", lambda index: index.pop()))
        with pytest.raises(ValueError):
            archive.publish(tmp_path)
        assert not (tmp_path / "decisions.zip").exists()


@pytest.mark.parametrize("which", ["versions", "index", "metadata"])
def test_publication_input_agreement(archive, tmp_path, which):
    folder = archive.source / "pricing"
    path, edit = {
        "versions": (folder / "spec.json", lambda row: row["versions"].update(scipy="0.legacy")),
        "index": (folder / "index.json", lambda index: index.reverse()),
        "metadata": (
            archive.loc() / "manifest.json",
            lambda m: m["timing"].update(audit_s=999_999.0),
        ),
    }[which]
    with edit_json(path, edit), pytest.raises(ValueError):
        archive.publish(tmp_path)
    assert not (tmp_path / "decisions.zip").exists()


@pytest.mark.parametrize("key", ["observations_sha256", "rows", "archive_sha256"])
def test_incomplete_table_header(archive, key):
    with (
        edit_json(archive.public / "summary.json", lambda d: d.pop(key)),
        pytest.raises(ValueError),
    ):
        p.verify(archive.public, None)


def test_snapshot_seed_table_during_packaging(archive, tmp_path, monkeypatch):
    before = archive.plan.read_bytes()
    render = p.render

    def switch(*args, **kwargs):
        output = render(*args, **kwargs)
        archive.plan.write_bytes(b"{}\n")
        return output

    monkeypatch.setattr(p, "render", switch)
    with alter(archive.plan, lambda b: b):
        try:
            archive.publish(tmp_path)
        except ValueError:
            assert not (tmp_path / "decisions.zip").exists()
        else:
            assert (tmp_path / "output" / "pilot-plan.json").read_bytes() == before


def test_post_replay_code_check(archive, monkeypatch):
    original = p.render
    policy = archive.base / "pilots" / "pricing" / "api.py"

    def change(*args, **kwargs):
        output = original(*args, **kwargs)
        policy.write_bytes(b"# changed during verification")
        return output

    monkeypatch.setattr(p, "render", change)
    with alter(policy, lambda b: b), pytest.raises(ValueError):
        p.verify(archive.public, archive.archive, resolve=True)


def test_wrong_version_claim_even_with_archive(archive):
    with edit_json(
        archive.public / "summary.json", lambda d: d["versions"].update(scipy="98.0.99")
    ):
        with pytest.raises(ValueError):
            p.verify(archive.public, archive.archive)


@pytest.mark.parametrize("field,bad", [("n", -1), ("unit", "")])
def test_malformed_study_metadata(archive, field, bad):
    with edit_json(
        archive.public / "summary.json", lambda d: d["studies"]["pricing"].update({field: bad})
    ):
        with pytest.raises(ValueError):
            p.verify(archive.public, None)


@pytest.mark.parametrize(
    "field,bad", [("peak_mib", -10), ("solve_s", True), ("audit_s", "0.1"), ("extra", 1)]
)
def test_malformed_study_timing(archive, field, bad):
    with edit_json(
        archive.public / "summary.json",
        lambda d: d["studies"]["pricing"]["timing"].update({field: bad}),
    ):
        with pytest.raises(ValueError):
            p.verify(archive.public, None)


def test_concurrent_plan_change_before_load(archive, tmp_path):
    with alter(archive.plan, lambda _: b"{}\n"), pytest.raises(ValueError):
        archive.publish(tmp_path)
    assert not (tmp_path / "decisions.zip").exists()


def test_swapped_seed_in_csv_with_updated_digest(archive):
    path = archive.public / "observations.csv"
    first, second = map(lambda s: str(s).encode(), archive.seeds["pricing"][:2])

    def swap(raw):
        return raw.replace(first, b"other").replace(second, first).replace(b"other", second)

    with alter(path, swap):
        checksum = p.digest(path.read_bytes())
        with edit_json(
            archive.public / "summary.json", lambda d: d.update(observations_sha256=checksum)
        ):
            with pytest.raises(ValueError):
                p.verify(archive.public, None)


@pytest.mark.parametrize(
    "flaw", ["missing", "unexpected", "misplaced", "garbled", "digest", "duplicate", "deflated"]
)
def test_strict_zip_members_after_rehash(archive, tmp_path, flaw):
    path = tmp_path / "wrong.zip"

    def modify(files):
        old = f"pricing/{archive.seeds['pricing'][0]}/base/manifest.json"
        if flaw == "missing":
            files.pop(old)
        if flaw == "unexpected":
            files["extra.txt"] = b"unexpected"
        if flaw == "misplaced":
            files[old] = files[old.replace("base", "shift")]
        if flaw == "garbled":
            files[old.replace("manifest.json", "record.json.gz")] += b"extra"

    rewrite(
        archive.archive, path, modify, duplicate=(flaw == "duplicate"), deflate=(flaw == "deflated")
    )
    digest = p.digest(path.read_bytes())
    checksum = digest if flaw != "digest" else "1" * 64
    with edit_json(archive.public / "summary.json", lambda d: d.update(archive_sha256=checksum)):
        with pytest.raises(ValueError):
            p.verify(archive.public, path)


def test_publish_stops_on_incomplete_progress(archive, tmp_path):
    path = archive.source / "shifts" / "progress.json"
    with edit_json(path, lambda row: row.update(state="STOPPED", checked=299)):
        with pytest.raises(ValueError):
            archive.publish(tmp_path)
    assert not (tmp_path / "decisions.zip").exists()


def test_resolve_needs_archive(archive):
    with pytest.raises(ValueError):
        p.verify(archive.public, None, resolve=True)


def test_incomplete_zip_never_finalized(archive, tmp_path, monkeypatch):
    original = p.archive_entry
    calls = 0

    def stop(*a, **kw):
        nonlocal calls
        calls += 1
        if calls == 4:
            raise OSError("simulated interruption during archive write")
        return original(*a, **kw)

    monkeypatch.setattr(p, "archive_entry", stop)
    with pytest.raises(OSError):
        archive.publish(tmp_path)
    assert not (tmp_path / "decisions.zip").exists()
    assert not (tmp_path / "output" / "summary.json").exists()
