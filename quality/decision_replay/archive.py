"""Restricted readers. A pinned user-supplied archive is never extracted to disk."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
from pathlib import Path
import stat
from zipfile import ZipFile

from .evidence import (
    ANCHORS, COMMIT, HERE, INDEX, PROJECTS, SEEDS, decode, require, same, sha, validate_publication,
)

ARCHIVE = {
    "name": "portfolio-100.zip",
    "bytes": 72_230_936,
    "members": 1_151,
    "unpacked_bytes": 224_691_381,
    "sha256": "54aa119dfcf9afbc87f5fcee0b666d1553720a3c06de2c1ed200b3eecf8daf6c",
}
LIMIT = 25 * 1024**2
# Only historical source files entering the three public code digests.
COMMON = (
    "configs/evaluation.json", "configs/profiles.json",
    "src/retail_lab/__init__.py", "src/retail_lab/benchmark.py",
    "src/retail_lab/cli.py", "src/retail_lab/doctor.py", "src/retail_lab/engine.py",
    "src/retail_lab/exercise.py", "src/retail_lab/integrated.py", "src/retail_lab/learn.py",
    "src/retail_lab/report.py", "src/retail_lab/web.py", "src/retail_lab/world.py",
)
FILES = {
    "P01": ("__init__", "audit", "experiment", "market", "model", "simulation", "stream",
            "test_p01", "test_stream"),
    "P07": ("__init__", "audit", "model", "test_p07"),
    "P13": ("__init__", "audit", "model", "study", "test_p13"),
}


def components(p):
    yield "lab.py"
    if p == "P13":
        yield "extended.py"
    yield "requirements.lock"
    yield from COMMON
    if p == "P13":
        yield from ("extensions/__init__.py", "extensions/runner.py")
    for name in FILES[p]:
        yield f"projects/{p}/{name}.py"


def local_file(folder, path):
    root = folder.resolve(strict=True)
    member = root.joinpath(*path.split("/"))
    require(member.resolve(strict=True) == member and member.is_file(), "source path")
    require(0 < member.stat().st_size <= 2**20, "source size")
    return member.read_bytes()


def zip_item(z, path, limit):
    item = z.getinfo(path)
    require(not item.is_dir() and not stat.S_ISLNK(item.external_attr >> 16), "indirect member")
    require(0 < item.file_size <= limit and item.flag_bits & 1 == 0, "member constraints")
    with z.open(item) as stream:
        data = stream.read(limit + 1)
    require(len(data) == item.file_size, "member length")
    return data


def references(read):
    """Validate exactly the original reports and code entries under LF normalization."""
    raw = {path: read(path).replace(b"\r\n", b"\n") for path in ANCHORS}
    same({k: sha(data) for k, data in raw.items()}, ANCHORS, "reference document pins")
    same(decode(raw[INDEX])["archive"], ARCHIVE, "catalogue ZIP declaration")
    versions = {}
    for project in PROJECTS:
        digest = hashlib.sha256()
        for path in components(project):
            digest.update(path.encode() + b"\0" + read(path).replace(b"\r\n", b"\n"))
        versions[project] = digest.hexdigest()
    return validate_publication(raw, versions)


def published(source_zip=None):
    """Optional git-archive path permits a readback independent of the current checkout."""
    if source_zip is None:
        return references(lambda path: local_file(HERE.parents[1], path))
    with ZipFile(source_zip) as source:
        require(source.comment == COMMIT.encode(), "source commit")
        require(len(set(source.namelist())) == len(source.infolist()), "source duplicates")
        return references(lambda path: zip_item(source, path, 2**20))


def names():
    """A fixed allow-list of 3 series and 11 files for each of 20 published cases."""
    for p, (run, _, _, _, ref, _) in PROJECTS.items():
        yield (run, "series.json")
        for seed in SEEDS[:10 if p == "P01" else 5]:
            for name in ("config.json", "input.json", "metrics.json", "validator.json",
                         "run_manifest.json", "test_report.json", "command.log", "integrity.sha256",
                         "baseline.json", f"{ref}.json", "solve.json"):
                yield (run, str(seed), p, name)


class Cases:
    def __init__(self, z):
        self.z = z
        self.expected = frozenset(names())
        self.reads = set()

    def read(self, parts):
        key = tuple(parts)
        require(key in self.expected and key not in self.reads, "member out of scope or read twice")
        self.reads.add(key)
        return zip_item(self.z, "runs/" + "/".join(parts), LIMIT)

    def done(self):
        require(len(self.reads) == 223 and self.reads == self.expected, "incomplete scope")


def check_file(stream):
    """Check before reading the ZIP directory, using the very same file descriptor."""
    stream.seek(0, 2)
    require(stream.tell() == ARCHIVE["bytes"], "archive length")
    stream.seek(0)
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(2**20), b""):
        digest.update(block)
    same(digest.hexdigest(), ARCHIVE["sha256"], "archive SHA-256")
    stream.seek(0)


@contextmanager
def portfolio(path):
    require(Path(path).is_file(), "archive missing")
    with Path(path).open("rb") as stream:
        check_file(stream)
        with ZipFile(stream) as z:
            same(len(z.infolist()), ARCHIVE["members"], "archive directory length")
            same(len(set(z.namelist())), ARCHIVE["members"], "archive duplicates")
            same(sum(f.file_size for f in z.infolist()), ARCHIVE["unpacked_bytes"], "archive sizes")
            cases = Cases(z)
            yield cases
            cases.done()
