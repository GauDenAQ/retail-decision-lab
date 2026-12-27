"""Create or verify the offline five-page edition with 12 synthetic exercises."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from tools import portable_adaptive as prior
from tools.offline import build as core
from tools.offline.build import need, once, section

VERSION = "v2.2 · Bàn điều phối"
PREVIOUS = "bd7f6cc60b71aaf9601aef10f9866c2c8e83aa968f1143bd83e47e6537594620"
LOCK = {
    "app.js": "f387dea32c52b78c686c2938e44723b8842b2d3f986bfd9e00ee0acbe907b27d",
    "audit.js": "fbf7753da29d05f45831050b8ed89e76dd9ffbf52f9b148ef1aaed755e7cd31a",
    "desk.css": "20f88500c63fe4c5fcbd486bfc5bf178fd84178b413e05c49a8959f42eb2d78d",
    "index.html": "d1a4c12e7f75ca744b5a6653de35ebffd06a0c528d1b6b856d82c03030b6e3a0",
}
DATA = "50a6c04ddd5ef16bb7acf0d9c421fc0e8147a5639d658ef634d5eb170c3706cc"
MODEL = "9b06490aba6c45f95e2aa7f54c29c33f230b320caaab7855bc10c851ca7b695c"
SCENES = ("absence", "withdrawals", "contraction", "combined")
METHODS = ("protect", "value", "incremental", "density", "rebuild", "candidate")
KEYS = {f"{s}-{c}": (s, c) for s in (3701, 3702, 3703) for c in SCENES}
SAMPLES = {f"examples/{k}{suffix}.json" for k in KEYS for suffix in ("", "-outcomes")}
DESK = "desk/index.html"
STUDIO = "studio/index.html"
SUMS = "SHA256SUMS.txt"


def read(docs=core.DOCS):
    folder = Path(docs).resolve() / "desk"
    files = {}
    for subdir, wanted in ((folder, {*LOCK, "examples"}), (folder / "examples", {Path(s).name for s in SAMPLES})):
        need(subdir.is_dir() and subdir.resolve() == subdir and not subdir.is_symlink(), "Desk directory")
        need({p.name for p in subdir.iterdir()} == wanted, "Desk inventory changed")
    for name in sorted(set(LOCK) | SAMPLES):
        src = folder / name
        need(src.is_file() and not src.is_symlink() and src == src.resolve(), f"Unexpected file {name}")
        files[name] = src.read_bytes().decode("utf8").replace("\r\n", "\n")
    return files


def validate(files):
    need(set(files) == set(LOCK) | SAMPLES, "Desk inventory")
    for name, digest in LOCK.items():
        need(core.fingerprint(files[name]) == digest, f"Source changed: {name}")
    digest = {n: core.fingerprint(files[n]) for n in SAMPLES}
    need(core.fingerprint(json.dumps(digest, sort_keys=True)) == DATA, "Desk examples changed")
    original, inputs = {}, set()
    for key, (seed, scenario) in KEYS.items():
        x = json.loads(files[f"examples/{key}.json"])
        outcomes = json.loads(files[f"examples/{key}-outcomes.json"])
        need(x["recipe"] == {"seed":seed, "scenario":scenario} and x["code"] == MODEL, "Case identity")
        need(x["schema"] == "rdl.rehearsal.1" and x["notice"] == core.NOTICE and x["n"] == 1000,
             "Unexpected exercise")
        need(x["original"] == original.setdefault(seed, x["original"]), "Inconsistent starting plan")
        need(set(x["plans"]) == set(outcomes) == set(METHODS), "Methods")
        need(not ({"choice", "outcomes", "gross", "realized", "spend"} & set(x)), "Revealed labels")
        inputs.add(x["input_hash"])
        for method, p in x["plans"].items():
            gross, cost, realized = (outcomes[method][k] for k in ("gross", "spend", "realized"))
            need(realized == gross - cost - p["friction"] and 0 <= cost <= p["reserve"] <= x["budget"],
                 "Settlement or reservation mismatch")
            need(sum(o[6] for o in p["rows"]) - p["friction"] == p["score"] <= x["ceiling"],
                 "Forecast mismatch")
    need(len(inputs) == len(KEYS), "Duplicate problem")


def reader(files, suffix, fn):
    # Only parse the current case. No globals, paths, network or imported storage.
    lines = [f"  function {fn}(r) {{", '    switch (r.seed + "-" + r.scenario) {']
    for key in KEYS:
        text = files[f"examples/{key}{suffix}.json"]
        lines.append(f'      case "{key}": return JSON.parse({prior.literal(text)});')
    lines.extend(['      default: throw new Error("Tình huống không có trong gói.");', "    }", "  }"])
    return "\n".join(lines) + "\n"


def app(files):
    """Retain display, local audit and human decision. Remove server-only controls."""
    js = files["app.js"]
    js = once(js, "  let local = false,\n    current,", "  let current,")
    js = once(js, "    busy = false,\n    pendingKey = null;", "    busy = false;")
    js = section(js, "  const endpoint =", "  function message(",
                 reader(files, "", "exerciseFor") + reader(files, "-outcomes", "settleFor"))
    js = section(js, "  async function io(", "  async function perform(", "")
    js = once(js, "Không tải được hồ sơ. Hãy kiểm tra máy chủ hoặc kết nối.",
              "Không đọc được hồ sơ. Hãy giải nén lại gói đầy đủ.")
    js = once(js, '(local ? "CHẠY TRÊN MÁY" : "BẢN THỰC HÀNH")', '"NGOẠI TUYẾN"')
    js = section(js, '        : r.id\n', '    words("mode",', '        : "Lượt mẫu";\n')
    js = section(js, '    if (scene === "custom") {', '    const quick =', "")
    js = section(js, '      "scopeNote",', '    words("hash",', '''      "scopeNote",
      "Mười hai tình huống được tính trước. Tệp đã chứa kết quả. Trang chỉ mở số liệu cuối kỳ khi bạn xác nhận chọn lịch hoặc tạm dừng. Mở lượt mới sẽ xóa lựa chọn cũ khỏi màn hình.",
    );
''')
    js = section(js, "    pendingKey = null;\n  }\n  const identity", "  function setup()", '''  }
  function launch(recipe) {
    const exercise = exerciseFor(recipe);
    if (recipe.seed !== exercise.recipe.seed || recipe.scenario !== exercise.recipe.scenario)
      throw new Error("Hồ sơ không khớp tình huống.");
    showRow({ exercise, version: 1, choice: null });
    $("reason").value = "";
    words("decisionError", "");
    words("confirmNote", "");
  }
''')
    js = section(js, '    $("customSeed").value', '    words("cfgError"', "")
    js = section(js, "  function recipe()", "  function confirmChoice", '''  function recipe() {
    return { seed: +$("seed").value, scenario: $("case").value };
  }
''')
    js = section(js, "      (local\n", '    show("why",', '''      "Lựa chọn chỉ giữ trong lượt này. Tải hồ sơ JSON để lưu trước khi mở lượt khác.";
''')
    js = once(js, '    const selected = $("why").hidden',
              '    if (current.choice || !$("confirm").open) return;\n    const selected = $("why").hidden')
    js = section(js, "    if (local) {", '    $("settlement").focus()', '''    if (!$("why").hidden && !isHold(selected)) throw new Error("Chọn lý do tạm dừng.");
    const answers = settleFor(x.recipe);
    showRow({ ...current, choice: selected, outcomes: answers, version: 2 });
    $("confirm").close();
''')
    js = section(js, "  async function history()", "  function save(", "")
    js = section(js, '    if (local) choose(', '    choose("event",', "")
    js = section(js, '    for (const id of ["pct"', '    $("cfg").addEventListener', "")
    js = once(js, 'local ? "Đang tính và kiểm sáu lịch…" : "Đang mở tình huống…"', '"Đang mở tình huống…"')
    js = once(js, '    ui("history", () => perform(history, "Đang đọc sổ…"));\n', '')
    js = section(js, '    show("history", local);', '    bind();', '''    words("setupNote", "Chọn một trong ba danh mục và bốn tình huống đã tính. Các tình huống cùng hạt có cùng lịch gốc.");
    words("how", "Nếu cần kiểm tra thêm, chọn Tạm dừng và ghi lý do. Quyết định này không có điểm. Dùng Tải hồ sơ JSON để lưu lựa chọn và sáu kết quả giả định. Trang không lưu lịch sử.");
  }
  perform(async () => {
''')
    js = once(js, "Lưu lý do, kết thúc lượt và mở kết quả giả định để đối chiếu.",
              "Ghi lý do cho lượt này và xem sáu kết quả giả định. Tải hồ sơ JSON để giữ lại.")
    return once(js, 'await launch({ seed: 3701, scenario: "combined" }, true);',
                'launch({ seed: 3701, scenario: "combined" });')



def page(files, icon):
    validate(files)
    scripts = [files["audit.js"], app(files)]
    css = files["desk.css"]
    need("</style" not in css.lower() and all("</script" not in s.lower() for s in scripts),
         "Script or style terminator")
    html = section(files["index.html"], "default-src 'self'", '"\n', core.policy(scripts))
    html = once(html, "</title>", " · Ngoại tuyến</title>")
    html = section(html, '    <link rel="stylesheet"', "</head>", f"    <style>{css}</style>\n  ")
    need(html.count("../mark.svg") == 2, "Desk icon links")
    html = html.replace("../mark.svg", icon)
    html = section(html, '          <a\n            href="https://github.com/',
                   "        </nav>", '          <a href="#changes">Đối chiếu lịch</a>\n')
    html = once(html, 'Hướng dẫn</button\n          ><button id="history" hidden>Lịch sử</button>',
                'Hướng dẫn</button>')
    html = section(html, '        <fieldset id="custom"', '        <p class="warning"', "")
    html = section(html, '    <dialog id="archive"', '    <dialog id="help"', "")
    return once(html, "</body>", "\n".join(f"<script>{s}</script>" for s in scripts) + "\n  </body>")


def verify(files, src, icon):
    html = files[DESK].decode()
    parser = core.Links()
    parser.feed(html)
    parser.close()
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    styles = re.findall(r"<style>(.*?)</style>", html, re.S)
    need(len(scripts) == html.count("<script") == 2 and parser.csp == [core.policy(scripts)]
         and scripts[0] == src["audit.js"], "Desk script integrity")
    need(styles == [src["desk.css"]] and not re.search(r"(?i)url\s*\(|@import", styles[0]),
         "Desk stylesheet")
    need("Ngoại tuyến" in html and core.NOTICE in html, "Missing notice")
    public = html.replace("http://www.w3.org/2000/svg", "")
    need(not re.search(r"(?i)(?:https?|file)://|/api/|location\.|localhost|\b[a-z]:[\\/]|/(?:home|Users)/"
                       r"|\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|eval|"
                       r"localStorage|sessionStorage|indexedDB|serviceWorker)\b", public), "Network or private path")
    for link in parser.links:
        core.route(DESK, link, files, {DESK:parser.ids}, icon)
    need(files[STUDIO].count(b'href="../desk/index.html"') == 1, "Desk route")
    refs = re.findall(r'case "([0-9]+-[a-z]+)": return JSON\.parse\((.*?)\);', scripts[1])
    expected = [(k,src[f"examples/{k}{suffix}.json"]) for suffix in ("","-outcomes") for k in KEYS]
    need([(k,json.loads(encoded)) for k,encoded in refs] == expected, "Embedded samples changed")
    need(scripts[1] == app(src), "Desk logic changed")
    for name, text in files.items():
        if name.endswith(".html"):
            need(b"connect-src 'none'" in text and not re.search(
                rb"\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b", text),
                "Network dependency")


def manifest(files):
    return "".join(f"{sha256(data).hexdigest()}  {name}\n"
                   for name, data in sorted(files.items()) if name != SUMS).encode()


def payload(docs=core.DOCS):
    docs = Path(docs)
    files = prior.payload(docs)
    need(files[SUMS] == manifest(files) and sha256(files[SUMS]).hexdigest() == PREVIOUS,
         "Earlier package differs from v2.1")
    src = read(docs)
    icon = core.ICON + b64encode((docs / "mark.svg").read_text(encoding="utf8").encode()).decode()
    files[DESK] = page(src, icon).encode()
    link = '<a href="../adaptive/index.html">Độ bền</a>'
    files[STUDIO] = once(files[STUDIO].decode(), link, link+'<a href="../desk/index.html">Điều phối</a>').encode()
    guide = once(files["HUONG-DAN.txt"].decode(), "v2.1\n", "v2.2\n")
    guide = once(guide, core.REVISION, VERSION)
    guide = once(guide, "Có thể mở trực tiếp từng trang", """6. Chọn Điều phối trong Studio hoặc mở desk/index.html.
   Xem quỹ và nhân sự, chọn lịch, đối chiếu thay đổi rồi chốt lựa chọn.
   Nếu chưa đủ căn cứ, chọn Tạm dừng, ghi lý do và xác nhận để xem
   sáu kết quả giả định. Chưa mô hình hóa chi phí chờ nên không chấm
   điểm tạm dừng. Tải hồ sơ JSON trước khi mở lượt khác.
   Trang có 12 mẫu tính sẵn, không chạy bộ giải, không lưu lịch sử.
   Dữ liệu cuối kỳ đã nằm trong tệp. Việc ẩn số chỉ để luyện tập.

Có thể mở trực tiếp từng trang
  desk/index.html            Ba danh mục, bốn tình huống, sáu cách xếp lịch
  adaptive/index.html        Năm nghiên cứu về độ bền""")
    files["HUONG-DAN.txt"] = guide.encode()
    verify(files, src, icon)
    files[SUMS] = manifest(files)
    return files


def build(out, *, check=False, docs=core.DOCS):
    target = Path(out)
    need(target.name.casefold() not in {"lab-offline-v2.0.zip","lab-offline-v2.1.zip"},
         "Keep the earlier package")
    meta = core.write_archive(target, payload(docs), check=check, docs=docs)
    return dict(meta, source=VERSION, exercises=len(KEYS), examples_sha256=DATA)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="Match an existing ZIP to a clean build")
    args = parser.parse_args()
    print(json.dumps(build(args.out, check=args.check), ensure_ascii=True))


if __name__ == "__main__":
    main()
