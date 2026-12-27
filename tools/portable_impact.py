"""Reproduce the self-contained v2.3 edition with three pre-trained scenarios."""

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from tools import portable_desk as prior
from tools.offline import build as core
from tools.offline.build import need, once, section

VERSION = "v2.3 · Thử nghiệm giữ chân"
PREVIOUS = "57660e454d85957030a117b98b1215674d61559bab7150a526de159951dc682d"
LOCK = {
    "app.js": "1f5c0888e6754aff97a290ad825c5093a0ae39bb8624be8ec399751259d184e8",
    "examples/8801-outcomes.json": "b1fd17f2b53629c1247ac200a6c1ea63514b3c4c7aa8082b6872aa8b5ff854c7",
    "examples/8801.json": "891b0e079e0d4a8660627a6c1d1f0db8934697fb2be150009713e9baf7d6fd19",
    "examples/8802-outcomes.json": "867c025699fa34e30b12ffff568376470d647b416a239d1e89b834c451d7b6a0",
    "examples/8802.json": "560edabcd4c5b2ebfc33c2fe61127686eeadc640846835704ab9d5cee60ffc63",
    "examples/8803-outcomes.json": "b2aeba945cc61bc6ba5a471f02018e0b33553e5a5a3f34cfc82243345052d6b4",
    "examples/8803.json": "05f9c4baaf26d1b83439a1c7d9f423ca42461258c582870be9b0912608d98b92",
    "impact.css": "cd696c0bcc1a6cfe2fcf388c3c84ca4268fb0528b123d6c32478378259014026",
    "index.html": "aaf7a30afcc0005361bce5d081d33356955bab97f4e305eaf00837349c523338",
    "solver.js": "acf59b92271df427d2b9ec5a16e811a9be8b154532061b76f389a3018b96b82d"
}
PAGE = "impact/index.html"
SAMPLES = [f"{i}{t}" for i in (8801,8802,8803) for t in ("","-outcomes")]


def read(docs):
    base = (Path(docs) / "impact").absolute()
    actual = {k.relative_to(base).as_posix() for k in base.rglob("*")
              if not k.is_dir() or k.is_symlink()}
    need(actual == set(LOCK), "Impact files changed")
    src = {}
    for name, digest in LOCK.items():
        path = base / name
        need(path.resolve() == path and path.is_file(), "Missing or redirected asset")
        raw = path.read_bytes().replace(b"\r\n",b"\n")
        need(sha256(raw).hexdigest() == digest, f"Different source {name}")
        src[name] = raw.decode("utf8")
    return src


def scripts(src):
    data = {k:src[f"examples/{k}.json"] for k in SAMPLES}
    packed = json.dumps(data, separators=(",",":"), ensure_ascii=True)
    loader = 'window.ImpactExamples = ' + packed + ';'

    app = section(src["app.js"], "    if (offline) return offline[name];",
                  "  function clearResults()", "    return JSON.parse(offline[name]);\n  }\n")
    app = once(app, 'const local = !offline && document.documentElement.dataset.catalog === "local";',
               "const local = false;")
    result = [src["solver.js"], loader, app]
    need(not re.search(r"</script|<!--|<script", "\n".join(result), re.I), "Unsafe script")
    return result


def page(src, icon):
    js = scripts(src)
    content = src["index.html"]
    content = section(content, '<meta http-equiv="Content-Security-Policy"', "<title>",
                      f'<meta http-equiv="Content-Security-Policy" content="{core.policy(js)}">\n')
    content = once(content, "</title>"," · Ngoại tuyến</title>")
    content = section(content, '<link rel="stylesheet"', "</head>",
                      "<style>" + src["impact.css"] + "</style>\n")
    content = once(content, "../mark.svg", icon)
    content = section(content, '\n<a href="https://github.com/', '</nav>', "")
    content = section(content, ' <a href="https://github.com/', '</p>\n</details>', "")
    return once(content, "</body>", "\n".join(f"<script>{s}</script>" for s in js) + "\n</body>")

def verify(files, src, icon):
    html = files[PAGE].decode("utf8")
    parser = core.Links()
    parser.feed(html)
    parser.close()
    js = re.findall(r"<script>(.*?)</script>", html, re.S)
    need(js == scripts(src) and html.count("<script") == 3, "Changed algorithm or examples")
    need(re.findall(r"<style>(.*?)</style>", html, re.S) == [src["impact.css"]], "Changed styles")
    need(parser.csp == [core.policy(js)] and core.NOTICE in html, "Missing CSP or notice")
    for link in parser.links:
        core.route(PAGE, link, files, {PAGE:parser.ids}, icon)
    need(files[prior.STUDIO].count(b'href="../impact/index.html"') == 1, "Missing practice route")
    need(not re.search(r"(?i)(?:https?|file)://|/api/|location\.|localhost|@import|\burl\s*\("
                       r"|\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|eval|"
                       r"localStorage|sessionStorage|indexedDB|serviceWorker)\b", html), "Network dependency")
    need(html == page(src, icon), "Modified page")


def payload(docs=core.DOCS):
    files = prior.payload(docs)
    need(files[prior.SUMS] == prior.manifest(files) and
         sha256(files[prior.SUMS]).hexdigest() == PREVIOUS, "Earlier package differs from 2.2")
    icon = core.ICON + b64encode((Path(docs) / "mark.svg").read_text(encoding="utf8").encode()).decode()
    src = read(docs)
    files[PAGE] = page(src, icon).encode()

    link = '<a href="../desk/index.html">Điều phối</a>'
    files[prior.STUDIO] = once(files[prior.STUDIO].decode(), link,
                                link + '<a href="../impact/index.html">Giữ chân</a>').encode()
    guide = once(files["HUONG-DAN.txt"].decode(), "v2.2\n", "v2.3\n")
    guide = once(guide, prior.VERSION, VERSION)
    guide = once(guide, "Có thể mở trực tiếp từng trang", """7. Chọn Giữ chân trong Studio hoặc mở impact/index.html.
   Thử danh mục 8801, giữ quỹ gốc, chọn ba hồi quy T và chốt.
   So ba giả định khi giữ nguyên liên hệ rồi thử chọn theo nguy cơ.
   Các xác suất đã được học từ dữ liệu mô phỏng trước khi đóng gói.
   Trang tự tối ưu khi đổi quỹ. Kết quả có sẵn và chỉ ẩn để luyện tập.
   Tải CSV trước khi đổi danh mục nếu muốn giữ các dòng đã lọc.

Có thể mở trực tiếp từng trang
  impact/index.html          Ba danh mục, năm chính sách, ba giả định""")
    files["HUONG-DAN.txt"] = guide.encode()
    verify(files, src, icon)
    files[prior.SUMS] = prior.manifest(files)
    return files


def build(out, *, check=False, docs=core.DOCS):
    target = Path(out)
    need(target.name.casefold() not in {"lab-offline-v2.0.zip", "lab-offline-v2.1.zip",
                                       "lab-offline-v2.2.zip"}, "Keep previous versions")
    result = core.write_archive(target, payload(docs), check=check, docs=docs)
    return dict(result, source=VERSION, impact_cases=3, methods=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="Verify an existing ZIP")
    args = parser.parse_args()
    print(json.dumps(build(args.out, check=args.check), ensure_ascii=False))


if __name__ == "__main__":
    main()
