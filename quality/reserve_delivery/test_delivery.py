"""Publication tests use artificial portfolios in pytest's temporary directory only."""

from dataclasses import replace
import gzip
import zlib
from io import BytesIO
from zipfile import ZipFile

import pytest

from . import SIZE, Pins, canonical, digest, filename, line, parse
from . import _fixture as demo
from . import archive, records
from .__main__ import main


@pytest.fixture
def sample(tmp_path, monkeypatch):
    # Only the tests allow a tiny panel. Neither CLI accepts a size parameter.
    monkeypatch.setattr(archive, "SIZE", 10)
    monkeypatch.setattr(records, "SIZE", 10)
    folder = tmp_path / "source"
    pins = demo.create(folder, 10)
    return folder, tmp_path / "data.zip", pins


def test_reproduce_and_read_manifest(sample):
    folder, dest, pins = sample
    report = archive.build(folder, dest, pins)
    with ZipFile(dest) as z:
        index = parse(z.read(archive.INDEX))
        assert z.testzip() is None and len(z.namelist()) == 14
        assert ".lease" not in z.namelist()
        assert set(index["entries"]) == set(z.namelist()) - {archive.INDEX}
        for name, meta in index["entries"].items():
            assert meta["sha256"] == digest(z.read(name))
        assert index["entries"][filename(10)]["body_sha256"] == pins.tail_sha256
        assert index["entries"][filename(2)]["previous"] == index["entries"][filename(1)]["body_sha256"]
        assert index["entries"][filename(1)]["previous"] == digest(z.read("manifest.json")[:-1])
    assert report == archive.check(dest, pins, archive_sha256=digest(dest.read_bytes()))
    second = dest.with_name("elsewhere.zip")
    assert report == archive.build(folder, second, pins)
    assert dest.read_bytes() == second.read_bytes()
    assert not any(bad in dest.read_bytes() for bad in (b".lease", b"FREEZE.json", b"my-secret"))
    with pytest.raises(ValueError):
        archive.build(folder, dest, pins)
    with pytest.raises(ValueError):
        archive.check(dest, pins, archive_sha256="9"*64)


@pytest.mark.parametrize("field", ["plan_sha256", "lock_sha256", "tail_sha256", "summary_sha256"])
def test_external_pins(sample, field):
    folder, dest, pins = sample
    with pytest.raises(ValueError):
        archive.build(folder, dest, replace(pins, **{field: "0"*64}))
    assert not dest.exists()


@pytest.mark.parametrize("path", ["FREEZE.json", "HALT.json", ".rdl106-one.part", "records/1001.json.gz",
                                    "records/Thumbs.db", "plan.json", ".lease", "records/.lease"])
def test_no_hidden_files(sample, path):
    folder, dest, pins = sample
    (folder / path).write_bytes(b"my-secret")
    with pytest.raises(ValueError):
        archive.build(folder, dest, pins)
    assert not dest.exists() and not list(dest.parent.glob(".delivery-*"))


def test_no_partial_or_dry(sample):
    folder, dest, pins = sample
    other = folder / "manifest.json"
    other.write_bytes(line(dict(parse(other.read_bytes()), mode="dry")))
    with pytest.raises(ValueError):
        archive.build(folder, dest, pins)
    with pytest.raises(ValueError):
        archive.build(folder, folder / "inside.zip", pins)
    (folder / filename(9)).unlink()
    with pytest.raises(ValueError, match="Thiếu"):
        archive.build(folder, dest, pins)
    assert not dest.exists()


@pytest.mark.parametrize("bad", ["path", "field", "junk", "gzip_name", "ordered", "chain", "dd",
                                 "crc", "oversize", "seed_bool", "json_lf", "event_bool", "economics",
                                 "bad_bound", "stop", "method", "picks", "stream", "unknown_method"])
def test_canonical_rows(sample, bad):
    folder, dest, pins = sample
    path = folder / filename(2)
    blob = path.read_bytes()
    envelope = parse(gzip.decompress(blob))
    body = envelope["body"]
    link = body["previous"]
    if bad == "junk":
        blob += gzip.compress(b"my-secret")
    elif bad == "gzip_name":
        buffer = BytesIO()
        with gzip.GzipFile(filename="my-secret", mode="wb", compresslevel=6, fileobj=buffer, mtime=0) as writer:
            writer.write(line(envelope))
        blob = buffer.getvalue()
    elif bad == "crc":
        blob = blob[:-8] + b"garbage!"
    elif bad == "oversize":
        blob = gzip.compress(b"0"*1_000_001, mtime=0, compresslevel=6)
    elif bad == "json_lf":
        blob = gzip.compress(canonical(envelope), mtime=0, compresslevel=6)
    else:
        if bad == "path":
            body["methods"]["keep"]["diagnostic"]["slack_k"] = "C:/Users/my-secret"
        elif bad == "field":
            body["plans"][0]["debug"] = "/home/my-secret"
        elif bad == "stream":
            body["streams"]["score"] = [42]
        elif bad == "chain":
            body["previous"] = "0"*64
        elif bad == "dd":
            body["calibration"]["03"]["scalar"]["selected"] = "d=0.30"
        elif bad == "ordered":
            body["index"] = 3
        elif bad == "seed_bool":
            body["seed"] = True
        elif bad == "event_bool":
            body["methods"]["scalar"]["event"] = False
        elif bad == "economics":
            body["methods"]["conditional"]["wide"]["base"]["regions_k"][1] += 500
        elif bad == "bad_bound":
            body["plans"][-1]["upper_k"] = -10000.
        elif bad == "stop":
            body["calibration"]["05"]["scalar"]["counts"].append(0)
        elif bad == "method":
            body["selected"]["conditional"] = []
        elif bad == "picks":
            body["plans"][-1]["picks"] = [0, 0]
        elif bad == "unknown_method":
            body["methods"]["debug"] = True
        body["plans_hash"] = digest(canonical(body["plans"]))
        body["selected_hash"] = digest(canonical(body["selected"]))
        blob = demo.compress(body)
    # Reject even if a later link would also fail.
    with pytest.raises((ValueError, zlib.error)):
        records.checkpoint(blob, 2, link)
    path.write_bytes(blob)
    with pytest.raises((ValueError, zlib.error)):
        archive.build(folder, dest, pins)
    assert not dest.exists()


def test_repeat_seed_after_rehash(sample):
    folder, dest, pins = sample
    seeds, m = demo.header(10)
    seeds[4] = seeds[3]
    m["plan_sha256"] = digest(line(seeds))
    (folder / "manifest.json").write_bytes(line(m))
    tail = digest(canonical(m))
    for i, seed in enumerate(seeds, 1):
        b = demo.body(i, seed, tail)
        (folder / filename(i)).write_bytes(demo.compress(b))
        tail = digest(canonical(b))
    with pytest.raises(ValueError, match="dãy hạt"):
        archive.build(folder, dest, replace(pins, plan_sha256=m["plan_sha256"], tail_sha256=tail))
    assert not dest.exists()


@pytest.mark.parametrize("issue", ["unsafe_machine", "extra_file", "wrong_primary", "fake_gate", "csv_change",
                                   "csv_newline", "csv_suffix", "csv_swap", "bad_runtime", "bool_count"])
def test_tables_after_repin(sample, issue):
    folder, dest, pins = sample
    path = folder / "summary.json"
    summary = parse(path.read_bytes())
    table = folder / "scores.csv"
    rows = table.read_bytes().splitlines(keepends=True)
    if issue == "unsafe_machine":
        summary["manifest"]["runtime"]["machine"] = "C:/Users/my-secret"
        (folder / "manifest.json").write_bytes(line(summary["manifest"]))
    if issue == "bad_runtime":
        summary["manifest"]["runtime"]["libraries"]["psutil"] = "my-secret"
    if issue == "extra_file":
        summary["log"] = "my-secret"
    if issue == "wrong_primary":
        summary["primary"]["mean"] += .1
    if issue == "fake_gate":
        summary["gates"]["economic"]["status"] = "PASS"
    if issue == "bool_count":
        summary["primary"]["losses"] = False
    if issue == "csv_change":
        rows[1] = rows[1].replace(b"-3300.", b"-3200.")
    if issue == "csv_newline":
        rows[0] = rows[0].replace(b"\n", b"\r\n")
    if issue == "csv_suffix":
        rows.append(b"my-secret\n")
    if issue == "csv_swap":
        rows[1], rows[2] = rows[2], rows[1]
    table.write_bytes(b"".join(rows))
    path.write_bytes(line(summary))
    with pytest.raises(ValueError):
        archive.build(folder, dest, replace(pins, summary_sha256=digest(line(summary))))
    assert not dest.exists()


@pytest.mark.parametrize("which", ["prefix", "suffix", "comment", "extra", "internal", "checksum"])
def test_no_other_content_in_zip(sample, which):
    folder, dest, pins = sample
    archive.build(folder, dest, pins)
    bad = dest.with_name("changed.zip")
    if which in ("prefix", "suffix"):
        data = dest.read_bytes()
        bad.write_bytes(data + b"my-secret" if which == "suffix" else b"my-secret" + data)
    else:
        with ZipFile(dest) as source, ZipFile(bad, "w") as copy:
            for item in source.infolist():
                blob = source.read(item)
                if which == "checksum" and item.filename == archive.INDEX:
                    blob = line(dict(parse(blob), n=9))
                if which == "internal" and item.filename == "manifest.json":
                    item.comment = b"my-secret"
                copy.writestr(item, blob)
            if which == "extra":
                copy.writestr("FREEZE.json", b"my-secret")
            if which == "comment":
                copy.comment = b"my-secret"
    with pytest.raises(ValueError):
        archive.check(bad, pins)


def test_cli_error_is_sanitized(sample, capsys):
    folder, dest, pins = sample
    with pytest.raises(ValueError):
        Pins("a"*63, pins.lock_sha256, pins.tail_sha256, pins.summary_sha256)
    assert main(["build", "--folder", str(folder/"my-secret"), "--out", str(dest),
                 *demo.arguments(pins)]) == 1
    got = capsys.readouterr().err
    assert "my-secret" not in got and "FileNotFoundError" in got


@pytest.mark.parametrize(("events", "variation", "expected"), [
    (38, True, "PASS"), (39, True, "NOT_OPENED"), (0, False, "ZERO_VARIANCE"),
])
def test_gate_edges(events, variation, expected):
    from . import ARMS
    from .scores import aggregate

    same = dict(base=0., shift=0., reversal=0., event=0, fallback=0, avg_shortfall_k=0.)
    rows = []
    for i in range(SIZE):
        delta = 1. + (i % 2 if variation else 0)
        row = dict.fromkeys(ARMS, same)
        row["conditional"] = dict(same, event=int(i < events), shift=delta)
        rows.append(row)
    gates = aggregate(rows, dict(n=SIZE), "7"*64)["gates"]
    assert gates["economic"]["status"] == expected
    assert gates["passed"] == (expected == "PASS")


def test_full_count_explicit(tmp_path):
    """Exercise the production limits, with no data from an experimental run."""
    folder, dest = tmp_path / "artificial", tmp_path / "fixture.zip"
    pins = demo.create(folder, SIZE)
    report = archive.build(folder, dest, pins)
    assert archive.check(dest, pins) == report
    assert report["n"] == 1000 and report["csv_rows"] == 15000 and report["files"] == 1004
