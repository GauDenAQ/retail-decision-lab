"""Match response policy and the authorized scripts in each local standalone document."""
import base64
import hashlib
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import re
from threading import Thread

from . import server


def test_standalone_script_policy():
    with ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as http:
        runner = Thread(target=http.serve_forever, args=(0.05,), daemon=True)
        runner.start()
        try:
            for section in server.STATIC:
                for name in ("", "index.html?view=1"):
                    connection = HTTPConnection("127.0.0.1", http.server_port, timeout=10)
                    try:
                        connection.request("GET", f"/{section}/{name}")
                        response = connection.getresponse()
                        assert response.status == 200
                        policy = response.getheader("Content-Security-Policy")
                        html = response.read().decode("utf8").replace("\r\n","\n")
                    finally:
                        connection.close()
                    directives = [p.strip() for p in policy.split(";")]
                    assert "frame-ancestors 'none'" in directives and "default-src 'self'" in directives
                    scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
                    rules = [d for d in directives if d.startswith("script-src ")]
                    expected = ["'sha256-" + base64.b64encode(hashlib.sha256(
                        s.encode("utf8")).digest()).decode() + "'" for s in scripts]
                    assert rules == (["script-src " + " ".join(expected)] if expected else [])
                    assert bool(scripts) == (section in server.SCRIPT_PINS)
        finally:
            http.shutdown()
            runner.join(5)
