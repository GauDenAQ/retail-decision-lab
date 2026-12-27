"""Produce a self-contained, file:// compatible copy of the reviewed static pages."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


DOCS = Path(__file__).resolve().parents[2] / "docs"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
REVISION = "v2.1 · Studio"
# SHA-256 of UTF-8/LF sources, reviewed together with the exact offline edits below.
LOCK = {
    "app.js": "0af557f128c60a2881212f9e6e36b95b221ccbb694ae397e379ba1f3ad53dd37",
    "catalog.json": "3142d8046d8f738d1cdddaf9343077d7f8a1e6b9f665aa0f8997b1970860f720",
    "index.html": "55739b00a2c9c53a791c9e71f47c4c67f7f46c2be31e8d609c7e69dd7171df0f",
    "mark.svg": "7c9ded4b52df42c2fc52b6c04e84d4cd594136889b781e0d5f33a829e0589404",
    "studio/data.json": "93506aa742385f1d74223ed09dd3509c72526d8be34038df4a752a169d7a5a22",
    "studio/index.html": "864cbd00264c2281d9ef9c1ca895d6435ce9f5a1619e4e3e3e246d67c7cdee49",
    "studio/sandbox/index.html": "0965672e69617051d5f9aa6b2ea7aa1719705d90f50a5510ac7d3a1d3a129e16",
    "studio/sandbox/sandbox.css": "5128e56e275b0377d83c3ab6e34836e4b8cf210c990acceeaa3f91697db5f86b",
    "studio/sandbox/solver.js": "1725e7bc8da3627bf2efb83f0435b87386f8c80af8503153ffeea6c950161fdd",
    "studio/sandbox/ui.js": "a929ef38f174437c561b19e37e0126f247bedb7af5b6e778e5dbd0eb2a6a11c7",
    "studio/studio.css": "b938f4b0b14c0e6ca0a26901b923002be7fe48b43cdb7d956e0178b851a62189",
    "studio/studio.js": "f3cd62e55b9a8f5b6b50f80126eda3f8f786add5ae8904a64dd5cc69a1357ede",
    "style.css": "74595cf3bba35b9069dfb7e3769fd0a45581e47626f639fb3b6a7c6c7f56cb1c",
}
RECORDS = "bc54ae643293e0deb7a6fb6a83ad47150ee988beac4dd509d26133a02132600e"
PAGES = ("index.html", "studio/index.html", "studio/sandbox/index.html")
INLINE = 'JSON.parse(document.getElementById("offline-data").textContent)'
ICON = "data:image/svg+xml;base64,"


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


def historical_source(name, text):
    """Project only the newer directory out of the original offline edition.

    check_source still requires all legacy SHA-256 values. New assets are
    checked separately by publication.portal before packaging for the web.
    """
    def without(start, stop):
        if start not in text and stop not in text:
            return text
        need(text.count(start) == text.count(stop) == 1, "Expected one public directory")
        a, b = text.index(start), text.index(stop)
        need(a < b, "Directory boundaries")
        return text[:a] + text[b + len(stop):]

    if name == "index.html":
        text = without("<!-- portfolio -->", "<!-- /portfolio -->\n")
    elif name == "style.css":
        text = without("/* PUBLIC DIRECTORY */", "/* END DIRECTORY */\n")
    elif name == "app.js" and "// PUBLIC DIRECTORY" in text:
        if "function alternative(v)" in text:
            from tools.offline.lab_variants import before_example_commands, transform
            text = transform(before_example_commands(text), modern=False)
        text = without("// PUBLIC DIRECTORY", "// END DIRECTORY\n")
        text = without(" // CHECK DIRECTORY", " // END CHECK\n")
        text = without(" // VERIFY DIRECTORY", " // END VERIFY\n")
        text = once(text, " if(directory(hash))return\n", "")
        if "workspaces=Array.isArray(status.workspaces)" in text:
            text = section(text, "   try{\n    const status=await",
                           "   catch{link.href=",
                           "   try{if(!(await (await fetch('api/studio/status')).json()).studio)throw Error()}\n")
    return text


def source_bundle(docs=DOCS):
    docs = Path(docs).resolve()
    refs = {f"evidence/P{i:02d}{j}.json" for i in range(1, 13) for j in range(9 if i <= 4 else 1)}
    for folder in ("evidence", "studio"):
        wanted = refs if folder == "evidence" else {n for n in LOCK if n.startswith("studio/")}
        actual = {
            p.relative_to(docs).as_posix()
            for p in (docs / folder).rglob("*")
            if not p.is_dir() or p.is_symlink()
        }
        need(actual == wanted, f"Unexpected or missing {folder} assets")
    files = {}
    for name in sorted(set(LOCK) | refs):
        p = docs / name
        need(
            p.is_file() and p.resolve() == p and not p.is_symlink(), f"Missing or redirected {name}"
        )
        files[name] = historical_source(name, p.read_bytes().decode("utf8").replace("\r\n", "\n"))
    return files


def hashes(files):
    records = {
        n.split("/")[1]: fingerprint(t) for n, t in files.items() if n.startswith("evidence/")
    }
    locked = {n: fingerprint(files[n]) for n in LOCK}
    return locked, fingerprint(json.dumps(records, sort_keys=True))


def check_source(files):
    actual, records = hashes(files)
    for name, digest in LOCK.items():
        need(actual[name] == digest, f"Source changed: {name}. Review before updating the lock.")
    need(records == RECORDS, "Changed evidence bundle")
    catalog = json.loads(files["catalog.json"])
    studio = json.loads(files["studio/data.json"])
    need(catalog["disclaimer"] == studio["disclaimer"] == NOTICE, "Missing simulation notice")
    need(len(catalog["comparison"]) == 16 and len(catalog["projects"]) == 12, "Incomplete catalog")
    seen = set()
    for p in catalog["projects"]:
        need(sum(bool(s["default"]) for s in p["snapshots"]) == 1, "Default snapshot")
        for item in p["snapshots"]:
            result = item["result"]
            ref = result["evidence"]
            need(
                ref not in seen and ref.startswith("evidence/") and ref in files,
                "Broken evidence link",
            )
            seen.add(ref)
            raw = json.loads(files[ref])
            need(
                raw["project"] == p["pid"]
                and raw["disclaimer"] == NOTICE
                and all(raw[k] == v for k, v in result.items() if k != "evidence"),
                "Wrong evidence",
            )
    need(len(seen) == 44 and len(studio["studies"]) == 6, "Incomplete snapshots or studies")
    for study in studio["studies"].values():
        pairs = [(r[0], r[1]) for r in study["rows"]]
        expected = {(s, c) for c in ("base", "shift") for s in study["summary"][c]["seeds"]}
        need(len(pairs) == len(expected) == 200 and set(pairs) == expected, "Missing case")


def once(text, old, new):
    need(text.count(old) == 1, f"Source edit not unique: {old[:50]!r}")
    return text.replace(old, new, 1)


def section(text, first, end, body):
    """Replace a unique source region, keeping its terminating marker."""
    need(text.count(first) == 1, f"Section start mismatch: {first!r}")
    start = text.index(first)
    stop = text.index(end, start + len(first))
    return text[:start] + body + text[stop:]


def catalog_script(js):
    js = section(js, "const gh=", "const fmt=", "")
    js = once(js, "let catalog,local=false", "const catalog=" + INLINE)
    js = section(
        js,
        " const ref=v.evidence",
        " document.querySelector('#results').innerHTML=",
        " const ref=v.evidence\n",
    )
    js = once(js, "${v.evidence?'Kết quả đã lưu':'Vừa chạy bộ giải'}", "Kết quả đã lưu")
    js = section(
        js,
        ' <a href="${gh}/tree/main/projects/${pid}" rel=',
        "</div>",
        ' <a href="studio/sandbox/index.html">Thử xếp ca →</a>',
    )
    js = section(
        js, "<summary>Lệnh tái tạo và phiên bản", "<small>SHA-256", "<summary>Phiên bản</summary>"
    )
    js = section(
        js,
        " const inputs=Object.entries(p.controls)",
        " main.innerHTML=",
        " const inputs=Object.entries(p.controls).filter(([k])=>k in p.grid)\n",
    )
    js = section(
        js,
        "${local?'Thay đổi đầu vào",
        '<p id="alert"',
        """${inputs.length?'Chọn một tổ hợp đã đo để đối chiếu.':'Đây là kết quả đã lưu ở cấu hình mặc định.'}</p>
 ${inputs.map(([k,[label,def]])=>`<label>${label}<select name="${k}">${p.grid[k].map(v=>`<option ${v===def?'selected':''} value="${v}">${fmt(v)}</option>`).join('')}</select></label>`).join('')}
 ${inputs.length?'<div class="actions"><button type="submit">Xem kết quả</button><button type="reset" class="secondary">Đặt lại</button></div>':''}
 """,
    )
    js = section(
        js,
        "${!local?`<details open>",
        " </form>",
        '<a href="studio/sandbox/index.html">Tự thay đổi lịch và ngân sách →</a>\n',
    )
    js = section(
        js,
        "  const seed=params.seed",
        "function flow(",
        """  const selected=p.snapshots.find(s=>Object.keys(params).every(k=>params[k]===s.params[k]))
  if(!selected){note.textContent="Tổ hợp này chưa có kết quả.";return}
  showResult(selected.result)
  note.textContent="Đã đọc lượt chạy "+selected.result.run.slice(0,15)
 }
}
""",
    )
    js = section(
        js,
        "async function start()",
        "// Paired comparisons",
        """document.querySelector('#mode').textContent='Ngoại tuyến · Kết quả đã lưu'
window.addEventListener('hashchange',navigate)
navigate()

""",
    )
    js = section(js, " const path=ext?", " const selectors=", "")
    js = section(
        js,
        '<div class="actions"><a href="${gh}/tree/main/projects/${pid}">',
        "</div>",
        '<div class="actions"><a href="catalog.json">Dữ liệu đầy đủ (JSON)</a>',
    )
    js = section(
        js,
        '<div class="actions"><a href="${gh}/raw/main/reports/',
        "</div>",
        '<div class="actions"><a href="studio/index.html">Xem sáu nghiên cứu trong Studio →</a>',
    )
    for old, new in [
        (
            'href="${gh}/blob/main/RESEARCH.md" target="_blank" rel="noopener">Căn cứ nghiên cứu ↗',
            'href="studio/index.html">Sáu nghiên cứu →',
        ),
        (
            'href="${gh}#readme">Chạy trên máy cá nhân ↗',
            'href="studio/sandbox/index.html">Tự xếp lịch →',
        ),
        (
            'href="${gh}/blob/main/docs/INTEGRATION.md">Xem công thức và ca phối hợp thua ↗',
            'href="studio/index.html#coordination/shift/reference">Xem khi thiếu nhân lực →',
        ),
        (
            "<code>python lab.py exercise P01 --new</code>",
            '<a href="studio/sandbox/index.html">Thử bài toán sáu khách →</a>',
        ),
        ("Chạy python tools/explorer.py tại gốc kho.", "Hãy giải nén lại toàn bộ gói."),
        (
            'href="${gh}/blob/main/FINAL.md" target="_blank" rel="noopener">Báo cáo đầy đủ ↗',
            'href="studio/index.html">Studio thực nghiệm →',
        ),
        (
            'href="${gh}/blob/main/projects/${p.pid}/study.csv">Toàn bộ thí nghiệm ↗',
            'href="catalog.json">Xem dữ liệu gốc (JSON)',
        ),
        ("Khoa học quyết định", "Bản ngoại tuyến"),
    ]:
        js = once(js, old, new)
    return js


def studio_script(js):
    js = section(js, "const repo =", "const nf =", "")
    js = once(js, "  local = false,\n", "")
    js = once(js, '  $("source").href = repo + selected;\n', "")
    js = once(js, '"Dùng hạt này ↓"', '"Chi tiết lượt này ↓"')
    js = section(
        js,
        "function command()",
        "function render()",
        """function command() {
  const chosen = sorted.findIndex(item => item.data[0] === Number($("seed").value));
  if (chosen < 0) throw new Error("Không tìm thấy hạt đã lưu.");
  const r = sorted[chosen].data;
  $("rank").value = chosen;
  readPoint();
  fill("command", "SHA-256 · " + r[8]);
  fill("runResult", "Hạt " + r[0] + " · Thời gian giải " + num(1000 * r[6]) +
    " ms · Kiểm tra " + num(1000 * r[7]) + " ms · Chênh lệch " + signed(sorted[chosen].gain) +
    " " + studies[selected].summary[scenario].unit);
}

""",
    )
    js = once(
        js,
        """  fill("runResult", "");
  command();""",
        """  const current = $("seed").value;
  const seeds = sorted.map(item => item.data[0]).sort((a,b) => a-b);
  $("seed").replaceChildren(...seeds.map(n => new Option(n, n)));
  $("seed").value = seeds.includes(Number(current)) ? current : sorted[Number($("rank").value)].data[0];
  command();""",
    )
    js = once(
        js,
        '    "study,scenario,seed,baseline,reference,candidate,comparator,difference,solve_s,audit_s,record_hash";',
        '    "study,scenario,seed,baseline,reference,candidate,comparator,difference,solve_s,audit_s,record_hash,notice";',
    )
    js = once(
        js,
        'gain, r[6], r[7], r[8]].join(","),',
        'gain, r[6], r[7], r[8], "' + NOTICE + '"].join(","),',
    )
    js = section(
        js,
        "async function launch(e)",
        "  studies = payload.studies;",
        """function launch(e) {
  e.preventDefault();
  command();
  $("rank").focus();
  $("chart").scrollIntoView({block:"center"});
}

async function main() {
  const payload = """
        + INLINE
        + """;
""",
    )
    js = section(
        js,
        '  if (["127.0.0.1", "localhost"]',
        '  $("runForm").onsubmit = launch;',
        """
  fill("mode", "1.200 lượt đã lưu");
  fill("runHelp", "Chọn một hạt trong 100 lượt đã lưu của kịch bản đang xem. Mỗi hạt dùng chung dữ liệu cho các phương án trong lượt đó.");
  fill("runBtn", "Xem trên biểu đồ");
""",
    )
    js = once(js, '  $("seed").oninput = command;', '  $("seed").onchange = command;')
    js = section(
        js,
        '  $("copy").onclick = async () => {',
        '  $("screen").hidden = false;',
        '''  $("copy").onclick = async () => {
    const text = [
      $("question").textContent, scenario==="base" ? "Cơ sở" : info[selected].shift,
      info[selected].names[0] + " so với " + info[selected].names[comparator==="reference" ? 1 : 2],
      "Chênh lệch " + $("delta").textContent + " " + $("unit").textContent,
      "Khoảng 95% " + $("ci").textContent, "'''
        + NOTICE
        + """"
    ].join(" · ");
    try {
      await navigator.clipboard.writeText(text);
      notify("Đã chép kết quả.");
    } catch {
      window.prompt("Chọn và sao chép kết quả", text);
    }
  };
""",
    )
    js = once(js, "Hãy thử tải lại hoặc mở bằng Open_Lab.cmd.", "Hãy giải nén lại toàn bộ gói.")
    return js


def labels(name, html):
    html = once(html, "</title>", " · Ngoại tuyến</title>")
    if name == PAGES[0]:
        html = section(html, '  <meta property="og:url"', '  <link rel="icon"', "")
        html = once(html, 'href="studio/"', 'href="studio/index.html"')
        html = section(
            html,
            '    <a class="repo"',
            "</a>",
            '    <a class="repo" href="studio/sandbox/index.html">Xếp ca →',
        )
    elif name == PAGES[1]:
        html = once(html, '<a href="../adaptive/">Độ bền</a><a href="../desk/">Điều phối</a><a href="../impact/">Giữ chân</a>', '')
        for old, new in [
            ('href="../"', 'href="../index.html"'),
            ('href="./"', 'href="index.html"'),
            ('href="../#results"', 'href="../index.html#results"'),
            ("Chạy lại một lượt", "Tra cứu một lượt đã lưu"),
            ("Chép liên kết", "Chép kết quả"),
            ("Tính lại", "Xem trên biểu đồ"),
            ("Thử xếp lịch ngay trên web", "Thử xếp lịch trên thiết bị"),
            (
                '<a id="source">Xem mã và mô hình ↗',
                '<a id="source" href="data.json">Dữ liệu Studio (JSON)',
            ),
        ]:
            html = once(html, old, new)
        need(html.count('href="sandbox/"') == 3, "Sandbox links changed")
        html = html.replace('href="sandbox/"', 'href="sandbox/index.html"')
        html = section(
            html,
            '        <a class="github"',
            "      </div>",
            '        <span class="github">Ngoại tuyến</span>\n',
        )
        html = section(
            html,
            '        <div class="meta">',
            "      </aside>",
            """        <div class="meta">
          <a href="../index.html#P01">Thử đổi ngân sách →</a>
          <a href="../index.html#practice">Bài tập ba khách →</a>
          <a href="../index.html#flow">Điều phối liên phòng →</a>
        </div>
""",
        )
        html = section(
            html,
            '<input type="number" id="seed"',
            '<button type="submit" id="runBtn">',
            '<select id="seed"></select>\n              ',
        )
    else:
        html = section(
            html, '  <meta http-equiv="Content-Security-Policy"', '  <meta name="viewport"', ""
        )
        html = once(html, "Phòng thực hành", "Thực hành ngoại tuyến")
    return html


def policy(scripts):
    hashes = " ".join(
        "'sha256-" + b64encode(sha256(s.encode()).digest()).decode() + "'" for s in scripts
    )
    return f"default-src 'none'; script-src {hashes}; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"


def page(files, name):
    html = labels(name, files[name])
    data = None
    if name == PAGES[0]:
        scripts = [catalog_script(files["app.js"])]
        data = files["catalog.json"]
        css = files["style.css"]
    elif name == PAGES[1]:
        scripts = [studio_script(files["studio/studio.js"])]
        data = files["studio/data.json"]
        css = files["studio/studio.css"]
    else:
        scripts = [files["studio/sandbox/" + p] for p in ("solver.js", "ui.js")]
        css = files["studio/sandbox/sandbox.css"]
    need(
        all("</script" not in s.lower() for s in scripts) and "</style" not in css.lower(),
        "Unsafe script or stylesheet terminator",
    )
    js = ""
    if data is not None:
        safe = data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
        js = '<script id="offline-data" type="application/json">' + safe + "</script>\n"
    js += "\n".join("<script>" + s + "</script>" for s in scripts)
    html = section(html, '  <link rel="stylesheet"', "</head>", "  <style>" + css + "</style>\n")
    icon = ICON + b64encode(files["mark.svg"].encode()).decode()
    html, n = re.subn(r'"(?:\.\./)*mark\.svg"', '"' + icon + '"', html)
    need(n == 2, "Unexpected icon count")
    html = once(
        html,
        '  <meta name="viewport"',
        '  <meta http-equiv="Content-Security-Policy" content="'
        + policy(scripts)
        + '">\n  <meta name="viewport"',
    )
    return once(html, "</body>", js + "\n</body>")


GUIDE = f"""RETAIL DECISION LAB  ·  BẢN NGOẠI TUYẾN  ·  v2.0
{NOTICE}

1. Giải nén toàn bộ gói. Giữ nguyên cấu trúc thư mục.
2. Mở index.html bằng trình duyệt hiện đại có bật JavaScript.
3. Mở Studio ở thanh trên để xem sáu nghiên cứu và tải CSV.
   Chọn điều kiện, đối chứng và kéo thanh dưới biểu đồ để xem từng lượt.
4. Vào Xếp ca để thay ngân sách, kỹ năng và điểm. Đổi quỹ 40 xuống 37
   để kiểm tra phương án. Dùng Xuất JSON để lưu đầu vào cùng hai lịch.

Có thể mở trực tiếp từng trang
  index.html                 16 bài toán, 44 tệp chi tiết và bài tập ba khách
  studio/index.html          1.200 lượt chấm, 600 cặp mô phỏng
  studio/sandbox/index.html  Bài tập sáu khách với quy hoạch động

Hai bài thực hành tính trên thiết bị. Các bảng nghiên cứu tra cứu kết quả
đã lưu, không chạy mô hình mới. Không cần máy chủ, tài khoản hoặc kết nối
mạng. Các thay đổi trong bài thực hành mất khi tải lại nếu chưa xuất JSON.
Nếu tệp JSON mở dưới dạng văn bản hoặc được tải về, đó là dữ liệu gốc.

Phiên bản nguồn {REVISION}. SHA256SUMS.txt liệt kê dấu kiểm của từng tệp.
"""


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.csp = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        need(
            tag not in ("base", "iframe", "frame", "object", "embed"), "Unsupported embedded asset"
        )
        need(not any(k.startswith("on") for k in a), "Inline handler")
        if "id" in a:
            need(a["id"] not in self.ids, "Duplicate element ID")
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if k in a:
                self.links.append(a[k])
        need(
            not ({"action", "formaction", "srcset", "ping", "poster"} & a.keys()),
            "Unexpected route",
        )
        if "http-equiv" in a:
            need(a["http-equiv"] == "Content-Security-Policy", "Unexpected HTTP metadata")
            self.csp.append(a["content"])


def route(name, link, files, ids, icon):
    if link == icon:
        return
    parts = urlsplit(link)
    need(
        link
        and not parts.scheme
        and not parts.netloc
        and not parts.query
        and not parts.path.startswith("/")
        and not parts.path.endswith("/")
        and not re.search(r"[\\%\s]", link),
        "Nonportable URL",
    )
    dest = (
        posixpath.normpath(posixpath.join(posixpath.dirname(name), parts.path))
        if parts.path
        else name
    )
    need(dest in files and not dest.startswith("../"), f"Missing local asset: {dest}")
    key = parts.fragment
    if key:
        if dest == PAGES[0]:
            ok = key in {"home", "results", "practice", "flow"} | {
                f"P{i:02d}" for i in range(1, 13)
            }
        elif dest == PAGES[1]:
            studies = json.loads(files["studio/data.json"])["studies"]
            ok = key in ids[dest] or key in {
                f"{study}/{s}/{c}"
                for study in studies
                for s in ("base", "shift")
                for c in ("reference", "baseline")
            }
        else:
            ok = key in ids.get(dest, set())
        need(ok, "Unknown fragment: " + key)


def verify_pages(files, source):
    pages = {}
    ids = {}
    for name, text in files.items():
        public = text.replace("http://www.w3.org/2000/svg", "")
        need(
            not re.search(
                r"(?i)(?:https?|file)://|\b[a-z]:[\\/]|/(?:Users|home)/|\\\\[^\\ ]+\\", public
            ),
            f"Private path or external URL in {name}",
        )
        if name not in PAGES:
            continue
        parser = Links()
        parser.feed(text)
        parser.close()
        pages[name] = parser
        ids[name] = parser.ids
        need(NOTICE in text and "Ngoại tuyến" in text, "Missing offline or simulation label")
        scripts = re.findall(r"<script>(.*?)</script>", text, re.S)
        styles = re.findall(r"<style>(.*?)</style>", text, re.S)
        need(
            len(styles) == 1 and not re.search(r"(?i)url\s*\(|@import", styles[0]),
            "Unexpected stylesheet or CSS dependency",
        )
        need(len(scripts) == (2 if name == PAGES[2] else 1), "Missing local script")
        need(
            text.count("<script") == 2 and parser.csp == [policy(scripts)], "Script policy mismatch"
        )
        need(
            not re.search(
                r"(?i)\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|eval|python|localhost)\b|/api/|location\.href|@import",
                text,
            ),
            "Network dependency or unsafe code",
        )
        if name != PAGES[2]:
            data = re.findall(
                r'<script id="offline-data" type="application/json">(.*?)</script>', text, re.S
            )
            need(
                len(data) == 1
                and json.loads(data[0])
                == json.loads(files["catalog.json" if name == PAGES[0] else "studio/data.json"]),
                "Embedded data mismatch",
            )
        for code in scripts:
            for ref in re.findall(r'(?:href|src)="([^"]+)"', code):
                if ref not in ("${ref}", "#${p.pid}", "#${v.pid}"):
                    parser.links.append(ref)
    icon = ICON + b64encode(source["mark.svg"].encode()).decode()
    for name in PAGES:
        for link in pages[name].links:
            route(name, link, files, ids, icon)
    for item in json.loads(files["catalog.json"])["projects"]:
        for snapshot in item["snapshots"]:
            route(PAGES[0], snapshot["result"]["evidence"], files, ids, icon)


def payload(docs=DOCS):
    raw = source_bundle(docs)
    check_source(raw)
    files = {k: v for k, v in raw.items() if k.endswith(".json")}
    for name in PAGES:
        files[name] = page(raw, name)
    files["HUONG-DAN.txt"] = GUIDE
    verify_pages(files, raw)
    files["SHA256SUMS.txt"] = "".join(
        f"{fingerprint(files[key])}  {key}\n" for key in sorted(files)
    )
    return {name: content.encode() for name, content in sorted(files.items())}


def archive(files):
    sink = BytesIO()
    with ZipFile(sink, "w") as z:
        for name, content in sorted(files.items()):
            member = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            z.writestr(member, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    return sink.getvalue()


def check_zip(blob, files):
    with ZipFile(BytesIO(blob)) as z:
        need(z.namelist() == sorted(files), "Wrong archive inventory or duplicate entries")
        for entry in z.infolist():
            expected = files[entry.filename]
            need(
                entry.file_size == len(expected) and z.read(entry) == expected,
                f"Unexpected contents: {entry.filename}",
            )
    need(blob == archive(files), "Noncanonical ZIP metadata or trailing data")


def build(out, *, check=False, docs=DOCS):
    return write_archive(out, payload(docs), check=check, docs=docs)


def write_archive(out, files, *, check=False, docs=DOCS):
    out = Path(out)
    need(
        out.suffix.lower() == ".zip"
        and not out.is_symlink()
        and not out.resolve().is_relative_to(Path(docs).resolve()),
        "Choose a ZIP target outside the original pages",
    )
    if not check:
        blob = archive(files)
        check_zip(blob, files)
        out.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=out.parent, suffix=".partial", delete=False) as f:
            tmp = Path(f.name)
            try:
                f.write(blob)
            except BaseException:
                f.close()
                tmp.unlink(missing_ok=True)
                raise
        try:
            check_zip(tmp.read_bytes(), files)
            tmp.replace(out)
        finally:
            tmp.unlink(missing_ok=True)
    content = out.read_bytes()
    check_zip(content, files)
    return {
        "notice": NOTICE,
        "source": REVISION,
        "sha256": sha256(content).hexdigest(),
        "files": len(files),
        "bytes": len(content),
        "verified": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Read an existing ZIP and match a clean rebuild"
    )
    parser.add_argument(
        "--source-hashes",
        action="store_true",
        help="Print candidate source hashes for manual review only",
    )
    args = parser.parse_args()
    if args.source_hashes:
        if args.check or args.out:
            parser.error(
                "--source-hashes is read-only and cannot be combined with --out or --check"
            )
        locked, records = hashes(source_bundle())
        print(json.dumps({"files": locked, "evidence": records}, indent=2))
        return
    if not args.out:
        parser.error("--out is required")
    print(json.dumps(build(args.out, check=args.check), ensure_ascii=True))


if __name__ == "__main__":
    main()
