"""Each launcher should advertise only the pages it can actually serve."""
import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest
import lab  # noqa
from desk.web import Handler as Desk
from impact.web import Handler as Impact
from workbench.web import StudioHandler


@pytest.mark.parametrize("handler, pages", [
    (StudioHandler, ["studio", "adaptive"]),
    (Desk, ["studio", "adaptive", "desk"]),
    (Impact, ["studio", "adaptive", "desk", "impact"]),
])
def test_workspace_discovery(handler, pages):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
        worker.start()
        try:
            def read(path):
                conn = HTTPConnection(*server.server_address, timeout=10)
                try:
                    conn.request("GET", path)
                    response = conn.getresponse()
                    return response.status, response.read()
                finally:
                    conn.close()

            status, raw = read("/api/studio/status")
            assert status == 200 and json.loads(raw)["workspaces"] == pages
            for path in ["studio", "adaptive", "desk", "impact"]:
                status, page = read("/" + path + "/")
                if path in pages:
                    assert status == 200 and b"<html" in page
                else:
                    assert status == 404
        finally:
            server.shutdown()
            worker.join(2)
