"""Loopback-only UI preview. The synthetic pair lives in memory and never enters docs."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit

from .fixture import build

DOCS = Path(__file__).resolve().parents[2] / "docs"
BASE = "/adaptive/"
TAG = "DỮ LIỆU KIỂM THỬ GIAO DIỆN · KHÔNG DÙNG ĐỂ KẾT LUẬN"
ASSETS = {
    "/mark.svg": "image/svg+xml",
    BASE + "index.html": "text/html",
    BASE + "model.js": "text/javascript",
    BASE + "app.js": "text/javascript",
    BASE + "adaptive.css": "text/css",
}


def page(path, case):
    if path in ("/", BASE, BASE + "index.html"):
        html = (DOCS / "adaptive/index.html").read_text(encoding="utf8")
        html = html.replace("<title>", "<title>TEST · ").replace(
            '<div class="notice">',
            f'<div class="notice"><div class="wrap"><strong>{TAG}</strong></div>',
        )
        return "text/html", html.encode()
    if path in ASSETS:
        return ASSETS[path], (DOCS / path[1:]).read_bytes()
    if path == BASE + "observations.csv":
        return "text/csv", case["csv"].encode()
    if path == BASE + "summary.json":
        return "application/json", json.dumps(case["summary"], allow_nan=False).encode()
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", default=8817, type=int)
    args = p.parse_args()
    case = build()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ("/", "/adaptive"):
                self.send_response(302)
                self.send_header("Location", BASE)
                self.end_headers()
                return
            asset = page(path, case)
            if not asset:
                self.send_error(404)
                return
            mime, data = asset
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            return

    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(TAG, flush=True)
        print("http://127.0.0.1:%d/adaptive/" % server.server_port, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
