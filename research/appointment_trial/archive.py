"""Create and recheck the self-contained public ZIP. No SQLite file or path in the archive."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from . import cases, journal
from .registry import (LIMIT_BYTES, MAX_PLAN, Registration, decode, encode, need, same, sha,
                       source_check, valid_hash)
from .statistics import Totals

MAX_FILE = 4 * 1024 * 1024


def name(index):
    return f"records/{index:04d}.json"


def _add(z, files, path, raw):
    item = ZipInfo(path)
    item.create_system = 3
    item.external_attr = 0o100644 << 16
    need(len(raw) <= MAX_FILE and path not in files, "Tên lặp hoặc tệp quá lớn")
    z.writestr(item, raw, compress_type=ZIP_DEFLATED, compresslevel=6)
    files[path] = sha(raw)


def pack(folder, store, reg, env, seal):
    """Only read outcome ledgers once the complete scored prefix has been committed."""
    folder = Path(folder).resolve()
    dest = folder / "trial.zip"
    seeds = reg.seeds()
    n = len(seeds)
    same(store.progress(n), (n, 1, n), "Chưa thể công bố kết quả")
    same(store.load(journal.SEAL, 0), seal, "Dấu lô thay đổi")
    sources = source_check(reg.c)
    total = Totals(reg)
    files, commitments = {}, []
    with NamedTemporaryFile(prefix="zip-", suffix=".part", dir=folder, delete=False) as f:
        temp = Path(f.name)
    try:
        with ZipFile(temp, mode="w", allowZip64=False) as z:
            _add(z, files, "plan.json", reg.raw)
            for i, seed in enumerate(seeds):
                w = store.load(journal.SCORED, i)
                # Each record has already passed the full audit before its sole INSERT.
                key = cases.readback(w, i, seed, audit=False)
                pending = store.load(journal.PLAN, i)
                same(key, cases.check_plan(pending, i, seed), "Đổi lịch đã chốt")
                same({k: w["timing"][k] for k in cases.PLAN_TIMES}, pending["timing"], "Đổi giờ đo")
                commitments.append(key)
                total.add(w)
                _add(z, files, name(i), encode(w) + b"\n")
            same(reg.seal(commitments), seal, "Khác B khi đóng gói")
            summary, csv = total.finish(seal)
            _add(z, files, "observations.csv", csv)
            _add(z, files, "summary.json", encode(summary) + b"\n")
            manifest = dict(**reg.header(), seal=seal, sources=sources, environment=env, files=files)
            _add(z, files, "manifest.json", encode(manifest) + b"\n")
        need(temp.stat().st_size < LIMIT_BYTES, "ZIP vượt giới hạn công bố")
        with ZipFile(temp) as z:
            same(z.namelist(), list(files), "Thiếu tệp khi đóng gói")
            for filename, signature in files.items():
                same(sha(z.read(filename)), signature, "Đọc lại ZIP không khớp")
        source_check(reg.c)
        with temp.open("r+b") as f:
            os.fsync(f.fileno())
        # Atomic publication without overwriting a competing or existing result (NTFS/POSIX).
        os.link(temp, dest)
        return summary
    finally:
        temp.unlink(missing_ok=True)


def _json(raw):
    need(raw.endswith(b"\n"), "Thiếu LF bản ghi")
    return decode(raw[:-1])


def _env(env):
    need(set(env) == {"python", "system", "versions", "pools", "solver_threads"}
         and all(type(env[k]) is str and env[k] for k in ("python", "system"))
         and env["pools"] and all(type(v) is list and len(v) == 2 and type(v[0]) is str
                                 and type(v[1]) is int and v[1] == 1 for v in env["pools"]),
         "Số luồng trong biên nhận")
    same(env["solver_threads"], 1, "Luồng bộ giải")
    from .registry import BASE
    lines = (BASE / "requirements.lock").read_text(encoding="utf-8").splitlines()
    need(set(env["versions"]) == {"numpy", "scipy", "psutil", "threadpoolctl"} and
         all(f"{k}=={v}" in lines for k, v in env["versions"].items()), "Bản khóa phụ thuộc")


def inspect_archive(path, expected, *, progress=None):
    """Full, optimizer-free replay. 'expected' binds the ZIP to the independently held H, C, B."""
    h, c, seal = expected
    need(valid_hash(h) and valid_hash(c) and valid_hash(seal), "Cần đúng ba dấu")
    need(Path(path).is_file() and Path(path).stat().st_size < LIMIT_BYTES, "Kích thước ZIP")
    with ZipFile(path) as z:
        need(z.getinfo("plan.json").file_size <= MAX_PLAN, "Tệp danh sách vượt giới hạn")
        reg = Registration(z.read("plan.json"), h, c)
        return _verify(z, reg, seal, progress)


def _verify(z, reg, seal, progress=None):
    """The production reader always builds a non-rehearsal Registration."""
    sources = source_check(reg.c)
    seeds = reg.seeds()
    paths = ["plan.json", *(name(i) for i in range(len(seeds))), "observations.csv",
             "summary.json", "manifest.json"]
    same(z.namelist(), paths, "Tệp thừa, trùng, thiếu hoặc đổi thứ tự")
    for f in z.infolist():
        need(f.file_size <= MAX_FILE and f.compress_type == ZIP_DEFLATED and
             f.external_attr == (0o100644 << 16), "Kích thước hoặc loại tệp")
    manifest = _json(z.read("manifest.json"))
    files, commitments = {"plan.json": sha(reg.raw)}, []
    need(z.read("plan.json") == reg.raw, "Khác danh sách")
    _env(manifest["environment"])
    same(manifest["seal"], seal, "Dấu B không khớp")
    total = Totals(reg)
    for i, seed in enumerate(seeds):
        filename = name(i)
        raw = z.read(filename)
        files[filename] = sha(raw)
        same(files[filename], manifest["files"][filename], "Dấu bản ghi")
        w = _json(raw)
        commitments.append(cases.readback(w, i, seed))
        total.add(w)
        if progress:
            progress("verify", i + 1, len(seeds))
    same(reg.seal(commitments), seal, "Dấu cả lô lịch khác B đã chốt")
    summary, table = total.finish(seal)
    for filename, raw in (("observations.csv", table), ("summary.json", encode(summary) + b"\n")):
        need(z.read(filename) == raw, "Đối chiếu bảng thất bại · " + filename)
        files[filename] = sha(raw)
    same(manifest, dict(**reg.header(), seal=seal, sources=sources, environment=manifest["environment"],
                        files=files), "Biên nhận, nguồn hoặc dấu bảng không khớp")
    source_check(reg.c)
    return summary
