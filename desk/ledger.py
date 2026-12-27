"""Single-user local decision journal. No external service or background connection."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

_METHODS = {"protect", "value", "incremental", "density", "rebuild", "candidate"}
HOLDS = frozenset({"hold_consent", "hold_load", "hold_cost", "hold_model"})
_METHODS.update(HOLDS)
_ZERO = "0" * 64
_SCHEMA = {
    "documents": "CREATE TABLE documents (id TEXT PRIMARY KEY NOT NULL, payload BLOB NOT NULL)",
    "events": (
        "CREATE TABLE events (seq INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, "
        "id TEXT NOT NULL REFERENCES documents(id), version INTEGER NOT NULL, "
        "recorded TEXT NOT NULL, choice TEXT, payload_hash TEXT NOT NULL, "
        "previous TEXT NOT NULL, digest TEXT NOT NULL, UNIQUE(id, version))"
    ),
    "anchor": (
        "CREATE TABLE anchor (slot INTEGER PRIMARY KEY CHECK(slot=1), "
        "size INTEGER NOT NULL, digest TEXT NOT NULL)"
    ),
}


class Conflict(ValueError):
    """A request key was reused, or another decision already won."""


class Missing(ValueError):
    """Unknown case."""


class Integrity(ValueError):
    """The store cannot be safely read or written."""


def _hex(x, length=32):
    return type(x) is str and len(x) == length and re.fullmatch("[0-9a-f]+", x) is not None


def _require(ok, label):
    if not ok:
        raise Integrity(label)


def _encode(x):
    return json.dumps(
        x, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _json_types(x):
    # json.dumps alone also accepts tuples and converts some dict keys into strings.
    if type(x) is dict:
        for key, val in x.items():
            if type(key) is not str:
                raise ValueError("Expected text object keys")
            _json_types(val)
    elif type(x) is list:
        for val in x:
            _json_types(val)
    elif x is not None and type(x) not in (int, float, bool, str):
        raise ValueError("Expected JSON primitives")


def _document(payload):
    if type(payload) is not dict:
        raise ValueError("Expected a JSON object")
    try:
        raw = _encode(payload)
        _json_types(payload)
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError("Invalid JSON payload") from exc
    return raw


def _digest(seq, request, case_id, version, recorded, choice, payload_hash, previous):
    fields = ["desk-v1", seq, request, case_id, version, recorded, choice, payload_hash, previous]
    return sha256(_encode(fields)).hexdigest()


def _utc(text):
    try:
        dt = datetime.fromisoformat(text)
        return dt.utcoffset() == timedelta(0) and dt.isoformat(timespec="microseconds") == text
    except (TypeError, ValueError):
        return False


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


@dataclass
class _Case:
    id: str
    created: str
    fingerprint: str
    decided: str | None = None
    choice: str | None = None

    def summary(self):
        return dict(
            id=self.id,
            version=1 if self.choice is None else 2,
            created=self.created,
            decided=self.decided,
            choice=self.choice,
        )


class _Journal:
    """Replayed under a single SQLite snapshot. There is no mutable status column."""

    def __init__(self, con):
        self.cases: dict[str, _Case] = {}
        self.requests = {}
        self.head = _ZERO
        self.last = ""
        self.con = con
        for event in con.execute("SELECT * FROM events ORDER BY seq"):
            self.accept(*event)
        tip = con.execute("SELECT * FROM anchor").fetchall()
        _require(tip == [(1, len(self.requests), self.head)], "Incorrect event count or tail")
        ids = {i for (i,) in con.execute("SELECT id FROM documents")}
        _require(ids == self.cases.keys(), "Missing or orphan document")

    def accept(self, seq, request, i, version, stamp, choice, fingerprint, prev, digest):
        _require(seq == len(self.requests) + 1 and prev == self.head, "Event gap or broken link")
        _require(_hex(request) and request not in self.requests and _hex(i), "Invalid event keys")
        _require(
            _hex(fingerprint, 64) and _utc(stamp) and stamp >= self.last, "Invalid event fields"
        )
        _require(type(version) is int and version in (1, 2), "Invalid event version")
        _require(
            digest == _digest(seq, request, i, version, stamp, choice, fingerprint, prev),
            "Event digest mismatch",
        )
        if version == 1:
            _require(i not in self.cases and choice is None, "Invalid creation")
            self.cases[i] = _Case(i, stamp, fingerprint)
        else:
            case = self.cases.get(i)
            _require(
                case is not None and case.decided is None and choice in _METHODS, "Invalid decision"
            )
            _require(case.fingerprint == fingerprint, "Decision changed its document")
            case.decided, case.choice = stamp, choice
        self.requests[request] = (i, version)
        self.head, self.last = digest, stamp

    def append(self, key, case_id, version, choice, fingerprint):
        row = (
            len(self.requests) + 1,
            key,
            case_id,
            version,
            _now(),
            choice,
            fingerprint,
            self.head,
        )
        digest = _digest(*row)
        self.accept(*row, digest)
        self.con.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", (*row, digest))
        self.con.execute("UPDATE anchor SET size=?, digest=? WHERE slot=1", (row[0], digest))

    def get(self, case_id, *, canonical=False):
        if case_id not in self.cases:
            raise Missing("Unknown case")
        case = self.cases[case_id]
        (raw,) = self.con.execute("SELECT payload FROM documents WHERE id=?", (case_id,)).fetchone()
        _require(
            type(raw) is bytes and sha256(raw).hexdigest() == case.fingerprint,
            "Document digest mismatch",
        )
        try:
            payload = json.loads(raw.decode("utf-8"))
            _require(type(payload) is dict, "Invalid document")
            if canonical:
                _require(_encode(payload) == raw, "Noncanonical document")
        except (ValueError, OverflowError, RecursionError) as exc:
            raise Integrity("Invalid stored JSON") from exc
        return dict(case.summary(), payload=payload)


class Ledger:
    """A new connection per transaction, including for concurrent calls on one instance."""

    def __init__(self, path: Path):
        # Do not resolve the OS handle while another opener is creating the file.
        # On Windows that race can yield an extended \\?\ path with no valid file URI.
        try:
            self._file = Path(path).absolute()
            self._file.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise Integrity("Cannot prepare journal folder") from exc
        with self._transaction(write=True, bootstrap=True):
            pass

    @contextmanager
    def _transaction(self, *, write=False, bootstrap=False):
        mode = "rwc" if bootstrap else "rw"
        uri = self._file.as_uri() + "?mode=" + mode
        try:
            with closing(sqlite3.connect(uri, uri=True, timeout=30, isolation_level=None)) as db:
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                schema = dict(
                    db.execute("SELECT name,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")
                )
                if bootstrap and not schema and self._file.stat().st_size == 0:
                    for sql in _SCHEMA.values():
                        db.execute(sql)
                    db.execute("INSERT INTO anchor VALUES (1,0,?)", (_ZERO,))
                else:
                    _require(schema == _SCHEMA, "Unexpected journal schema")
                yield _Journal(db)
                db.commit()
                # closing an uncommitted connection rolls back all partial work on failure.
        except (sqlite3.Error, OSError, UnicodeError, TypeError, OverflowError) as exc:
            raise Integrity("Unable to read or write the decision journal") from exc

    def create(self, key: str, payload: dict) -> dict:
        if not _hex(key):
            raise ValueError("Invalid request key")
        raw = _document(payload)
        fingerprint = sha256(raw).hexdigest()
        with self._transaction(write=True) as journal:
            if key in journal.requests:
                case_id, version = journal.requests[key]
                if version != 1 or journal.cases[case_id].fingerprint != fingerprint:
                    raise Conflict("Request key reused")
            else:
                case_id = uuid4().hex
                journal.con.execute("INSERT INTO documents VALUES (?,?)", (case_id, raw))
                journal.append(key, case_id, 1, None, fingerprint)
            return journal.get(case_id)

    def decide(self, key: str, case_id: str, version: int, choice: str) -> dict:
        if not _hex(key) or not _hex(case_id):
            raise ValueError("Invalid request or case key")
        if type(version) is not int or type(choice) is not str or choice not in _METHODS:
            raise ValueError("Invalid version or choice")
        with self._transaction(write=True) as journal:
            if key in journal.requests:
                if (
                    journal.requests[key] != (case_id, 2)
                    or version != 1
                    or journal.cases[case_id].choice != choice
                ):
                    raise Conflict("Request key reused")
            else:
                case = journal.cases.get(case_id)
                if case is None:
                    raise Missing("Unknown case")
                if version != 1 or case.decided is not None:
                    raise Conflict("Stale case version")
                journal.append(key, case_id, 2, choice, case.fingerprint)
            return journal.get(case_id)

    def get(self, case_id: str) -> dict:
        if not _hex(case_id):
            raise ValueError("Invalid case key")
        with self._transaction() as journal:
            return journal.get(case_id)

    def history(self, *, describe=None) -> list[dict]:
        with self._transaction() as journal:
            latest = list(journal.cases.values())[-30:]
            result = []
            for case in reversed(latest):
                item = case.summary()
                if describe is not None:
                    item["details"] = describe(journal.get(case.id)["payload"])
                result.append(item)
            return result

    def verify(self) -> int:
        with self._transaction() as journal:
            _require(
                journal.con.execute("PRAGMA quick_check").fetchall() == [("ok",)],
                "SQLite check failed",
            )
            for i in journal.cases:
                journal.get(i, canonical=True)
            return len(journal.cases)
