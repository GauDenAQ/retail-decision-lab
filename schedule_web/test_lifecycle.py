"""Use the real HTTP stack to check when the compute slot becomes available."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from queue import Queue
from subprocess import TimeoutExpired
from threading import Event, Thread

import pytest

from . import publish, server

RECIPE = dict(profile="smoke", seed=13601, scenario="exchange", budget_pct=100,
              capacity_pct=100, seconds=0)


@pytest.fixture
def api():
    class Observe(server.Handler):
        def respond(self, status, data, *args, **kwargs):
            seen.put((status, server.SOLVING.locked()))
            return super().respond(status, data, *args, **kwargs)

    seen = Queue()
    with ThreadingHTTPServer(("127.0.0.1", 0), Observe) as http:
        worker = Thread(target=http.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        def run():
            client = HTTPConnection(*http.server_address, timeout=10)
            headers = {"X-RDL-Request": "schedule", "Content-Type": "application/json",
                       "Origin": f"http://127.0.0.1:{http.server_port}"}
            try:
                client.request("POST", server.API, json.dumps(RECIPE), headers)
                reply = client.getresponse()
                data = json.loads(reply.read())
                status, held = seen.get(timeout=3)
                assert status == reply.status and isinstance(data, dict)
                return status, held
            finally:
                client.close()
        try:
            yield run
        finally:
            http.shutdown()
            worker.join(timeout=3)
            assert not worker.is_alive() and not server.SOLVING.locked()


@pytest.mark.parametrize("error,expected", [(TimeoutExpired("worker", 90), 504),
                                              (ValueError("mismatch"), 500), (OSError(), 500)])
def test_failure_then_next_request(api, monkeypatch, error, expected):
    def fail_once(recipe):
        assert server.SOLVING.locked()
        raise error
    monkeypatch.setattr(server, "solve", fail_once)
    assert api() == (expected, False)
    monkeypatch.setattr(server, "solve", lambda _: b"{}")
    assert api() == (200, False)


def test_one_worker_and_busy_reply(api, monkeypatch):
    ready, finish = Event(), Event()
    def working(recipe):
        assert recipe == RECIPE and server.SOLVING.locked()
        ready.set()
        assert finish.wait(6)
        return b"{}"
    monkeypatch.setattr(server, "solve", working)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(api)
        try:
            assert ready.wait(4)
            assert api() == (409, True)
        finally:
            finish.set()
        assert first.result(timeout=5) == (200, False)


@pytest.mark.parametrize("error", [BrokenPipeError, ConnectionResetError, ConnectionAbortedError])
def test_navigation_during_response(monkeypatch, error):
    def disconnect(*args):
        raise error()
    monkeypatch.setattr(server.Impact, "respond", disconnect)
    request = object.__new__(server.Handler)
    request.close_connection = False
    request.respond(200, b"{}")
    assert request.close_connection


def test_home_and_studio_entries(monkeypatch):
    import studio
    opened = []
    monkeypatch.setattr(server, "serve", lambda port, launch, start: opened.append((port, launch, start)))
    for name in ("home", "scheduling"):
        studio.main(["serve", "--no-browser", "--port", "0", "--start", name])
    studio.main(["serve"])
    assert opened == [(0, False, "home"), (0, False, "scheduling"), (8766, True, "studio")]
    assert server.Handler.workspaces == (
        "studio", "adaptive", "desk", "impact", "scheduling", "stress", "practice",
        "reserve", "shift", "roster", "replay", "scale", "appointments", "refill",
    )
    assert (server.ROOT / "Open_Lab.cmd").read_text(encoding="ascii").count("--start home") == 2
    publish.publish()
