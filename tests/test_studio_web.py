"""Loopback smoke tests via a real listening socket, plus adverse input cases."""

import gzip
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import threading
import pytest

import lab  # noqa: F401
from workbench import web
from workbench.registry import STUDIES


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    patch = pytest.MonkeyPatch()
    root = tmp_path_factory.mktemp("run")

    def new(prefix):
        d = root / ("20261227T035824Z_" + prefix + "_13e69a17")
        d.mkdir()
        return d

    patch.setattr(web, "RUNS", root)
    patch.setattr("workbench.runner.new_run", new)
    with ThreadingHTTPServer(("127.0.0.1", 0), web.StudioHandler) as s:
        bg = threading.Thread(target=s.serve_forever, daemon=True)
        bg.start()

        def request(path, body=None, **headers):
            c = HTTPConnection(*s.server_address, timeout=30)
            headers.setdefault("Content-Type", "application/json")
            try:
                if isinstance(body, dict):
                    body = json.dumps(body)
                c.request("GET" if body is None else "POST", path, body, headers)
                res = c.getresponse()
                return res.status, res.read(), res.headers
            finally:
                c.close()

        try:
            yield request
        finally:
            s.shutdown()
            bg.join(timeout=5)
            patch.undo()


def test_site(server):
    for url in [
        "/",
        "/index.html",
        "/studio/",
        "/studio/sandbox/",
        "/app.js",
        "/catalog.json",
        "/mark.svg",
    ] + ["/" + f for f in web.ASSETS]:
        status, body, h = server(url)
        assert status == 200 and body
        assert "frame-ancestors 'none'" in h["Content-Security-Policy"]
        assert h["X-Content-Type-Options"] == "nosniff"
    assert json.loads(server("/api/status")[1])["local"]
    status, body, _ = server("/api/studio/status")
    assert status == 200 and json.loads(body)["studies"] == list(STUDIES)
    assert server("/studio")[0] == 302


@pytest.mark.parametrize(
    "path",
    [
        "/STATUS.json",
        "/api/studio/files/x/record.json.gz",
        "/studio/../STATUS.json",
        "/studio/sandbox/ui.js/other",
        "/studio/%2e%2e/README.md",
        "/runs/README.md",
        "/studio/not-there",
    ],
)
def test_file_boundaries(server, path):
    assert server(path)[0] == 404


@pytest.mark.parametrize(
    "headers,expected",
    [
        ({"Origin": "https://example.org"}, 403),
        ({"Host": "demo.invalid"}, 403),
        ({"Sec-Fetch-Site": "cross-site"}, 403),
        ({"Content-Type": "text/plain"}, 400),
    ],
)
def test_request_origin(server, headers, expected):
    assert (
        server("/api/studio/run", dict(study="retention", seed=15, scenario="base"), **headers)[0]
        == expected
    )


@pytest.mark.parametrize(
    "body",
    [
        "",
        "{" * 5,
        "a" * 4097,
        '{"seed":1,"seed":2,"study":"capital","scenario":"base"}',
        {"study": "xx", "scenario": "base", "seed": 42},
        {"study": "capital", "scenario": 0, "seed": 1},
        {"study": "retention", "scenario": "base", "seed": True},
        {"study": "inventory", "scenario": [], "seed": 1},
        {"study": "coordination", "scenario": "base", "seed": 1, "extra": []},
        [],
        "null",
    ],
)
def test_malformed(server, body):
    if isinstance(body, list):
        body = json.dumps(body)
    assert server("/api/studio/run", body)[0] == 400


def test_solver_busy(server):
    with web.SOLVING:
        assert server("/api/studio/run", dict(study="portfolio", seed=2, scenario="base"))[0] == 409


@pytest.mark.parametrize("name", list(STUDIES))
def test_run_and_evidence(server, name):
    status, body, _ = server("/api/studio/run", dict(study=name, seed=42, scenario="shift"))
    assert status == 200, body[:200]
    obj = json.loads(body)
    assert obj["manifest"]["exit_code"] == 0
    prefix = "/api/studio/files/" + obj["run_id"] + "/"
    result, gz, h = server(prefix + "record.json.gz")
    assert result == 200 and h["Content-Type"] == "application/gzip"
    r = json.loads(gzip.decompress(gz))["record"]
    assert r["methods"] == obj["record"]["methods"]
    assert json.loads(server(prefix + "run_manifest.json")[1]) == obj["manifest"]
    assert server(prefix + "failure.json")[0] == 404
