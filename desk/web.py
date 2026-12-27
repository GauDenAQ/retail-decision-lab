"""Extend the Studio loopback server with strictly synthetic exercises."""

import re
from http.server import ThreadingHTTPServer
import json
import webbrowser

from .service import SCENARIO, PUBLIC_SEEDS, Exercises, DEFAULT_PATH, Invalid
from dispatch.market import canonical
from workbench.web import StudioHandler, SOLVING, unique, PUBLIC, TYPES
from .ledger import Missing, Conflict

CASES = re.compile(r"/api/desk/case/([a-f0-9]{32})")
PAGES = {"index.html", "desk.css", "audit.js", "app.js"}
PAGES.update(
    f"examples/{seed}-{case}{postfix}.json"
    for seed in PUBLIC_SEEDS
    for case in SCENARIO
    for postfix in ("", "-outcomes")
)
MUTATE = {"/api/desk/start", "/api/desk/decide"}


class Handler(StudioHandler):
    workspaces = StudioHandler.workspaces + ("desk",)

    def allowed(self):
        sites = self.headers.get_all("Sec-Fetch-Site", [])
        return (
            self.local() and len(sites) <= 1 and (not sites or sites[0] in ("same-origin", "none"))
        )

    def fail(self, status, reason):
        self.close_connection = True
        return self.respond(status, canonical(dict(error=reason)))

    def do_GET(self):
        path = self.path
        if not (path.startswith("/api/desk") or path.startswith("/desk")):
            return super().do_GET()
        if not self.local():
            return self.fail(403, "Sai địa chỉ.")
        if path == "/desk":
            self.send_response(302)
            self.send_header("Location", "/desk/")
            self.end_headers()
            return
        if path.startswith("/desk/"):
            name = path[6:] or "index.html"
            folder = (PUBLIC / "desk").resolve()
            file = folder / name
            if name not in PAGES or not file.is_file() or not file.resolve().is_relative_to(folder):
                return self.fail(404, "Không có trang này.")
            return self.respond(200, file.read_bytes(), TYPES[file.suffix])
        if not self.allowed():
            return self.fail(403, "Chỉ dùng trên máy này.")
        item = CASES.fullmatch(path)
        if item:
            return self.apply("get", item.group(1))
        if path == "/api/desk":
            return self.apply("history")
        if path == "/api/desk/history":
            return self.apply("recent")
        return self.fail(404, "Không có dữ liệu.")

    def do_POST(self):
        if not self.path.startswith("/api/desk"):
            return super().do_POST()
        if (
            not self.allowed()
            or self.path not in MUTATE
            or len(self.headers.get_all("Origin", [])) != 1
        ):
            return self.fail(403, "Chỉ dùng trên máy này.")
        try:
            if (
                "Transfer-Encoding" in self.headers
                or len(self.headers.get_all("Content-Length", [])) != 1
                or len(self.headers.get_all("Content-Type", [])) != 1
                or self.headers.get_content_type() != "application/json"
                or not re.fullmatch(r"[1-9][0-9]{0,3}", self.headers["Content-Length"])
            ):
                raise ValueError
            size = int(self.headers["Content-Length"])
            if size > 2048:
                raise ValueError
            data = self.rfile.read(size)
            if len(data) != size:
                raise ValueError
            body = json.loads(data.decode("utf8"), object_pairs_hook=unique)
        except (ValueError, TypeError, RecursionError, OSError):
            return self.fail(400, "Yêu cầu không hợp lệ.")
        return self.apply(self.path.rsplit("/", 1)[1], body)

    def apply(self, method, *args):
        mutating = self.path in MUTATE
        if mutating and not SOLVING.acquire(blocking=False):
            return self.fail(409, "Đang tính lượt khác. Vui lòng thử lại.")
        try:
            service = Exercises(getattr(self.server, "db_path", DEFAULT_PATH))
            status, payload = 200, canonical(getattr(service, method)(*args))
        except Invalid:
            status, payload = 400, "Kiểm tra lại các tham số."
        except Missing:
            status, payload = 404, "Không tìm thấy lượt này."
        except Conflict:
            status, payload = 409, "Lượt đã thay đổi. Hãy mở lại trong lịch sử."
        except Exception:
            status, payload = 500, "Chưa thể kiểm chứng lượt này. Kiểm tra sổ và phiên bản mã trên máy."
        finally:
            if mutating:
                SOLVING.release()
        if status != 200:
            return self.fail(status, payload)
        return self.respond(status, payload)


def serve(port=0, open_page=True, *, start="desk"):
    if type(port) is not int or not 0 <= port < 65536 or start not in ("desk", "studio"):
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
