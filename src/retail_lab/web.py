"""Loopback-only sandbox with a fixed, numeric request schema and no file uploads."""

from __future__ import annotations

import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from .engine import IDS, ROOT, RUNS, config, dump, execute, load, new_run, read

PUBLIC = ROOT / "docs"
STATIC = {"index.html", "app.js", "style.css", "catalog.json", "mark.svg"}
EVIDENCE = {
    "metrics.json",
    "validator.json",
    "run_manifest.json",
    "config.json",
    "solve.json",
    "baseline.json",
}


def payload(out):
    meta = out["meta"]
    return dict(
        **{k: v for k, v in out.items() if k != "meta"},
        run=meta["run_id"],
        wall=meta["wall_s"],
        seed=meta["seed"],
        n=meta["n"],
        profile=meta["profile"],
        code_hash=meta["code_hash"],
        data_hash=meta["data_hash"],
        params=read(RUNS / meta["run_id"] / meta["project"] / "config.json"),
    )


def solve_request(request):
    if not isinstance(request, dict) or set(request) != {"project", "params", "seed"}:
        raise ValueError("Sai dạng yêu cầu")
    pid = request["project"]
    if pid not in IDS or type(request["seed"]) != int or not 0 <= request["seed"] <= 2147483647:
        raise ValueError("Mã hoặc seed không hợp lệ")
    model, _ = load(pid)
    if type(request["params"]) != dict or set(request["params"]) - model.CONTROLS.keys():
        raise ValueError("Tham số không có trong danh sách")
    config(model, "small", request["params"])
    return payload(
        execute(pid, "small", request["seed"], new_run("demo"), request["params"], mode="demo")
    )


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host")
        return host in allowed and self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def do_GET(self):
        if not self.local():
            return self.respond(403, b"{}")
        path = urlsplit(self.path).path.lstrip("/") or "index.html"
        if path == "api/status":
            return self.respond(
                200,
                dump(
                    dict(
                        local=True,
                        projects=[
                            pid for pid in IDS if (ROOT / "projects" / pid / "model.py").exists()
                        ],
                    )
                ),
            )
        if (
            path in STATIC
            or path.startswith("evidence/")
            and all(p.isalnum() for p in path[9:-5].split("/"))
            and path.endswith(".json")
        ):
            target = PUBLIC / path
        elif path.startswith("runs/"):
            parts = path.split("/")
            if (
                len(parts) != 4
                or not parts[1].replace("_", "").isalnum()
                or parts[2] not in IDS
                or parts[3] not in EVIDENCE
            ):
                return self.respond(404, b"{}")
            target = ROOT / path
        else:
            return self.respond(404, b"{}")
        if not target.is_file():
            return self.respond(404, b"{}")
        kind = {".js": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml"}.get(
            target.suffix
        )
        self.respond(
            200, target.read_bytes(), kind or mimetypes.guess_type(target.name)[0] or "text/plain"
        )

    def do_POST(self):
        if not self.local() or self.path != "/api/run":
            return self.respond(403, b"{}")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096 or self.headers.get_content_type() != "application/json":
                raise ValueError("Yêu cầu JSON tối đa 4096 byte")
            reply = solve_request(json.loads(self.rfile.read(size)))
        except (KeyError, TypeError, ValueError, OverflowError) as e:
            return self.respond(400, dump({"error": str(e)[:180]}))
        except Exception as e:
            return self.respond(500, dump({"error": type(e).__name__ + " • xem nhật ký lượt chạy"}))
        self.respond(200, dump(reply))


def serve(port=8765, open_page=True):
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if open_page:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
