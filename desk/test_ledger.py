"""No real runs or identities. Every persistent action targets a pytest temporary folder."""

import json
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
from hashlib import sha256
from threading import Barrier, Event

import pytest

from desk import ledger
from desk.ledger import Conflict, Integrity, Ledger, Missing

CREATE = "1" * 32
DECIDE = "c" * 32
CHOICES = ("protect", "value", "incremental", "density", "rebuild", "candidate")


def key(i):
    return f"{i:032x}"


@pytest.fixture
def path(tmp_path):
    return tmp_path / "Bàn thử #1 %" / "hồ sơ.sqlite3"


def _change(path, sql, args=()):
    with closing(sqlite3.connect(path)) as db:
        db.execute(sql, args)
        db.commit()


def _count(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT count(*) FROM events").fetchone()[0]


@pytest.mark.parametrize("choice", CHOICES)
def test_lifecycle_no_mutable_aliases(path, choice):
    db = Ledger(path)
    assert db.history() == []
    assert db.verify() == 0
    original = {"book": {"rows": [[1, None], [2, 3]], "score": -1.5}, "record": ["Tổng hợp", True]}
    pending = db.create(CREATE, original)
    i = pending["id"]
    assert re.fullmatch("[a-f0-9]{32}", i)
    assert pending == dict(
        id=i, version=1, created=pending["created"], choice=None, decided=None, payload=original
    )
    snapshot = json.loads(json.dumps(original))
    pending["payload"]["book"]["rows"].clear()
    original["record"][0] = "changed"
    assert db.get(i)["payload"] == snapshot
    assert Ledger(path).create(CREATE, dict(reversed(list(snapshot.items())))) == db.get(i)
    made = db.decide(DECIDE, i, 1, choice)
    assert made["id"] == i and made["choice"] == choice and made["version"] == 2
    assert made["payload"] == snapshot and made["created"] == pending["created"]
    t0, t1 = (datetime.fromisoformat(made[k]) for k in ("created", "decided"))
    assert t0 <= t1 and t0.utcoffset() == t1.utcoffset() == timedelta(0)
    resumed = Ledger(path)
    assert resumed.decide(DECIDE, i, 1, choice) == resumed.create(CREATE, snapshot) == made
    assert resumed.history() == [{k: v for k, v in made.items() if k != "payload"}]
    assert resumed.verify() == 1 and _count(path) == 2


def test_key_namespace_stale_and_no_ghost_requests(path):
    db = Ledger(path)
    i = db.create(CREATE, {"a": 1})["id"]
    other = db.create(key(2), {})["id"]
    for changed in ({"a": True}, {"a": 1.0}, {"a": "1"}, {"a": [1]}, {}):
        with pytest.raises(Conflict):
            db.create(CREATE, changed)
    with pytest.raises(Conflict):
        db.decide(CREATE, i, 1, "value")
    with pytest.raises(Missing):
        db.decide(DECIDE, key(0), 1, "value")
    with pytest.raises(Missing):
        db.get(key(0))
    for version in (0, -1, 2, 3):
        with pytest.raises(Conflict):
            db.decide(DECIDE, i, version, "value")
    done = db.decide(DECIDE, i, 1, "value")
    for args in (
        (DECIDE, other, 1, "value"),
        (DECIDE, i, 1, "protect"),
        (DECIDE, i, 2, "value"),
        (key(3), i, 1, "value"),
        (key(3), i, 2, "candidate"),
        (DECIDE, key(0), 1, "value"),
    ):
        with pytest.raises(Conflict):
            db.decide(*args)
    with pytest.raises(Conflict):
        db.create(DECIDE, {})
    assert Ledger(path).get(i) == done
    assert db.get(other)["version"] == 1 and _count(path) == 3


@pytest.mark.parametrize(
    "bad", ["", "f" * 31, "0" * 33, "g" * 32, "B" * 32, "0" * 32 + "\n", 42, None, {}, b"1" * 32]
)
def test_input_keys(path, bad):
    db = Ledger(path)
    with pytest.raises(ValueError):
        db.create(bad, {})
    with pytest.raises(ValueError):
        db.get(bad)
    for pair in ((bad, CREATE), (CREATE, bad)):
        with pytest.raises(ValueError):
            db.decide(*pair, 1, "value")
    assert db.verify() == 0


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        True,
        {0: "number"},
        {"a": (1, 2)},
        {"a": {1, 2}},
        {"x": float("inf")},
        {"x": float("nan")},
        {"a": {"b": b"data"}},
        {"x": "\ud800"},
    ],
)
def test_json_only(path, bad):
    db = Ledger(path)
    with pytest.raises(ValueError):
        db.create(CREATE, bad)
    assert db.verify() == 0


def test_cycle_and_invalid_command(path):
    db = Ledger(path)
    circular = {}
    circular["x"] = circular
    with pytest.raises(ValueError):
        db.create(CREATE, circular)
    i = db.create(CREATE, {})["id"]
    for invalid in (None, [], True, 1.0, "1"):
        with pytest.raises(ValueError):
            db.decide(DECIDE, i, invalid, "value")
    for invalid in (None, ["value"], "Candidate", "", 1, False, "value\n"):
        with pytest.raises(ValueError):
            db.decide(DECIDE, i, 1, invalid)
    assert db.history()[0]["version"] == 1 and _count(path) == 1


def test_history_order_limit_when_clock_equal(path, monkeypatch):
    monkeypatch.setattr(ledger, "_now", lambda: "2026-01-01T12:00:00.000000+00:00")
    db = Ledger(path)
    ids = [db.create(key(i), {})["id"] for i in range(33)]
    db.decide(DECIDE, ids[0], 1, "value")
    db.decide(key(50), ids[3], 1, "density")
    rows = db.history()
    assert [r["id"] for r in rows] == ids[32:2:-1]
    assert rows[-1]["choice"] == "density"
    assert all(set(row) == {"id", "version", "choice", "created", "decided"} for row in rows)
    assert db.verify() == 33


def _race(action, n=8):
    start = Barrier(n, timeout=15)

    def compete(j):
        start.wait()
        try:
            return action(j)
        except Conflict:
            return None

    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(compete, range(n)))


def test_independent_openers_same_submission_and_retry(path):
    submissions = _race(lambda j: Ledger(path).create(CREATE, {"same": True}))
    assert all(obj == submissions[0] for obj in submissions)
    case_id = submissions[0]["id"]
    choices = _race(lambda j: Ledger(path).decide(DECIDE, case_id, 1, "protect"))
    db = Ledger(path)
    assert all(obj == db.get(case_id) for obj in choices)
    assert db.verify() == 1 and _count(path) == 2


def test_only_first_committed_decision_survives(path):
    db = Ledger(path)
    case_id = db.create(CREATE, {})["id"]
    answers = _race(lambda j: db.decide(key(j), case_id, 1, CHOICES[j % len(CHOICES)]))
    assert [x for x in answers if x is not None] == [Ledger(path).get(case_id)]
    assert db.verify() == 1 and _count(path) == 2


def test_mixed_create_decide_contend_for_one_key(path):
    db = Ledger(path)
    old = db.create(CREATE, {})["id"]

    def act(j):
        conn = Ledger(path)
        if j % 2:
            return conn.decide(DECIDE, old, 1, "incremental")
        return conn.create(DECIDE, {"plan": "new"})

    answers = _race(act)
    successes = [obj for obj in answers if obj is not None]
    assert len(successes) == 4 and all(obj == successes[0] for obj in successes)
    assert db.verify() == (1 if successes[0]["id"] == old else 2)
    assert _count(path) == 2


def test_parallel_independent_creation_and_decisions(path):
    db = Ledger(path)

    def act(j):
        c = db.create(key(j), {"fixture": j})
        return db.decide(key(j + 100), c["id"], 1, "density")

    answers = _race(act)
    assert [x["payload"]["fixture"] for x in answers] == list(range(8))
    assert db.verify() == 8 and _count(path) == 16


def test_interruption_rolls_back_document_event_anchor_and_key(path, monkeypatch):
    db = Ledger(path)
    real = ledger._Journal.append

    def interrupted(*args):
        real(*args)
        raise RuntimeError("simulated interruption")

    with monkeypatch.context() as patch:
        patch.setattr(ledger._Journal, "append", interrupted)
        with pytest.raises(RuntimeError):
            db.create(CREATE, {})
    assert Ledger(path).verify() == 0
    i = db.create(CREATE, {})["id"]
    with monkeypatch.context() as patch:
        patch.setattr(ledger._Journal, "append", interrupted)
        with pytest.raises(RuntimeError):
            db.decide(DECIDE, i, 1, "candidate")
    assert Ledger(path).get(i)["version"] == 1
    assert db.decide(DECIDE, i, 1, "value")["choice"] == "value"
    assert _count(path) == 2


def test_reader_sees_committed_version_only(path, monkeypatch):
    db = Ledger(path)
    i = db.create(CREATE, {})["id"]
    pending = Event()
    finish = Event()
    real = ledger._Journal.append

    def held(*args):
        real(*args)
        pending.set()
        assert finish.wait(10)

    monkeypatch.setattr(ledger._Journal, "append", held)
    with ThreadPoolExecutor(1) as pool:
        writer = pool.submit(db.decide, DECIDE, i, 1, "rebuild")
        try:
            assert pending.wait(10)
            assert db.get(i)["version"] == 1
        finally:
            finish.set()
        assert writer.result() == db.get(i)
    assert db.get(i)["version"] == 2


@pytest.mark.parametrize(
    "edit",
    [
        "UPDATE events SET choice='density' WHERE seq=2",
        "UPDATE events SET id='bad' WHERE seq=1",
        "UPDATE events SET request='bad' WHERE seq=1",
        "UPDATE events SET previous='wrong' WHERE seq=2",
        "UPDATE events SET digest='wrong' WHERE seq=1",
        "UPDATE events SET seq=10 WHERE seq=2",
        "UPDATE events SET payload_hash='bad' WHERE seq=2",
        "DELETE FROM events WHERE seq=2",
        "DELETE FROM events",
        "UPDATE anchor SET size=1",
        "UPDATE anchor SET digest='wrong'",
        "DELETE FROM anchor",
        "DELETE FROM documents",
        "INSERT INTO documents VALUES ('unknown', x'7b7d')",
        "DROP TABLE anchor",
        "ALTER TABLE events ADD COLUMN ignored INTEGER",
    ],
)
def test_tampering_detected_on_read_write_and_restart(path, edit):
    db = Ledger(path)
    i = db.create(CREATE, {})["id"]
    db.decide(DECIDE, i, 1, "value")
    _change(path, edit)
    for check in (
        db.verify,
        db.history,
        lambda: db.get(i),
        lambda: db.create(key(55), {}),
        lambda: Ledger(path),
    ):
        with pytest.raises(Integrity):
            check()


def _reseal_last(path, **patch):
    # Recompute an internally consistent tail so semantic checks, not just stale hashes, are exercised.
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        item = dict(db.execute("SELECT * FROM events ORDER BY seq DESC LIMIT 1").fetchone())
        item.update(patch)
        chain = ["desk-v1"] + [
            item[k]
            for k in (
                "seq",
                "request",
                "id",
                "version",
                "recorded",
                "choice",
                "payload_hash",
                "previous",
            )
        ]
        raw = json.dumps(chain, separators=(",", ":"), ensure_ascii=False).encode()
        item["digest"] = sha256(raw).hexdigest()
        db.execute(
            "UPDATE events SET choice=:choice, version=:version, recorded=:recorded, "
            "payload_hash=:payload_hash, digest=:digest WHERE seq=:seq",
            item,
        )
        db.execute("UPDATE anchor SET digest=:digest", item)
        db.commit()


@pytest.mark.parametrize(
    "patch",
    [
        {"version": 3},
        {"choice": None},
        {"choice": "unknown"},
        {"payload_hash": "1" * 64},
        {"recorded": "2001-01-01T00:00:00.000000+00:00"},
        {"recorded": "2088-02-31T00:00:00.000000+00:00"},
        {"recorded": "2088-02-11T00:00:00.000000+07:00"},
    ],
)
def test_consistent_hashes_do_not_override_invalid_transitions(path, patch):
    db = Ledger(path)
    i = db.create(CREATE, {})["id"]
    db.decide(DECIDE, i, 1, "value")
    _reseal_last(path, **patch)
    with pytest.raises(Integrity):
        db.verify()


def test_unexpected_decision_as_first_event(path):
    db = Ledger(path)
    db.create(CREATE, {})
    _reseal_last(path, version=2, choice="value")
    with pytest.raises(Integrity):
        db.verify()


def test_payload_damage_cannot_be_decided_or_retried(path):
    db = Ledger(path)
    i = db.create(CREATE, {"x": 1})["id"]
    _change(path, "UPDATE documents SET payload=?", (b'{"x":2}',))
    for check in (
        db.verify,
        lambda: db.get(i),
        lambda: db.decide(DECIDE, i, 1, "value"),
        lambda: db.create(CREATE, {"x": 1}),
    ):
        with pytest.raises(Integrity):
            check()
    assert _count(path) == 1


@pytest.mark.parametrize("raw", [b'{"x":1,"x":2}', b'{"x":NaN}', b"[]", b"{", b"\xff"])
def test_noncanonical_payload_rejected_on_full_scan(path, raw):
    db = Ledger(path)
    db.create(CREATE, {})
    _change(path, "UPDATE documents SET payload=?", (raw,))
    _reseal_last(path, payload_hash=sha256(raw).hexdigest())
    with pytest.raises(Integrity):
        db.verify()


def test_clock_rollback_blocks_writes(path, monkeypatch):
    db = Ledger(path)
    i = db.create(CREATE, {})["id"]
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_now", lambda: "2001-01-01T00:00:00.000000+00:00")
        with pytest.raises(Integrity):
            db.decide(DECIDE, i, 1, "value")
    assert db.get(i)["version"] == 1
    assert db.verify() == 1 and _count(path) == 1


def test_unknown_files_are_not_reinitialized(tmp_path):
    foreign = tmp_path / "other.sqlite"
    _change(foreign, "CREATE TABLE other(value TEXT)")
    arbitrary = tmp_path / "another.sqlite"
    arbitrary.write_bytes(b"unrelated file")
    for item in (foreign, arbitrary):
        before = item.read_bytes()
        with pytest.raises(Integrity):
            Ledger(item)
        assert item.read_bytes() == before


def test_unusable_folder(tmp_path):
    regular = tmp_path / "regular"
    regular.write_bytes(b"unchanged")
    with pytest.raises(Integrity):
        Ledger(regular / "desk.sqlite")
    assert regular.read_bytes() == b"unchanged"


def test_large_document_saved_once(path):
    db = Ledger(path)
    data = {
        "book": {"lines": ["a" * 16384 for _ in range(512)]},
        "record": {"scenario": "synthetic"},
    }
    case = db.create(CREATE, data)
    assert case["payload"] == data
    assert Ledger(path).decide(DECIDE, case["id"], 1, "candidate")["payload"] == data
    assert db.verify() == 1
    with closing(sqlite3.connect(path)) as conn:
        n, size = conn.execute("SELECT count(*),sum(length(payload)) FROM documents").fetchone()
    assert n == 1 and size >= 8 * 1024**2
