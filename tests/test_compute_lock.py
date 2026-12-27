"""Observe the shared lock before any response byte is sent on a real socket."""

from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from queue import Queue
from threading import Thread
from types import SimpleNamespace

import pytest

import lab  # noqa: F401
from desk import web as desk
from impact import web as impact
from workbench import web as studio

ROUTES = {
    "/api/impact/case/8801": (impact.examples, "prepare", None),
    "/api/studio/run": (studio, "one", {"study": "retention", "seed": 3101, "scenario": "base"}),
    "/api/run": (studio, "solve_request", {"project": "P01", "seed": 42, "params": {}}),
    "/api/desk/start": (desk, "start", {"key": "a"*32, "recipe": {}}),
    "/api/desk/decide": (desk, "decide", {"key": "a"*32, "id": "b"*32, "version": 1, "choice": "hold"}),
}


@pytest.fixture(scope="module")
def socket_server():
    class Probe(impact.Handler):
        def respond(self, status, body, *args, **kwargs):
            self.server.observed.put((self.path, status, studio.SOLVING.locked()))
            return super().respond(status, body, *args, **kwargs)

        def finish(self):
            try:
                super().finish()
            finally:
                self.server.done.put(self.path)

    with ThreadingHTTPServer(("127.0.0.1", 0), Probe) as server:
        server.observed = Queue()
        server.done = Queue()
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join(5)
            assert not worker.is_alive()


def request(server, path, data):
    headers = {"Origin": f"http://127.0.0.1:{server.server_port}", "Content-Type": "application/json"}
    client = HTTPConnection(*server.server_address, timeout=8)
    try:
        client.request("GET" if data is None else "POST", path,
                       None if data is None else json.dumps(data), headers)
        response = client.getresponse()
        result = json.loads(response.read())
        # Isolate this test from the next handler, even when testing the buggy code.
        # The response observation above has already happened before any I/O.
        assert server.done.get(timeout=5) == path
        return response.status, result
    finally:
        client.close()


@pytest.mark.parametrize("path", ROUTES)
@pytest.mark.parametrize("mode", ["success", "failed", "invalid", "encoding", "busy"])
def test_compute_ends_before_response(socket_server, monkeypatch, path, mode):
    module, name, data = ROUTES[path]
    lock = studio.SOLVING
    assert lock is desk.SOLVING is impact.SOLVING and not lock.locked()
    calls = []

    class Observed(dict):
        def items(self):
            calls.append(("encoding", lock.locked()))
            return super().items()

    def compute(*args, **kwargs):
        calls.append(("compute", lock.locked()))
        if mode == "failed":
            raise RuntimeError("internal detail")
        if mode == "invalid":
            raise desk.Invalid("invalid value") if module is desk else ValueError("invalid value")
        return Observed(result=float("nan") if mode == "encoding" else 42)

    if module is desk:
        service = SimpleNamespace(**{name: compute})
        monkeypatch.setattr(desk, "Exercises", lambda _: service)
    else:
        monkeypatch.setattr(module, name, compute)
    if mode == "busy":
        with lock:
            code, body = request(socket_server, path, data)
            assert socket_server.observed.get(timeout=2) == (path, 409, True)
            assert code == 409 and "error" in body and not calls and lock.locked()
        return

    code, body = request(socket_server, path, data)
    expected = 500
    if mode == "success":
        expected = 200
    elif (mode == "invalid" and module is desk) or (
        mode in ("invalid", "encoding") and path == "/api/run"
    ):
        expected = 400
    assert code == expected
    if mode == "success":
        assert body == {"result": 42}
    else:
        assert "error" in body
    assert "internal detail" not in str(body)
    assert calls == ([("compute", True), ("encoding", True)] if mode in ("success", "encoding")
                     else [("compute", True)])
    assert socket_server.observed.get(timeout=2) == (path, code, False)
    assert not lock.locked()


@pytest.mark.parametrize("path", ["/api/desk/start", "/api/desk/decide"])
@pytest.mark.parametrize(("error", "code"), [(desk.Missing, 404), (desk.Conflict, 409)])
def test_desk_domain_errors_release_own_lock(socket_server, monkeypatch, path, error, code):
    _, name, data = ROUTES[path]
    seen = []

    def compute(body):
        seen.append(studio.SOLVING.locked())
        raise error

    service = SimpleNamespace(**{name: compute})
    monkeypatch.setattr(desk, "Exercises", lambda _: service)
    status, body = request(socket_server, path, data)
    assert status == code and "error" in body and seen == [True]
    assert socket_server.observed.get(timeout=2) == (path, code, False)
    assert not studio.SOLVING.locked()
