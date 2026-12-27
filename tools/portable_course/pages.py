"""Self-contained pages with inline, hash-allowlisted code and no network client."""
from base64 import b64encode
from html import escape
import json
import re

from tools.offline.build import ICON, NOTICE, need, once, policy, section
from .source import HERE, inspect, lf

REPO = "https://github.com/GauDenAQ/retail-decision-lab/"
ROOT = "../index.html"
STATIC = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'"
BACK = '<a class="brand" href="../index.html" aria-label="Về trang học ngoại tuyến">'
ORIGINAL = '<a class="brand" href="#home">'


def icon(src):
    return ICON + b64encode(src["docs/mark.svg"].encode()).decode()


def schedule(src):
    html = src["docs/scheduling/index.html"]
    html = once(html, '<button id="run" type="button" class="primary" hidden>Chạy trên máy</button>', "")
    html = once(html, 'aria-label="Mở Retail Decision Lab"', 'aria-label="Về trang học ngoại tuyến"')
    html = once(html, "Chạy tại thư mục gốc dự án với Python đã cài thư viện.",
                "Lệnh tham khảo cho bản mã nguồn có Python và thư viện riêng. Gói học chỉ có hồ sơ mẫu.")
    html = once(html, "Thử điều kiện mới</h2>",
                "Thử điều kiện mới</h2><p class=\"hint\">Chỉ kiểm sức chứa của lịch đang xem. "
                "Trang ngoại tuyến không giải lại bài toán.</p>")
    # Remove both ends of the local solver interface, even under ?local=1.
    model = section(src["docs/scheduling/model.js"], "  function local(location) {", "  return {methods,", "")
    model = once(model, "swap, local, submit, originalOpen", "swap, originalOpen")
    app = section(src["docs/scheduling/app.js"], "  async function run() {", "  function download() {", "")
    app = section(app, '  local = M.local(window.location);', '  for (const id of examples) listen(',
                  '  write("mode", "Ba hồ sơ ngoại tuyến");\n')
    app = section(app, '    write("runStatus", local ?\n      "Bấm', '    let input;',
                  '    write("runStatus", "Các lệnh bên dưới dành cho bản mã nguồn riêng.");\n')
    app = section(app, '      write("runStatus", local ?', '    } else if (sameLimits)',
                  '      write("runStatus", "Tái lập hồ sơ bằng hai lệnh trong bản mã nguồn riêng.");\n')
    app = section(app, '      const hint = local ?', '      write("lesson", start',
                  '      const hint = "Đặt 5 giây rồi xem hai lệnh ở phần Thử điều kiện mới.";\n')
    for old,new in [
        (", local = false, busy = false;", ";"),
        ('source === "local" ? "Lần chạy trên máy" : ', ""),
        ('source === "local" ? "lần chạy trên máy" : ', ""),
        ('    $("run").disabled = true;\n', ""),
        ('    $("run").disabled = busy || !local;\n', ""),
        ('  listen("run", "click", run);\n', ""),
        ('    if (!busy) preview();', '    preview();'),
        ('    if (busy) return;\n', ""),
        ('if (busy || source !== "open")', 'if (source !== "open")'),
        ("Hãy mở lại trang cùng đủ năm tệp.", "Hãy đối chiếu lại tệp đã giải nén."),
        ('new URLSearchParams(window.location.search).get("sample")', 'window.location.hash.slice(1)'),
    ]:
        app = once(app,old,new)
    return html, [src["docs/scheduling/cases.js"],model,app]


def stress(src):
    html = src["docs/stress/index.html"]
    html = once(html, f'{REPO}tree/main/quality/stress_release">Bằng chứng ↗',
                'summary.json">Số liệu JSON')
    html = once(html, f'{REPO}blob/main/quality/stress_release/summary.json', "summary.json")
    html = once(html, 'href="../studio/"', 'href="../catalog/studio/index.html"')
    html = once(html, '<div id="sources"', '<p class="fine">Đường dẫn tra cứu trong bản mã nguồn riêng</p>'
                '<div id="sources"')
    app = once(src["docs/stress/app.js"], 'const source = "'+REPO+'";\n', "")
    app = section(app, "  return links.map(([name,p])", "\n}",
                  """  return links.map(([name,p])=>'<span>'+name+' · <code>'+
    p.slice(p.indexOf("/")+1)+'</code></span>').join("");""")
    return html,[src["docs/stress/data.js"],app]


def practice(src, book):
    html = src["docs/practice/index.html"]
    html = once(html, f'{REPO}tree/main/training/defense">Bộ đề gốc ↗',
                '../catalog/index.html#projects">Danh mục đề tài')
    html = once(html, f'{REPO}tree/main/training">Lộ trình thực hành ↗', '../index.html">Về trang học')
    html = once(html, "để tự chấm hoặc tải bộ đề gốc", "để tự chấm và lưu bài làm")
    html = once(html, "Phần giải thích do bạn tự đánh giá.",
                "Phần giải thích do bạn tự đánh giá. Đường dẫn trong bài dành cho bản mã nguồn riêng.")
    link = re.compile(r'<a href="'+re.escape(REPO)+r'blob/main/([A-Za-z0-9_./-]+)" '
                      r'target="_blank" rel="noopener noreferrer">([^<]+)</a>')
    count = 0
    for p in book["problems"].values():
        for field in ("ask","answer"):
            p[field], n = link.subn(r'\2 (<code>\1</code>)',p[field])
            count += n
    need(count == 25, "Practice citation count")
    exercises = "const WORKBOOK = " + json.dumps(book,ensure_ascii=False,separators=(",",":")) + ";\n"
    model = once(src["docs/practice/model.js"], REPO+"tree/main/training/defense",
                 "Đường dẫn trong bản mã nguồn riêng · training/defense")
    return html,[exercises,model,src["docs/practice/app.js"]]


def page(key, html, scripts, css, mark):
    html = once(html, 'class="brand" href="../"', 'class="brand" href="'+ROOT+'"')
    html = html.replace('"../mark.svg"', '"'+mark+'"')
    html, count = re.subn(r'\s*<meta http-equiv="Content-Security-Policy"[^>]*>', "", html)
    need(count == int(key == "scheduling"), "Unexpected source CSP")
    html = once(html, '<meta charset="utf-8">', '<meta charset="utf-8">\n'
                '<meta http-equiv="Content-Security-Policy" content="'+policy(scripts)+'">')
    html, count = re.subn(r'[ \t]*<script[^>]*\bsrc="[^"]+"[^>]*></script>\n', "", html)
    need(count == len(scripts), "Unexpected source scripts")
    need(all("</script" not in s.lower() for s in scripts) and "</style" not in css.lower(),
         "Unsafe script or style terminator")
    css += "\ncode { overflow-wrap:anywhere }\n"
    html, count = re.subn(r'<link rel="stylesheet" href="[^"]+">',lambda _: "<style>"+css+"</style>",html)
    need(count == 1, "Unexpected stylesheet")
    return once(html,"</body>", "\n".join("<script>"+s+"</script>" for s in scripts)+"\n</body>").encode()


def course(src):
    book,decision = inspect(src)
    mark = icon(src)
    home = lf(HERE/"home.html").decode()
    for key, value in [("CSP",STATIC), ("ICON",mark), ("NOTICE",escape(NOTICE))] + [
        (k.upper(), f"{decision[k]:,}".replace(",", ".")) for k in ("score","upper","gap")
    ]:
        home = once(home, "{{"+key+"}}", value)
    files = {"index.html":home.encode(), "HUONG-DAN.txt":lf(HERE/"guide.txt"),
             "stress/summary.json":src["quality/stress_release/summary.json"].encode()}
    for key, contents, css in (
        ("scheduling",schedule(src),"app.css"),
        ("stress",stress(src),"stress.css"),
        ("practice",practice(src,book),"practice.css"),
    ):
        files[key+"/index.html"] = page(key,*contents,src[f"docs/{key}/{css}"],mark)
    return files
