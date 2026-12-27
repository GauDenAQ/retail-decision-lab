from copy import deepcopy
import json

import pytest
from . import receipt as r
from .service import Exercises


@pytest.fixture
def decisions(tmp_path, monkeypatch):
    real = r.simulate
    data = real(dict(seed=3703, scenario="contraction"))
    monkeypatch.setattr(r, "simulate", lambda recipe: data)
    import desk.service as service

    monkeypatch.setattr(service, "simulate", lambda recipe: data)
    e = Exercises(tmp_path / "journal.db")
    before = e.start(dict(key="c" * 32, recipe=data["recipe"]))
    before["viewed"] = "rebuild"
    assert r.verify(before, ledger=e)["status"] == "pending"
    after = e.decide(dict(key="d" * 32, id=before["id"], version=1, choice="hold_consent"))
    after["viewed"] = "protect"
    return before, after, e


def test_receipt(decisions):
    before, after, e = decisions
    assert r.verify(before)["status"] == "pending"
    with pytest.raises(ValueError, match="Local record"):
        r.verify(before, ledger=e)
    assert r.verify(after, ledger=e)["status"] == "hold_consent"
    alternate = deepcopy(after)
    alternate["choice"] = "candidate"
    # A portable file checks game arithmetic only. A journal binds the selected method.
    assert r.verify(alternate)["status"] == "candidate"
    with pytest.raises(ValueError, match="Local record"):
        r.verify(alternate, ledger=e)
    for key, value in [
        ("outcomes", {}),
        ("version", True),
        ("created", ""),
        ("id", "123"),
        ("viewed", "bad"),
        ("choice", "bad"),
        ("unknown", 1),
    ]:
        with pytest.raises(ValueError):
            r.verify(dict(after, **{key: value}))
    fake = deepcopy(after)
    fake["exercise"]["budget"] += 1
    with pytest.raises(ValueError, match="Reconstructed"):
        r.verify(fake)


def test_public_file(tmp_path, decisions):
    before, after, e = decisions
    x = {k: v for k, v in after.items() if k not in {"created", "decided", "id"}}
    assert not r.verify(x)["local_match"]
    with pytest.raises(ValueError):
        r.verify(x, ledger=e)
    path = tmp_path / "exam.json"
    path.write_bytes(json.dumps(x).encode())
    assert r.load(path) == x
    for data in [b'{"q":1,"q":2}', b" " * 2_000_001]:
        path.write_bytes(data)
        with pytest.raises(ValueError):
            r.load(path)
