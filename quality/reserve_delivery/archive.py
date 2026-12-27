"""Build a deterministic local ZIP and reopen it, without extracting a member."""

from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from . import ARMS, DELIVERY, NOTICE, SIZE, InvalidDelivery, Pins, canonical, digest, filename, line, need, valid_hash
from . import records, scores

INDEX = "DELIVERY.json"
TEXT = ("manifest.json", "scores.csv", "summary.json")
BOUNDS = {"manifest.json": 16_384, "scores.csv": 48_000_000, "summary.json": 512_000,
          INDEX: 1_000_000}
MAX_GZIP = 1_005_000
MAX_ARCHIVE = SIZE*MAX_GZIP + sum(BOUNDS.values()) + 1_000_000


def safe_type(path, folder=False):
    s = path.lstat()
    reparse = getattr(s, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    normal = stat.S_ISDIR(s.st_mode) if folder else stat.S_ISREG(s.st_mode)
    need(normal and not reparse, "Cần thư mục hoặc tệp thường, không nhận liên kết")
    return s


def local(path, maximum):
    before = safe_type(path)
    need(0 < before.st_size <= maximum, "Tệp rỗng hoặc vượt hạn mức")
    with path.open("rb") as f:
        need(os.path.samestat(before, os.fstat(f.fileno())), "Đầu vào đã đổi")
        data = f.read(maximum + 1)
    need(len(data) == before.st_size, "Kích thước nguồn đã đổi")
    return data


def layout(folder):
    safe_type(folder, True)
    top = {p.name for p in folder.iterdir()}
    expected = {*TEXT, "records"}
    need(top == expected or top == expected | {".lease"}, "Nguồn có tệp thừa, thiếu hoặc dấu dừng")
    if ".lease" in top:
        need(local(folder / ".lease", 1) == b"1", "Dấu giữ chỗ lạ")
    safe_type(folder / "records", True)
    actual = {p.name for p in (folder / "records").iterdir()}
    need(actual == {f"{i:04d}.json.gz" for i in range(1, SIZE+1)}, "Thiếu hoặc thừa bản ghi")


class Stream:
    """Non-seekable ZIP writer. At inspection, emit only a comparison digest."""
    def __init__(self, output=None):
        self.output = output
        self.hasher = sha256()

    def write(self, data):
        if self.output is not None:
            need(self.output.write(data) == len(data), "Ghi ZIP chưa đủ")
        self.hasher.update(data)
        return len(data)

    def flush(self):
        if self.output is not None:
            self.output.flush()


def emit(archive, name, data):
    zi = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    zi.compress_type = ZIP_STORED
    zi.create_system = 3
    zi.external_attr = (stat.S_IFREG | 0o644) << 16
    archive.writestr(zi, data)


def transcribe(source, pins, output=None):
    need(type(pins) is Pins, "Chưa ghim dấu ngoài")
    writer = Stream(output)
    entries = {}
    rows, seeds = [], []
    with ZipFile(writer, "w", allowZip64=False) as archive:
        def member(name):
            raw = source(name, BOUNDS.get(name, MAX_GZIP))
            entries[name] = dict(size=len(raw), sha256=digest(raw))
            emit(archive, name, raw)
            return raw

        header = records.manifest(member("manifest.json"), pins)
        previous = digest(canonical(header))
        for i in range(1, SIZE+1):
            name = filename(i)
            try:
                body, link = records.checkpoint(member(name), i, previous)
            except InvalidDelivery as exc:
                raise InvalidDelivery(f"Bản ghi {i} · {exc}") from exc
            entries[name].update(previous=previous, body_sha256=link)
            seeds.append(body["seed"])
            rows.append(scores.ledger(body))
            previous = link
        need(len(set(seeds)) == SIZE and digest(line(seeds)) == pins.plan_sha256, "Sai cam kết dãy hạt")
        need(previous == pins.tail_sha256, "Sai mốc đuôi độc lập")
        table = member("scores.csv")
        summary = member("summary.json")
        scores.verify(rows, seeds, header, pins, summary, table)
        delivery = line(dict(format=DELIVERY, disclaimer=NOTICE, n=SIZE, pins=asdict(pins),
                             entries=entries, unit="nghìn đồng trong 12 tháng"))
        if output is None:
            need(source(INDEX, BOUNDS[INDEX]) == delivery, "Sai chỉ mục giao nhận")
        emit(archive, INDEX, delivery)
    return dict(format=DELIVERY, disclaimer=NOTICE, n=SIZE, csv_rows=SIZE*len(ARMS),
                files=len(entries)+1, delivery_sha256=digest(delivery), archive_sha256=writer.hasher.hexdigest())


def archive_hash(file):
    file.seek(0)
    h = sha256()
    for part in iter(lambda: file.read(1_048_576), b""):
        h.update(part)
    return h.hexdigest()


def check(archive, pins, *, archive_sha256=None):
    """Validate the complete public archive against independent commitments."""
    path = Path(archive)
    need(0 < safe_type(path).st_size <= MAX_ARCHIVE, "Kích thước ZIP")
    with path.open("rb") as stream:
        actual = archive_hash(stream)
        if archive_sha256 is not None:
            need(valid_hash(archive_sha256) and actual == archive_sha256, "Sai dấu ZIP ngoài")
        with ZipFile(stream, "r", allowZip64=False) as z:
            expected = ["manifest.json", *(filename(i) for i in range(1, SIZE+1)),
                        "scores.csv", "summary.json", INDEX]
            need(z.namelist() == expected and not z.comment, "Sai danh sách hoặc thứ tự thành viên ZIP")

            def source(name, limit):
                info = z.getinfo(name)
                need(info.compress_type == ZIP_STORED and info.file_size == info.compress_size and
                     0 < info.file_size <= limit and not info.comment and not info.extra and
                     not info.flag_bits & 1, "Thành viên ZIP không chuẩn")
                return z.read(info)

            result = transcribe(source, pins)
        # Re-emitting the sole canonical layout catches hidden prefixes, suffixes,
        # local extra records and mismatches between central and local file headers.
        need(actual == result["archive_sha256"] == archive_hash(stream), "ZIP có byte ngoài quy cách")
    return result


def build(folder, out, pins):
    """No-clobber local handoff. Verification must finish before creating the final link."""
    folder, out = Path(folder), Path(out)
    need(out.suffix.lower() == ".zip" and not os.path.lexists(out), "Đích phải là ZIP mới")
    need(not out.resolve().is_relative_to(folder.resolve()), "Đích phải nằm ngoài thư mục thí nghiệm")
    layout(folder)
    with TemporaryDirectory(prefix=".delivery-", dir=out.parent) as stage:
        tmp = Path(stage) / "delivery.zip"
        with tmp.open("xb") as f:
            result = transcribe(lambda name, limit: local(folder / name, limit), pins, f)
            f.flush()
            os.fsync(f.fileno())
        layout(folder)
        need(result == check(tmp, pins, archive_sha256=result["archive_sha256"]), "Mở lại ZIP không khớp")
        os.link(tmp, out)
    return result
