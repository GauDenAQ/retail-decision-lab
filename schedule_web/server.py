"""Serve the static and live schedule workspaces over loopback only."""
from __future__ import annotations

from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit
import webbrowser

from atm_view import build as refill
from impact.web import Handler as Impact
from schedule_web import shift
from scheduling_app.rules import BadConfig, config
from workbench.web import SOLVING, TYPES, unique


ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "docs" / "scheduling"
ASSETS = ("index.html", "app.css", "app.js", "cases.js", "model.js")
RECIPE = frozenset(("seed", "profile", "scenario", "budget_pct", "capacity_pct", "seconds"))
API = "/api/scheduling/run"
SHIFT = "/api/shift/run"
STATIC = {
    "stress": ("index.html", "stress.css", "data.js", "app.js"),
    "practice": ("index.html", "practice.css", "exercises.js", "model.js", "app.js"),
    "reserve": ("index.html", "app.css", "data.js", "model.js", "app.js"),
    "shift": ASSETS,
    "roster": ("index.html",),
    "replay": ("index.html",),
    "scale": ASSETS,
    "appointments": ("index.html", "app.css", "signals.js", "model.js", "outcomes.js", "app.js"),
}


# Standalone, checked-in HTML must run without script-src 'unsafe-inline'.
# Keep the general server policy for every other workspace.
SCRIPT_PINS = {
    "replay": ("sha256-/F4tPdbhGrGW5ezPoLS5Rmpmue8Frnf49IDdf0NPGCQ=",
               "sha256-pCaMP3AP7K4tKXCXdPJqDiPdatkhRP4VTnMJIfELYNY="),
    "roster": ("sha256-/HrPrEYxLq0Z7Vo54xiCRBZkAYnrhbSx2g1qKSpzdiM=",),
}


def parse(data):
    request = json.loads(data.decode("utf8"), object_pairs_hook=unique)
    if type(request) is not dict or request.keys() != RECIPE:
        raise ValueError("Expected exactly six recipe fields")
    if type(request["budget_pct"]) is not int:
        raise ValueError("Expected an explicit budget percentage")
    return config(**request)


def compute(recipe, *, is_shift=False):
    """Use fresh thread limits without mutating the HTTP process or its environment."""
    env = os.environ.copy()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[k] = "1"
    creation = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    command = ["schedule_web.shift", "--solve"] if is_shift else ["schedule_web.worker"]
    reply = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "-m", *command],
        cwd=ROOT, env=env, check=True, timeout=90,
        input=json.dumps(recipe, allow_nan=False).encode(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, **creation,
    )
    if len(reply.stdout) >= 4 * 1024**2:
        raise ValueError("Oversized response")
    body = json.loads(reply.stdout, object_pairs_hook=unique)
    if is_shift:
        if type(body) is not dict:
            raise ValueError("Expected a shift record")
        shift.verify_result(body, recipe, audit=False)
        return reply.stdout
    if (type(body) is not dict or body.keys() != {"summary", "problem", "plans"}
            or body["summary"]["recipe"] != recipe):
        raise ValueError("Response mismatch")
    return reply.stdout


def solve(recipe):
    return compute(recipe)


class Handler(Impact):
    workspaces = Impact.workspaces + ("scheduling", *STATIC, "refill")

    def send_header(self, keyword, value):
        if keyword.lower() == "content-security-policy":
            path = urlsplit(self.path).path
            for workspace, pins in SCRIPT_PINS.items():
                if path in (f"/{workspace}/", f"/{workspace}/index.html"):
                    value += "; script-src " + " ".join(f"'{pin}'" for pin in pins)
                    break
        return super().send_header(keyword, value)

    def respond(self, status, body, kind="application/json"):
        # The browser may leave the page before a long calculation ends.
        # At this point the compute slot has already been released.
        try:
            return super().respond(status, body, kind)
        except ConnectionError:
            self.close_connection = True

    def auxiliary(self, section, raw_path):
        if not self.allowed():
            return self.fail(403, "Chỉ dùng trên máy này.")
        if raw_path == "/"+section:
            self.send_response(302)
            self.send_header("Location", "/"+section+"/")
            self.end_headers()
            return
        name = raw_path.removeprefix("/"+section+"/") or "index.html"
        if name not in STATIC[section]:
            return self.fail(404, "Không tìm thấy nội dung.")
        path = ROOT / "docs" / section / name
        if path.resolve() != path or not path.is_file():
            return self.fail(404, "Không tìm thấy nội dung.")
        return self.respond(200, path.read_bytes(), TYPES[path.suffix])

    def do_GET(self):
        raw_path = urlsplit(self.path).path
        if raw_path == "/refill" or raw_path.startswith("/refill/"):
            if not self.allowed():
                return self.fail(403, "Chỉ dùng trên máy này.")
            if raw_path == "/refill":
                self.send_response(302)
                self.send_header("Location", "/refill/")
                self.end_headers()
                return
            item = refill.asset(raw_path)
            if item is None:
                return self.fail(404, "Không tìm thấy nội dung.")
            return self.respond(200, item.read_bytes(), TYPES[item.suffix])
        for section in STATIC:
            if raw_path == "/"+section or raw_path.startswith("/"+section+"/"):
                return self.auxiliary(section, raw_path)
        if not self.path.startswith(("/scheduling", "/api/scheduling", "/api/shift")):
            return super().do_GET()
        if not self.allowed():
            return self.fail(403, "Chỉ dùng trên máy này.")
        if self.path.startswith("/api/"):
            return self.fail(405, "Chỉ nhận yêu cầu tính bằng POST.")
        path = urlsplit(self.path).path
        if path == "/scheduling":
            self.send_response(302)
            self.send_header("Location", "/scheduling/?local=1")
            self.end_headers()
            return
        name = path.removeprefix("/scheduling/") or "index.html"
        if name not in ASSETS:
            return self.fail(404, "Không tìm thấy nội dung.")
        file = UI / name
        if file.resolve() != file or not file.is_file():
            return self.fail(404, "Không tìm thấy nội dung.")
        return self.respond(200, file.read_bytes(), TYPES[file.suffix])

    def do_POST(self):
        if not self.path.startswith(("/api/scheduling", "/scheduling", "/api/shift", "/shift")):
            return super().do_POST()
        is_shift = self.path == SHIFT
        request_type = "shift" if is_shift else "schedule"
        if (not self.allowed() or self.path not in (API, SHIFT) or len(self.headers.get_all("Origin", [])) != 1
                or self.headers.get_all("X-RDL-Request", []) != [request_type]):
            return self.fail(403, "Chỉ nhận yêu cầu từ trang lập lịch trên máy này.")
        try:
            size = self.headers.get_all("Content-Length", [])
            if ("Transfer-Encoding" in self.headers or "Content-Encoding" in self.headers
                    or len(size) != 1 or not re.fullmatch(r"[1-9][0-9]{0,3}", size[0])
                    or int(size[0]) > 2048 or len(self.headers.get_all("Content-Type", [])) != 1
                    or self.headers.get_content_type() != "application/json"):
                raise ValueError
            data = self.rfile.read(int(size[0]))
            if len(data) != int(size[0]):
                raise ValueError
            recipe = shift.parse(data) if is_shift else parse(data)
        except (ValueError, TypeError, BadConfig, OSError, RecursionError):
            return self.fail(400, "Kiểm tra tình huống, hạt và quy mô." if is_shift else "Kiểm tra sáu thông số của kịch bản.")
        if not SOLVING.acquire(blocking=False):
            return self.fail(409, "Hãy chờ lượt đang tính kết thúc.")
        try:
            try:
                payload = compute(recipe, is_shift=True) if is_shift else solve(recipe)
            finally:
                SOLVING.release()
        except subprocess.TimeoutExpired:
            return self.fail(504, "Đã dừng sau 90 giây.")
        except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):
            return self.fail(500, "Không xác minh được lịch. Thử lại bằng dòng lệnh.")
        return self.respond(200, payload)


def serve(port=0, open_page=True, *, start="scheduling"):
    paths = {"scheduling": "scheduling/?local=1", "studio": "studio/", "home": ""}
    if type(port) is not int or not 0 <= port < 65536 or start not in paths:
        raise ValueError("Invalid entry")
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/" + paths[start]
        print(url, flush=True)
        if open_page:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
