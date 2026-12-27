"""Normal local client requests against an isolated server and temporary SQLite journal."""

from __future__ import annotations

import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from threading import Barrier, Thread
from uuid import uuid4

import pytest

from desk import web
from desk.ledger import Ledger
from desk.service import view
from dispatch.market import movements, revise

API = "/api/desk"
HERE = Path(__file__).resolve().parent
HIDDEN = {
    "outcomes",
    "gross",
    "spend",
    "realized",
    "demand",
    "truth",
    "rng",
    "u",
    "payload",
    "source",
    "record",
    "book",
    "methods",
    "proposed",
    "upstream",
}
METHODS = ("protect", "value", "incremental", "density", "rebuild", "candidate")


class Client:
    def __init__(self, port, store):
        self.port, self.store = port, store

    def call(self, route, value=None, expect=200):
        con = HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            base = f"http://127.0.0.1:{self.port}"
            headers = {
                "Origin": base,
                "Sec-Fetch-Site": "same-origin",
                "Content-Type": "application/json",
            }
            body = None if value is None else json.dumps(value, separators=(",", ":")).encode()
            con.request("GET" if not body else "POST", route, body=body, headers=headers)
            res = con.getresponse()
            data = res.read()
            assert res.status in ((expect,) if isinstance(expect, int) else expect), (
                res.status,
                data[:200],
            )
            assert res.getheader("Cache-Control") == "no-store"
            assert int(res.getheader("Content-Length")) == len(data)
            parsed = json.loads(data)
            if res.status != 200:
                assert set(parsed) == {"error"} and isinstance(parsed["error"], str)
            return parsed
        finally:
            con.close()

    def open(self, case_id):
        return self.call(API + "/case/" + case_id)

    def submit(self, decision, expect=200):
        return self.call(API + "/decide", decision, expect)

    def begin(self, recipe, tag=None, expect=200):
        return self.call(API + "/start", {"recipe": recipe, "key": tag or uuid4().hex}, expect)


@pytest.fixture
def client(tmp_path):
    path = tmp_path / "local.sqlite3"
    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.Handler) as local:
        local.db_path = path
        worker = Thread(target=local.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        worker.start()
        try:
            yield Client(local.server_port, path)
        finally:
            local.shutdown()
            worker.join(timeout=3)
            assert not worker.is_alive()


def labels(obj):
    if isinstance(obj, list):
        return any(labels(r) for r in obj)
    if isinstance(obj, dict):
        return bool(HIDDEN.intersection(obj)) or any(labels(r) for r in obj.values())
    return False


def pending(row):
    assert not labels(row)
    assert row["choice"] is row["decided"] is None and row["version"] == 1
    assert set(row) == {"id", "version", "created", "decided", "choice", "exercise"}
    assert set(row["exercise"]["plans"]) == set(METHODS)


def command(row, choice):
    return dict(id=row["id"], key=uuid4().hex, version=row["version"], choice=choice)


def test_two_independent_clients_only_one_final_choice(client):
    recipe = dict(seed=3701, scenario="combined")
    creation = uuid4().hex
    created = client.begin(recipe, creation)
    pending(created)
    public = client.call("/desk/examples/3701-combined.json")
    assert created["exercise"] == public and not labels(public)
    # Both readers have received version 1 when they make their choice.
    second = Client(client.port, client.store)
    i = created["id"]
    assert second.open(i) == client.open(i) == created
    assert not labels(client.call(API))
    requests = [command(created, "candidate"), command(created, "density")]
    together = Barrier(2, timeout=20)

    def post(j):
        together.wait()
        return (client, second)[j].submit(requests[j], expect=(200, 409))

    with ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(post, range(2)))
    (winner,) = [j for j, r in enumerate(replies) if "error" not in r]
    settled = replies[winner]
    denied = replies[1 - winner]
    assert not labels(denied) and settled["choice"] == requests[winner]["choice"]
    assert settled["version"] == 2 and settled["exercise"] == public
    assert settled["outcomes"] == client.call("/desk/examples/3701-combined-outcomes.json")
    assert client.open(i) == second.open(i) == settled
    # A contender denied while the server was busy must still fail after retry.
    second.submit(requests[1 - winner], 409)
    assert client.submit(requests[winner]) == settled
    assert client.begin(recipe, creation) == settled
    second.submit(dict(requests[winner], choice=requests[1 - winner]["choice"]), 409)
    assert client.open(i) == settled
    log = client.call(API)
    assert not labels(log) and len(log["history"]) == 1
    assert log["history"][0] == {
        k: settled[k] for k in ("created", "id", "version", "choice", "decided")
    }
    assert Ledger(client.store).verify() == 1


def compare_in_node(path, row):
    program = shutil.which("node")
    if not program:
        pytest.skip("Install Node to cross-check JavaScript and Python")
    checked = subprocess.run(
        [program, str(HERE / "bridge.cjs")],
        input=json.dumps(row).encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=30,
    )
    visible = json.loads(checked.stdout)
    saved = Ledger(path).get(row["id"])["payload"]
    book, record = saved["book"], saved["record"]
    # Removing all settlement labels from the caller's copy of the stored
    # record must leave every displayed planning field unchanged.
    projected = dict(record)
    projected.pop("methods")
    assert view(dict(saved, record=projected)) == row["exercise"]
    p = revise(book["original"], book["proposed"]["rows"], **record["change"])

    def expand(plan):
        details = {}
        for j, who in plan:
            o = p["offers"][j]
            i = o["client"]
            details[i] = [
                i,
                o["product"],
                o["region"],
                o["channel"],
                who,
                o["minutes"],
                o["gain"],
                o["reserve"],
            ]
        return details

    old = expand(p["prior"])
    charges = dict(zip(("dropped", "changed", "moved"), p["penalties"], strict=True))
    assert set(visible) == set(METHODS)
    for name, plan in record["policy"]["plans"].items():
        after = expand(plan)
        kinds = movements(p, plan)
        calculated = [
            dict(
                client=i,
                before=old.get(i),
                after=after.get(i),
                event=kinds[i],
                fee=charges.get(kinds[i], 0),
            )
            for i in sorted(kinds)
        ]
        assert visible[name] == calculated
        assert sum(e["fee"] for e in calculated) == record["methods"][name]["friction"]
    return visible


def test_custom_exclusion_and_second_case_do_not_share_labels(client):
    # No percentage withdrawal. Explicit exclusion is an operational stop.
    first = client.begin(
        dict(seed=3701, scenario="custom", pct=74, withdraw=0, absent=[1, 6], exclude=[0])
    )
    pending(first)
    plan = first["exercise"]
    assert plan["change"] == dict(pct=74, absent=[1, 6], blocked=[0])
    assert plan["original"]["rows"][0][0] == 0
    assert all(v["changes"]["withdrawn"] == 1 for v in plan["plans"].values())
    before = compare_in_node(client.store, first)
    for events in before.values():
        assert events[0]["event"] == "withdrawn" and events[0]["fee"] == 0
        assert events[0]["before"] and events[0]["after"] is None
    decision = client.submit(command(first, "value"))
    assert decision["exercise"] == plan
    assert compare_in_node(client.store, decision) == before
    assert not labels(client.call(API))
    # Rehearse exactly the same case with a new key after opening all labels in the first one.
    other = client.begin(plan["recipe"])
    assert first["id"] != other["id"]
    assert other["exercise"] == plan
    pending(other)
    pending(client.open(other["id"]))
    assert client.open(first["id"]) == decision
    assert Ledger(client.store).verify() == 2


@pytest.mark.parametrize("withdraw", [0, 100])
def test_no_budget_or_staff(client, withdraw):
    data = client.begin(
        dict(
            seed=3703,
            scenario="custom",
            pct=0,
            withdraw=withdraw,
            absent=list(range(8)),
            exclude=[0, 999],
        )
    )
    pending(data)
    e = data["exercise"]
    removed = set(e["change"]["blocked"])
    assert len(removed) == (1000 if withdraw else 2)
    count = sum(r[0] not in removed for r in e["original"]["rows"])
    assert e["reference"] == e["recommendation"] == "protect"
    for plan in e["plans"].values():
        assert plan["contacts"] == plan["reserve"] == plan["gain"] == 0
        assert plan["score"] == -600 * count and plan["changes"]["dropped"] == count
    decided = client.submit(command(data, "candidate"))
    assert decided["choice"] == "candidate"
    # Even a non-recommended plan must be honored if it was eligible.
    assert all(
        result == dict(gross=0, spend=0, realized=-600 * count)
        for result in decided["outcomes"].values()
    )
    compare_in_node(client.store, decided)


def test_invalid_business_commands_leave_pending_case(client):
    data = client.begin(dict(seed=3702, scenario="absence"))
    before = client.call(API)
    action = command(data, "rebuild")
    for version in (0, 2):
        client.submit(dict(action, version=version), 409)
    client.submit(dict(action, choice="cancel"), 400)
    client.submit(dict(action, id=uuid4().hex), 404)
    for override in (dict(version=1.0), dict(chosen="value"), dict(choice=None)):
        client.submit(dict(action, **override), 400)
    assert client.call(API) == before and client.open(data["id"]) == data
    assert client.submit(action)["version"] == 2
