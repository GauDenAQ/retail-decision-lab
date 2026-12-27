"""Serve generated cases to the browser, limited to the public training seeds."""

import argparse
from http.server import ThreadingHTTPServer
import json
import re
import webbrowser

from desk.web import Handler as Desk
from workbench.web import PUBLIC, SOLVING, TYPES
from . import examples

ASSETS = frozenset({"index.html", "app.js", "solver.js", "impact.css"})
ROUTE = re.compile(r"/api/impact/(case|outcomes)/(88(?:0[1-9]|[12][0-9]|3[0-2]))")


def asset(name):
    folder = PUBLIC / "impact"
    file = folder / name
    if name not in ASSETS or not file.is_file() or file.resolve() != file:
        raise FileNotFoundError
    payload = file.read_bytes()
    if name == "index.html":
        anchor = b'<html lang="vi">'
        if payload.count(anchor) != 1:
            raise ValueError("Page version mismatch")
        payload = payload.replace(anchor, b'<html lang="vi" data-catalog="local">')
    return payload, TYPES[file.suffix]


class Handler(Desk):
    workspaces = Desk.workspaces + ("impact",)

    def do_GET(self):
        if not self.path.startswith(("/api/impact", "/impact")):
            return super().do_GET()
        if not self.local():
            return self.fail(403, "Chỉ sử dụng trên máy này.")
        if self.path == "/impact":
            self.send_response(302)
            self.send_header("Location", "/impact/")
            self.end_headers()
            return
        if self.path.startswith("/impact/"):
            try:
                payload, mime = asset(self.path[8:] or "index.html")
            except (OSError, ValueError):
                return self.fail(404, "Không tìm thấy trang.")
            return self.respond(200, payload, mime)

        if not self.allowed():
            return self.fail(403, "Chỉ sử dụng trên máy này.")
        match = ROUTE.fullmatch(self.path)
        if not match:
            return self.fail(404, "Không có danh mục này.")
        kind, seed = match.groups()
        func = examples.prepare if kind == "case" else examples.outcomes
        if not SOLVING.acquire(timeout=1):
            return self.fail(409, "Máy đang xử lý danh mục khác.")
        try:
            payload = json.dumps(func(int(seed)), allow_nan=False, ensure_ascii=False,
                                 separators=(",", ":")).encode("utf8")
        except Exception:
            payload = None
        finally:
            SOLVING.release()
        if payload is None:
            return self.fail(500, "Không tạo được dữ liệu mô phỏng.")
        return self.respond(200, payload)

    def do_POST(self):
        if self.path.startswith(("/api/impact", "/impact")):
            return self.fail(405, "Chỉ hỗ trợ GET.")
        return super().do_POST()


def serve(port=0, open_page=True, *, start="impact"):
    if type(port) is not int or not 0 <= port < 65536 or start not in ("impact", "studio", "desk"):
        raise ValueError("Invalid entry")
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/{start}/"
        print(url, flush=True)
        if open_page:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    print(examples.NOTICE, flush=True)
    return serve(args.port, not args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
