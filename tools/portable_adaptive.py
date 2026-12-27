"""Build the four-page offline edition with embedded experimental data."""

import argparse
import json
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

from tools.offline import build as core
from tools.offline.build import need, once

BASE = "https://gaudenaq.github.io/retail-decision-lab/adaptive/"
LOCK = {
    "adaptive.css": "620d5367e1f7c091f0917523933b5ff8da51dc2961fd47327faf4bd5a3cccbbd",
    "app.js": "5d3b2dfd7b80242609b3b92ba1fa3ca3428a8a6de95243d1530034d43ed75a78",
    "index.html": "870ab8b63cf40516d9f83184b266605966b0f802c39fdba0c707e0cc029d4eeb",
    "model.js": "d2db42483fb7669c433064aef00e9d1157ebc8095967420f7c0c3572a838dbd8",
    "observations.csv": "005b50e456dbaa75ed14d23b07611a8075ad1afdb71295f1d725dd3018356441",
    "summary.json": "20400443b1e3b2fb456a647449a868ca4a4e0dd83f2a7e2cf5e4fcff2ab42b9b",
}


def literal(text):
    return json.dumps(text, ensure_ascii=True).replace("<", "\\u003c")


def page(source, icon):
    need({k: core.fingerprint(v) for k, v in source.items()} == LOCK, "Adaptive inputs changed")
    raw, report = source["observations.csv"], source["summary.json"]
    need(core.fingerprint(raw) == json.loads(report)["observations_sha256"], "Stale table")
    model, css = source["model.js"], source["adaptive.css"]
    app = core.section(
        source["app.js"],
        'if (location.protocol === "file:")',
        "publication = await M.read(raw, report);",
        f"const raw = {literal(raw)};\n      const report = JSON.parse({literal(report)});\n      ",
    )
    app = once(app, "new URL(location.href)", f'new URL("{BASE}")')
    need("fetch(" not in app and "location.href" not in app, "Offline route")
    scripts = [model, app]
    need(
        "</style" not in css.lower() and all("</script" not in s.lower() for s in scripts),
        "Unexpected tag",
    )
    html = core.section(source["index.html"], "default-src 'self'", '"\n', core.policy(scripts))
    html = core.section(html, '<link rel="stylesheet"', "</head>", f"<style>{css}</style>\n  ")
    need(html.count("../mark.svg") == 2, "Unexpected icon path")
    html = html.replace("../mark.svg", icon)
    html = once(html, ">Chép liên kết<", ">Chép liên kết web<")
    return once(html, "</body>", "".join(f"<script>{s}</script>" for s in scripts) + "</body>")


def payload(docs=core.DOCS):
    files = core.payload(docs)
    folder = docs / "adaptive"
    need(not folder.is_symlink(), "Unexpected directory link")
    source = {}
    for name in LOCK:
        path = folder / name
        need(path.is_file() and not path.is_symlink(), f"Unexpected source: {name}")
        source[name] = path.read_text(encoding="utf8")
    icon = core.ICON + b64encode((docs / "mark.svg").read_text(encoding="utf8").encode()).decode()
    files["adaptive/index.html"] = page(source, icon).encode()
    for name in ["observations.csv", "summary.json"]:
        files["adaptive/" + name] = source[name].encode()
    prev = '<a href="sandbox/index.html">Thử xếp lịch</a>'
    files["studio/index.html"] = once(
        files["studio/index.html"].decode(),
        prev,
        prev + '<a href="../adaptive/index.html">Độ bền</a>',
    ).encode()
    guide = once(core.GUIDE, "v2.0", "v2.1")
    files["HUONG-DAN.txt"] = once(
        guide,
        "Có thể mở trực tiếp từng trang",
        """5. Chọn Độ bền trong Studio hoặc mở adaptive/index.html để xem 1.500 ca khác.
   Thử P04 rồi chọn Hai cực tiểu. Chuyển về Theo trọng số để so sánh.
   Tải CSV gốc để kiểm đủ 8.700 điểm. Nút Xuất 100 hạt lưu lựa chọn hiện tại.
   Gói đọc dữ liệu ngay trên máy. Chép liên kết web tạo địa chỉ cho bản
   trực tuyến, không đưa đường dẫn máy vào địa chỉ. Cần mạng khi mở
   liên kết web, kho GitHub và tài liệu tham khảo bên ngoài.

Có thể mở trực tiếp từng trang""",
    ).encode()
    del files["SHA256SUMS.txt"]
    files["SHA256SUMS.txt"] = "".join(
        f"{sha256(data).hexdigest()}  {key}\n" for key, data in sorted(files.items())
    ).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(core.write_archive(args.out, payload(), check=args.check)))


if __name__ == "__main__":
    main()
