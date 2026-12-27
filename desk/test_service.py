"""Ledger and HTTP boundary tests through the actual local solver."""

import json
from contextlib import contextmanager
from copy import deepcopy
from http.client import HTTPConnection
from threading import Thread

import pytest

from .service import Exercises, Invalid, options, simulate, view, outcomes, check_payload
from .ledger import Conflict, Missing
from .web import Handler, ThreadingHTTPServer, SOLVING

DEFAULT = {"seed": 3701, "scenario": "combined"}
CUSTOM = {
    "seed": 3701,
    "scenario": "custom",
    "pct": 80,
    "absent": [1, 2],
    "exclude": [6, 8],
    "withdraw": 6,
}
RESTRICTED = {
    "realized",
    "outcomes",
    "gross",
    "spend",
    "demand",
    "truth",
    "source",
    "payload",
    "u",
    "methods",
}


def private(x):
    if type(x) is list:
        return any(private(v) for v in x)
    if type(x) is dict:
        return bool(RESTRICTED.intersection(x)) or any(private(v) for v in x.values())
    return False


@pytest.mark.parametrize(
    "overrides",
    [
        dict(pct=101),
        dict(pct=-1),
        dict(pct=True),
        dict(pct=79.0),
        dict(withdraw=-1),
        dict(withdraw=101),
        dict(seed=2**31),
        dict(seed=-1),
        dict(seed=False),
        dict(seed="3701"),
        dict(seed=None),
        dict(absent=[1, 1]),
        dict(absent=[0, 8]),
        dict(absent=[False]),
        dict(absent=[0, -1]),
        dict(absent=[4, 1]),
        dict(exclude=[1000]),
        dict(exclude=[1, 1]),
        dict(exclude=list(range(101))),
        dict(exclude=""),
        dict(scenario=None),
        dict(scenario="other"),
        dict(scenario="combined"),
        dict(model=7),
        dict(outcomes=[]),
        dict(notes="extra"),
        dict(path="../x"),
        dict(contacts=[]),
    ],
)
def test_closed_schema(overrides):
    with pytest.raises(Invalid):
        options(dict(CUSTOM, **overrides))


def test_zeros():
    data = simulate(dict(CUSTOM, pct=0, absent=list(range(8)), withdraw=100))
    x = view(data)
    assert not private(x)
    assert x["budget"] == 0 and len(x["change"]["blocked"]) == 1000
    for method, s in x["plans"].items():
        assert not s["rows"] and s["score"] == 0 and outcomes(data)[method]["realized"] == 0
        assert s["changes"]["withdrawn"] == x["original"]["contacts"]


def test_changed_recipe():
    data = simulate(CUSTOM)
    check_payload(data)
    changed = deepcopy(data)
    changed["recipe"]["pct"] = 79
    with pytest.raises(ValueError):
        check_payload(changed)
    data["record"]["methods"]["candidate"]["gross"] += 1
    with pytest.raises(ValueError):
        check_payload(data)


def test_decide(tmp_path):
    path = tmp_path / "cas.sqlite"
    a = Exercises(path)
    create = dict(key="1" * 32, recipe=DEFAULT)
    r = a.start(create)
    i = r["id"]
    assert not private(r) and not private(a.history())
    assert a.get(i) == a.start(create) == r
    assert r["exercise"]["plans"]["candidate"]["score"] == 1417822
    with pytest.raises(Missing):
        a.get("a" * 32 if i != "a" * 32 else "b" * 32)
    decision = dict(key="2" * 32, id=i, version=1, choice="candidate")
    revealed = a.decide(decision)
    assert revealed["outcomes"]["candidate"]["realized"] == 1188961
    assert revealed["outcomes"]["rebuild"]["realized"] == 1196238
    assert a.decide(decision) == a.get(i) == revealed
    b = Exercises(path)
    assert b.replay(i) == revealed
    with pytest.raises(Conflict):
        b.decide(dict(decision, key="3" * 32, choice="protect"))
    with pytest.raises(Invalid):
        b.decide(dict(decision, version=True))
    assert not private(b.history())


@contextmanager
def server(path):
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        http.db_path = path
        t = Thread(target=http.serve_forever, daemon=True)
        t.start()
        try:
            yield http.server_port
        finally:
            http.shutdown()
            t.join(timeout=3)


def request(port, path, *, data=None, status=200, headers=None):
    client = HTTPConnection("127.0.0.1", port, timeout=30)
    params = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json"}
    params.update(headers or {})
    payload = data if data is None or type(data) is bytes else json.dumps(data).encode()
    try:
        client.request("GET" if data is None else "POST", path, payload, headers=params)
        result = client.getresponse()
        raw = result.read()
        assert result.status == status, (result.status, raw[:80])
        return (
            json.loads(raw) if "application/json" in result.getheader("Content-Type", "") else raw
        )
    finally:
        client.close()


def test_web(tmp_path):
    with server(tmp_path / "web.sqlite") as port:
        begin = "/api/desk/start"
        end = "/api/desk/decide"
        start = {"key": "a" * 32, "recipe": DEFAULT}
        client = lambda path, **kw: request(port, path, **kw)  # noqa: E731
        assert client("/api/desk")["history"] == []
        for path in [
            "/desk/../studio/index.html",
            "/desk/%2e/%2e",
            "/desk/a.sql",
            "/api/desk/../",
            "/api/desk/case/" + "b" * 32,
        ]:
            client(path, status=404)
        for h, s in [
            ({"Origin": "null"}, 403),
            ({"Sec-Fetch-Site": "cross-site"}, 403),
            ({"Host": "example.invalid"}, 403),
            ({"Content-Type": "text/plain"}, 400),
        ]:
            client(begin, data=start, status=s, headers=h)
        with SOLVING:
            client(begin, data=start, status=409)
        for data in [
            b'{"seed":1,"seed":2}',
            b"x" * 2049,
            b"\xff",
            {},
            False,
            dict(start, url="example.invalid"),
        ]:
            client(begin, data=data, status=400)
        assert not client("/api/desk")["history"]
        a = client(begin, data=start)
        i = a["id"]
        assert not private(a)
        assert a == client("/api/desk/case/" + i)
        assert a["exercise"] == client("/desk/examples/3701-combined.json")
        decision = dict(key="b" * 32, id=i, choice="candidate", version=1)
        b = client(end, data=decision)
        assert b["exercise"] == a["exercise"]
        assert b["outcomes"] == client("/desk/examples/3701-combined-outcomes.json")
        assert client(end, data=decision) == b
        client(end, data=dict(decision, key="c" * 32), status=409)
        assert client("/api/desk/case/" + i) == b
        assert client("/api/desk")["history"][0]["choice"] == "candidate"
        history = client("/api/desk/history")["history"]
        assert not private(history)
        assert history[0]["details"] == dict(DEFAULT, pct=None)
        assert client("/api/studio/status")["studio"]


def test_hold_case(tmp_path):
    with server(tmp_path / "holds.sqlite") as port:
        new = request(port, "/api/desk/start", data=dict(key="0" * 32, recipe=CUSTOM))
        assert not private(new)
        hold = dict(id=new["id"], version=1, key="1" * 32, choice="hold_cost")
        request(port, "/api/desk/decide", data=dict(hold, choice="hold_other"), status=400)
        chosen = request(port, "/api/desk/decide", data=hold)
        assert chosen["choice"] == "hold_cost" and "hold_cost" not in chosen["outcomes"]
        assert len(chosen["outcomes"]) == 6 and chosen["version"] == 2
        assert request(port, "/api/desk/decide", data=hold) == chosen
        request(
            port, "/api/desk/decide", data=dict(hold, key="2" * 32, choice="protect"), status=409
        )
        summary = request(port, "/api/desk/history")["history"][0]
        assert summary["choice"] == "hold_cost" and summary["details"] == dict(
            seed=3701, pct=80, scenario="custom"
        )
        assert not private(summary)
