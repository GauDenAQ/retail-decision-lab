"""Bounded reads and deterministic, no-clobber delivery."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile
import zipfile
import zlib

from quality.scale_trial_review import need
from quality.scale_trial_review.common import encoded, safe, tag
from . import HERE

MIB = 1 << 20


def plain(info):
    need(not stat.S_ISLNK(info.st_mode) and
         not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "đường dẫn chuyển hướng")


def canonical(path, dry):
    path = Path(path)
    need(".." not in path.parts, "đường dẫn chứa ..")
    need(all(":" not in part for part in path.parts if part != path.anchor), "tên tệp hoặc luồng phụ")
    path = path.absolute()
    if dry and path.is_relative_to(HERE):
        # Keep self-contained unit fixtures beside this module in build caches.
        safe(path, checkout=True)
    else:
        safe(path)
    for parent in reversed(path.parents):
        info = parent.lstat()
        plain(info)
        need(stat.S_ISDIR(info.st_mode), "thư mục cha")
    return path


def entries(folder):
    info = folder.lstat()
    plain(info)
    need(stat.S_ISDIR(info.st_mode), "thư mục nguồn")
    result = {}
    with os.scandir(folder) as paths:
        for child in paths:
            info = child.stat(follow_symlinks=False)
            plain(info)
            need(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode), "loại tệp lạ")
            result[child.name] = stat.S_ISDIR(info.st_mode)
    return result


def file_bytes(path, limit):
    info = path.lstat()
    plain(info)
    need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit, "loại hoặc cỡ tệp")
    with path.open("rb") as f:
        data = f.read(limit + 1)
        need(os.path.samestat(info, os.fstat(f.fileno())) and len(data) == info.st_size,
             "tệp bị thay")
    return data


class Inventory:
    def __init__(self, folder):
        self.folder = folder
        self.paths = {}
        self.raw_sizes = {}
        self.groups = {}
        self.kinds = Counter()

    def check_tree(self):
        tree = {"": {}}
        for name in self.paths:
            parent, _, relative = name.rpartition("/")
            tree.setdefault(parent, {})[relative] = False
            if parent:
                tree[""][parent] = True
        for part, members in tree.items():
            need(entries(self.folder/part) == members, "tệp hoặc thư mục thiếu, thừa, sai tên")

    def _blob(self, name, limit):
        data = file_bytes(self.folder/name, limit)
        identity = [len(data), sha256(data).hexdigest()]
        if name in self.paths:
            need(self.paths[name] == identity, "tệp đã đổi giữa hai lượt đọc")
        return data, identity

    def read(self, name, kind):
        compressed = name.endswith(".json.gz")
        limit = 2*MIB if compressed else (512 if kind == "anchor" else MIB)
        data, identity = self._blob(name, limit)
        if compressed:
            dec = zlib.decompressobj(31)
            raw = dec.decompress(data, limit+1)
            need(len(raw) <= limit and dec.eof and not (dec.unused_data or dec.unconsumed_tail),
                 "gzip quá lớn, thừa dữ liệu hoặc thiếu phần kết")
        else:
            raw = data
        obj = json.loads(raw)
        need(type(obj) is dict and encoded(obj) == raw, "JSON không chuẩn")
        if name not in self.paths:
            self.paths[name] = identity
            self.raw_sizes[name] = len(raw)
            bucket = self.groups.setdefault(kind, dict(count=0))
            bucket["count"] += 1
            for label, size in (("stored", len(data)), ("json", len(raw))):
                s = bucket.setdefault(label, dict(bytes=0, max_bytes=0))
                s["bytes"] += size
                if size > s["max_bytes"]:
                    s.update(max_bytes=size, largest=name)
            if kind == "event":
                self.kinds[obj["kind"]] += 1
        return obj

    def describe(self):
        ordered = [[name, *stat] for name, stat in sorted(self.paths.items())]
        records = [v for k, v in self.groups.items() if k in ("plan","first","prices","second","summary")]
        return dict(files=len(ordered), stored_bytes=sum(row[1] for row in ordered),
                    tree_sha256=tag(ordered), groups=self.groups, events=dict(self.kinds),
                    record_bytes={r[0]: [r[1], self.raw_sizes[r[0]]] for r in ordered if r[0].endswith(".json.gz")},
                    records=sum(r["count"] for r in records),
                    max_record_json_bytes=max(r["json"]["max_bytes"] for r in records),
                    max_record_gzip_bytes=max(r["stored"]["max_bytes"] for r in records))

    def archive(self, dest=None):
        self.check_tree()
        sink = HashSink(dest)
        with zipfile.ZipFile(sink, "w", allowZip64=False) as archive:
            for name in sorted(self.paths):
                data, _ = self._blob(name, 2*MIB)
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
        self.check_tree()
        return dict(bytes=sink.tell(), sha256=sink.digest.hexdigest())


class HashSink:
    """Same nonseekable ZIP stream for the real and read-only verification paths."""
    def __init__(self, output):
        self.output = output
        self.pos = 0
        self.digest = sha256()

    def tell(self):
        return self.pos

    def write(self, chunk):
        if self.output is not None:
            need(self.output.write(chunk) == len(chunk), "ghi ZIP")
        self.pos += len(chunk)
        self.digest.update(chunk)
        return len(chunk)

    def flush(self):
        if self.output is not None:
            self.output.flush()


def check_archive(path, identity):
    info = path.lstat()
    plain(info)
    need(stat.S_ISREG(info.st_mode) and info.st_size == identity["bytes"], "cỡ ZIP")
    digest = sha256()
    with path.open("rb") as source:
        for part in iter(lambda: source.read(MIB), b""):
            digest.update(part)
    need(digest.hexdigest() == identity["sha256"], "dấu ZIP")


def deliver(store, result, archive, report, verify):
    dry = result["dry"]
    archive, report = canonical(archive, dry), canonical(report, dry)
    need(archive != report and archive.suffix == ".zip" and report.suffix == ".json",
         "chọn riêng tệp .zip và .json")
    for path in (archive, report):
        need(not path.is_relative_to(store.folder), "đầu ra nằm trong đầu vào")
        need(os.path.lexists(path) == verify, "thiếu đầu ra cần kiểm hoặc yêu cầu ghi đè")
    if verify:
        result["zip"] = store.archive()
        check_archive(archive, result["zip"])
        need(file_bytes(report, 8*MIB) == encoded(result), "báo cáo khác")
        return result
    temp, created = [], []
    try:
        for path in (archive, report):
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
                temp.append(Path(output.name))
                if path == archive:
                    result["zip"] = store.archive(output)
                else:
                    output.write(encoded(result))
                output.flush()
                os.fsync(output.fileno())
        check_archive(temp[0], result["zip"])
        need(file_bytes(temp[1], 8*MIB) == encoded(result), "báo cáo thiếu")
        for src, path in zip(temp, (archive, report)):
            os.link(src, path)
            created.append((src, path))
        return result
    except BaseException:
        for src, path in created:
            if path.exists() and os.path.samefile(src, path):
                path.unlink()
        raise
    finally:
        for src in temp:
            src.unlink(missing_ok=True)
