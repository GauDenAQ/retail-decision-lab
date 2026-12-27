"""Append-only local record storage. A process lock protects long solver calls between commits."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import sys
import zlib

from .registry import decode, encode, need, same, sha

META, PLAN, SEAL, SCORED, FAILED = range(5)
LIMIT = 1024 * 1024


@contextmanager
def _exclusive(path):
    # Closing the descriptor after a crash releases the advisory lock. No stale PID deletion.
    with path.open("r+b") as lock:
        need(lock.read(1) == b"1", "Thiếu khóa tiến trình")
        lock.seek(0)
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class Journal:
    def __init__(self, db):
        self.db = db

    def append(self, stage, i, data):
        raw = encode(data)
        need(len(raw) <= LIMIT, "Bản ghi quá lớn")
        body = zlib.compress(raw, level=1)
        with self.db:
            self.db.execute("INSERT INTO log VALUES (?, ?, ?, ?)", (stage, i, body, sha(body)))

    def load(self, stage, i):
        row = self.db.execute("SELECT body, checksum FROM log WHERE stage=? AND idx=?",
                              (stage, i)).fetchone()
        need(row is not None and sha(row[0]) == row[1], "Hỏng bản ghi nối tiếp")
        decoder = zlib.decompressobj()
        raw = decoder.decompress(row[0], LIMIT + 1)
        need(len(raw) <= LIMIT and decoder.eof and not decoder.unused_data, "Tệp nén không hợp lệ")
        return decode(raw)

    def progress(self, n):
        counts = [0] * 4
        # Don't open any scored ledger for analysis while the group is unfinished.
        for stage, i, body, checksum in self.db.execute(
                "SELECT stage, idx, body, checksum FROM log ORDER BY stage, idx"):
            need(stage != FAILED, "Lô đã có lỗi nghiệp vụ hoặc kiểm toán, giữ nguyên để điều tra")
            need(stage in range(4) and counts[stage] == i and sha(body) == checksum, "Sổ lô đứt đoạn")
            counts[stage] += 1
        meta, plans, sealed, scored = counts
        need(meta == 1 and plans <= n and sealed <= 1 and scored <= n, "Số lượng bản ghi không hợp lệ")
        need((not sealed or plans == n) and (not scored or sealed), "Sai thứ tự đóng lô")
        return plans, sealed, scored


@contextmanager
def session(folder, resume, meta):
    folder = Path(folder)
    path = folder / "journal.sqlite"
    lock = folder / "run.lock"
    archive = folder / "trial.zip"
    if not resume:
        folder.mkdir(parents=True, exist_ok=False)
        with lock.open("xb") as f:
            f.write(b"1")
    else:
        need(folder.is_dir() and not folder.is_symlink() and path.is_file() and not path.is_symlink()
             and lock.is_file() and not lock.is_symlink(), "Thiếu sổ lô để nối")
    with _exclusive(lock):
        need(not archive.exists() and not archive.is_symlink(), "ZIP đã có, chỉ dùng verify")
        db = sqlite3.connect(path, timeout=0)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA synchronous=FULL")
            need(db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",), "Kiểu nhật ký")
            store = Journal(db)
            if not resume:
                db.execute("CREATE TABLE log(stage INTEGER NOT NULL, idx INTEGER NOT NULL, "
                           "body BLOB NOT NULL, checksum TEXT NOT NULL, PRIMARY KEY(stage,idx)) WITHOUT ROWID")
                store.append(META, 0, meta)
            else:
                need(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "Hỏng sổ SQLite")
                same(store.load(META, 0), meta, "Kế hoạch, phiên bản hoặc môi trường khác lượt trước")
            yield store
        finally:
            db.close()
