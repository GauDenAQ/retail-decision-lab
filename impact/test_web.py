from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from threading import Thread

import pytest

from . import web


@pytest.fixture(scope="module")
def server():
    with ThreadingHTTPServer(("127.0.0.1", 0), web.Handler) as app:
        worker = Thread(target=app.serve_forever, daemon=True)
        worker.start()
        try:
            yield app.server_port
        finally:
            app.shutdown()
            worker.join(8)
            assert not worker.is_alive()


def call(server, path, code=200, method="GET", headers=None):
    client = HTTPConnection("127.0.0.1", server, timeout=18)
    try:
        client.request(method, path, headers=headers or {})
        reply = client.getresponse()
        data = reply.read()
        assert reply.status == code
        if code != 302:
            assert reply.getheader("Cache-Control") == "no-store"
            assert reply.getheader("X-Content-Type-Options") == "nosniff"
        return reply, data
    finally:
        client.close()


@pytest.mark.parametrize("page", ["impact/", "impact/index.html", "impact/solver.js",
                                 "impact/impact.css", "impact/app.js", "studio/", "desk/",
                                 "adaptive/", "studio/sandbox/", "mark.svg", ""])
def test_page(server, page):
    reply, data = call(server, "/" + page)
    assert data and "frame-ancestors 'none'" in reply.getheader("Content-Security-Policy")
    if page in ("impact/", "impact/index.html"):
        assert data.count(b'data-catalog="local"') == 1
    if page == "studio/":
        assert b'href="../impact/"' in data

def test_redirect(server):
    assert call(server, "/impact", 302)[0].getheader("Location") == "/impact/"


@pytest.mark.parametrize("seed", [8801, 8815, 8832])
def test_projection_separate_from_truth(server, seed):
    response, raw = call(server, f"/api/impact/case/{seed}")
    assert response.getheader("Content-Type").startswith("application/json")
    forecast = json.loads(raw)
    future = json.loads(call(server, f"/api/impact/outcomes/{seed}")[1])
    assert set(forecast) == {"budget", "seed", "version", "notice", "rows"}
    assert set(future) == set(forecast) - {"budget"}
    assert forecast["notice"] == future["notice"] == web.examples.NOTICE
    assert forecast["seed"] == future["seed"] == seed
    assert forecast["budget"] == 3_072_000
    assert len(forecast["rows"]) > 500
    for row, event in zip(forecast["rows"], future["rows"], strict=True):
        assert set(row) == {"T", "R", "t", "r", "margin", "id"}
        assert set(event) == {"future", "null", "shock", "u", "id"}
        assert row["id"] == event["id"]


@pytest.mark.parametrize("url", [
    "/api/impact", "/api/impact/case/8800", "/api/impact/case/8833",
    "/api/impact/case/8801?budget=8", "/api/impact/outcomes/08801", "/api/impact/case/88.1",
    "/api/impact/scores/8801", "/impact/examples/8801.json", "/impact/index.html/",
    "/impact/subfolder", "/impact/../studio/index.html"
])
def test_allowlist(server, url):
    call(server, url, 404)

def test_local_and_readonly(server):
    for headers in [{"Host": "unrelated.invalid"}, {"Origin": "https://unrelated.invalid"},
                    {"Sec-Fetch-Site": "cross-site"}]:
        call(server, "/api/impact/case/8801", 403, headers=headers)
    call(server, "/api/impact/case/8801", 405, "POST")
    with web.SOLVING:
        call(server, "/api/impact/case/8801", 409)


def test_error_closed(server, monkeypatch):
    monkeypatch.setattr(web.examples, "prepare", lambda _: {"error": float("nan")})
    assert "nan" not in call(server, "/api/impact/case/8802", 500)[1].decode().lower()
    assert not web.SOLVING.locked()


@pytest.mark.parametrize("port", [-1, 65536, 1.5, True, "123"])
def test_invalid_port(port):
    with pytest.raises(ValueError):
        web.serve(port, False)


def test_invalid_entry():
    with pytest.raises(ValueError):
        web.serve(open_page=False, start="other")
