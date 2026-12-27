"""Serve the original lab and Studio locally. Only named assets and numeric requests."""

from __future__ import annotations

import json
import re
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

from retail_lab.web import Handler, PUBLIC, solve_request
from retail_lab.engine import RUNS
from .registry import STUDIES, SCENARIOS, canonical
from .runner import key_valid, one

ASSETS = {
    "adaptive/index.html",
    "adaptive/adaptive.css",
    "adaptive/model.js",
    "adaptive/app.js",
    "adaptive/observations.csv",
    "adaptive/summary.json",
    "studio/index.html",
    "studio/studio.css",
    "studio/studio.js",
    "studio/data.json",
    "studio/sandbox/index.html",
    "studio/sandbox/sandbox.css",
    "studio/sandbox/solver.js",
    "studio/sandbox/ui.js",
}
TYPES = {
    ".csv": "text/csv",
    ".html": "text/html",
    ".css": "text/css",
    ".js": "text/javascript",
    ".json": "application/json",
}
ARTIFACT = re.compile(
    r"api/studio/files/(\d{8}T\d{6}Z_studio_(?:"
    + "|".join(STUDIES)
    + r")_[0-9a-f]{8})/(record\.json\.gz|run_manifest\.json)"
)
SOLVING = threading.Lock()


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Trùng khóa")
    return result


def fields(request):
    if not isinstance(request, dict) or set(request) != {"study", "seed", "scenario"}:
        raise ValueError("Invalid schema")
    if type(request["study"]) is not str or type(request["scenario"]) is not str:
        raise ValueError("Invalid request")
    key_valid(request["study"], request["seed"], request["scenario"])
    return request


class StudioHandler(Handler):
    workspaces = ("studio", "adaptive")
    server_version = "RetailDecisionLab"
    sys_version = ""
    timeout = 8

    def local(self):
        return (
            len(self.headers.get_all("Host", [])) == 1
            and len(self.headers.get_all("Origin", [])) <= 1
            and super().local()
        )

    def end_headers(self):
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def do_GET(self):
        if not self.local():
            return self.respond(403, b"{}")
        try:
            path = urlsplit(self.path).path.removeprefix("/")
        except ValueError:
            return self.respond(400, b"{}")
        if path in {"studio", "studio/sandbox", "adaptive"}:
            self.send_response(302)
            self.send_header("Location", "/" + path + "/")
            self.end_headers()
            return
        if path in {"studio/", "studio/sandbox/", "adaptive/"}:
            path += "index.html"
        if path in ASSETS:
            target = PUBLIC / path
            if not target.is_file():
                return self.respond(404, b"{}")
            return self.respond(200, target.read_bytes(), TYPES[target.suffix])
        if path == "api/studio/status":
            return self.respond(
                200,
                canonical(
                    dict(local=True, studio=True, studies=list(STUDIES), scenarios=SCENARIOS,
                         workspaces=list(self.workspaces))
                ),
            )
        match = ARTIFACT.fullmatch(path)
        if match:
            run, name = match.groups()
            f = RUNS / run / name
            if (
                not f.is_file()
                or not f.resolve().is_relative_to(RUNS.resolve())
                or f.stat().st_size > 8 * 1024**2
            ):
                return self.respond(404, b"{}")
            data = f.read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type", "application/gzip" if name.endswith(".gz") else "application/json"
            )
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()

    def do_POST(self):
        if (
            not self.local()
            or self.path not in {"/api/studio/run", "/api/run"}
            or self.headers.get("Sec-Fetch-Site", "same-origin") not in {"same-origin", "none"}
        ):
            return self.respond(403, b"{}")
        studio = self.path == "/api/studio/run"
        try:
            if (
                "Transfer-Encoding" in self.headers
                or len(self.headers.get_all("Content-Length", [])) != 1
                or self.headers.get_content_type() != "application/json"
            ):
                raise ValueError("Incorrect headers")
            size = int(self.headers["Content-Length"])
            if not 1 <= size <= 4096:
                raise ValueError("Invalid size")
            params = json.loads(self.rfile.read(size).decode("utf8"), object_pairs_hook=unique)
            if studio:
                fields(params)
        except (KeyError, TypeError, ValueError, UnicodeError, RecursionError):
            return self.respond(400, canonical(dict(error="Dữ liệu yêu cầu không hợp lệ.")))
        if not SOLVING.acquire(blocking=False):
            return self.respond(
                409, canonical(dict(error="Máy đang tính một lượt khác. Hãy thử lại sau."))
            )
        try:
            answer = one(**params) if studio else solve_request(params)
            body = canonical(answer)
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            if not studio:
                return self.respond(400, canonical(dict(error=str(exc)[:150])))
            return self.respond(
                500, canonical(dict(error="Lượt chạy chưa qua kiểm tra. Xem thư mục runs."))
            )
        except Exception:
            return self.respond(
                500,
                canonical(
                    dict(error="Không tính được. Kiểm tra môi trường và nhật ký trong runs.")
                ),
            )
        finally:
            SOLVING.release()
        self.respond(200, body)


def serve(port=8766, open_page=True):
    if not 0 <= port < 65536:
        raise ValueError("Port outside valid range")
    with ThreadingHTTPServer(("127.0.0.1", port), StudioHandler) as server:
        url = f"http://127.0.0.1:{server.server_port}/studio/"
        print(url, flush=True)
        if open_page:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
