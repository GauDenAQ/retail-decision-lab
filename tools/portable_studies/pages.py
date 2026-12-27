"""Source-specific rewrites. Keep the model and case data unchanged."""
from pathlib import Path
import re

from tools.offline import build as core
from tools.offline.build import need, once, section
from tools.portable_catalog.chapters import scripts
from tools.portable_course.pages import REPO, ROOT, STATIC

from . import sources

BACK = 'href="../index.html" aria-label="Trở về mục lục chuyên đề"'
OLD_NAV = '<nav aria-label="Trợ giúp">'
COURSE_NAV = OLD_NAV + '<a href="../index.html">← Mục lục chuyên đề</a>'
DATA = re.compile(r'<script type="application/json" id="period-(\d+)">([^<]*)</script>')
META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]+">')


def refill(html, code, src):
    # Parse the selected period on demand. No executable data or dynamic script loaders.
    items = "\n".join(
        f'<script type="application/json" id="period-{i}">{raw}</script>'
        for i, raw in enumerate(sources.periods(src), 1)
    )
    main = once(code[-1], "let C,state,data,pending;", "let C,state,data;")
    main = once(main, "    pending=null;\n    if (data?", "    if (data?")
    main = section(
        main, '    const script=document.createElement("script");', "\n  }\n\n  function render()",
        """    try {
      const row=$("period-"+state.position);
      data=M.load(JSON.parse(row.textContent),state.position);
    } catch {
      fail();
      return;
    }
    put("status","");
    render();""",
    )
    main = section(main, "    window.AtmLoad=item=>{", "\n  }\n\n  try {", "")
    main = once(main, 'Kiểm tra tệp "+C.files[state.position-1]+" và phiên bản dữ liệu.',
                "Hãy đối chiếu dấu của trang P13 với danh sách tệp.")
    code[-1] = main
    return once(html, "</body>", items + "\n</body>")


def shift(html, code):
    html = once(html, 'href="../appointments/"', 'href="../appointments/index.html"')
    html = once(html, f'<a href="{REPO}tree/main/research/shift_assignment">Mã nguồn ↗</a>', "")
    html = section(
        html, '<details id="runbox">', '<div class="spread"><p role="status"',
        '<p>12 ca đã chấm. Thay mức phí để so sánh các lịch có sẵn. '
        'Trang ngoại tuyến không lập lịch mới.</p>\n',
    )
    html = once(html, "mở thư mục dự án", "mở bản mã nguồn riêng ở thư mục gốc")
    main = section(code[-1], "  async function solve(e)", "  try {\n    const samples=", "")
    for old, new in [
        ("    setupLocal();\n", ""),
        ("    for(const key of available) addOption('scene',key,situations[key]);\n", ""),
        ("  const available=['absence','base','slowdown','cluster'];\n", ""),
        ("active.startsWith('live-')?'live-'+twin(d.scenario):", ""),
        ("active.startsWith('live-')?'Vừa tính trên máy':'Mẫu đã chấm'", "'Mẫu đã chấm'"),
        (", busy=false;", ";"),
        ("busy||!other", "!other"),
        ("!busy&&twin(", "twin("),
    ]:
        main = once(main, old, new)
    code[-1] = main
    return html


def roster(html):
    html = once(html, 'href="https://gaudenaq.github.io/retail-decision-lab/"', BACK)
    html = once(html, "← Retail Decision Lab</a>", "← Mục lục chuyên đề</a>")
    html = once(html, 'if (location.protocol !== "file:") el("home").setAttribute("href","../");', "")
    return section(html, "<footer>", "</footer>",
                   '<footer><a href="../index.html">← Mục lục chuyên đề</a>'
                   '<span>Trong bản mã nguồn riêng, xem research/roster_balance '
                   'và quality/roster_review.</span>')


def page(key, src):
    """Return the new page plus any independently readable data attachment."""
    html = once(src["index.html"], "</title>", " · Ngoại tuyến</title>")
    extra = {}
    if key == "roster":
        html = roster(html)
        code = scripts(html)
    else:
        code = [src[name] for name in sources.SCRIPTS[key]]
        css = src["app.css"]
        prefix = "" if key in ("shift", "appointments") else "./"
        html = once(html, f'<link rel="stylesheet" href="{prefix}app.css">',
                    "<style>" + css + "</style>")
        for file in sources.SCRIPTS[key]:
            html = once(html, f'<script defer src="{prefix}{file}"></script>', "")
        home = ROOT if key == "refill" else "../"
        # Explicit filenames are needed when opening extracted files on disk.
        need(html.count(f'href="{home}"') == (2 if key in ("reserve", "shift") else 1),
             "Unexpected home links")
        html = html.replace(f'href="{home}"', BACK)
        if key in ("reserve", "shift"):
            html = once(html, "← Retail Decision Lab</a>", "← Mục lục chuyên đề</a>")
        label = {"scale": "← Trang chính", "refill": "Retail Decision Lab <span>P13</span>"}
        html = once(html, label.get(key, "Retail Decision Lab") + "</a>", "← Mục lục chuyên đề</a>")
        if key == "refill":
            html = refill(html, code, src)
        if key == "shift":
            html = shift(html, code)
        if key == "appointments":
            html = html.replace('href="../shift/"', 'href="../shift/index.html"')
            if '<details id="trial">' not in html:
                html = once(html, "chưa xác nhận ngoài mẫu.",
                            "không dùng 1.024 ca của thử nghiệm đăng ký riêng.")
            html = once(html, "Trong kho mã,", "Trong bản mã nguồn riêng,")
        if key == "scale":
            _, raw = sources.extract(src["cases.js"], "const SCALE_DATA = ")
            extra["scale/cases.json"] = (raw + "\n").encode()
            html = once(html, '<a href="./cases.js">Mở số liệu kèm trang</a>',
                        '<a href="cases.json" download="P01.json">Tải số liệu JSON</a>')
        need(all("</script" not in js.lower() for js in code), "Unexpected script terminator")
        html = once(html, "</body>", "\n".join("<script>" + js + "</script>" for js in code)
                    + "\n</body>")
    html, n = META.subn(
        lambda _: '<meta http-equiv="Content-Security-Policy" content="' + core.policy(code) + '">',
        html,
    )
    need(n == 1, f"Unexpected CSP count for {key}")
    return {f"{key}/index.html": html.encode(), **extra}


SCALE_CARD = """<a class="tile" href="scale/index.html">
        <div class="tags"><b>P01</b> Xác nhận và thử tải</div>
        <h3>Phân bổ ngân sách theo khối</h3>
        <p>Đối chiếu mức tăng giá trị dự báo với phần thu hẹp khoảng cận. Tách mẫu chính khỏi thử tải đến 10 triệu hồ sơ.</p>
        <span class="open">Đọc số liệu từng khối →</span>
      </a>"""
SCALE_GUIDE = (
    "• Mở P01 Phân bổ ngân sách theo khối. Mẫu chính dùng 30 lượt ở quy mô 100.000 hồ sơ. "
    "Ba lượt ở mức 1 triệu và một lượt ở mức 10 triệu là mẫu lồng để thử tải. "
    "Không tính chung thành 34 lần thử độc lập. Chỉ có số liệu rút gọn, không kèm danh sách khách."
)
EDITION = "Chuyên đề 01"


def front(with_scale, trial, mark):
    here = Path(__file__).resolve().parent
    html = sources.lf(here / "home.html").decode("utf8")
    guide = sources.lf(here / "guide.txt").decode("utf8")
    html = once(html, "{{POLICY}}", STATIC).replace("{{MARK}}", mark)
    html = once(html, "{{COUNT}}", str(len(sources.modules(with_scale))))
    html = once(html, "{{SCALE}}", SCALE_CARD if with_scale else "")
    guide = once(guide, "{{SCALE}}", SCALE_GUIDE if with_scale else "")
    html = once(html, "{{TRIAL}}", "Xem riêng phần tóm tắt thử nghiệm 1.024 ca." if trial
                else "Bài tập này chỉ dùng mẫu đã xem khi thiết kế quy tắc.")
    guide = once(guide, "{{TRIAL}}", (
        "Mục kiểm định riêng chỉ tóm tắt đợt đăng ký trên 1.024 ca thiếu người. "
        "Phần tương tác chỉ dùng 30 hạt phát triển."
        if trial else "Bộ 1.024 ca đăng ký của P07 nằm ngoài hai bài này."
    ))
    edition = EDITION + (" · có P01 thử tải" if with_scale else "")
    return {
        name: once(once(t, "{{EDITION}}", edition), "{{NOTICE}}", core.NOTICE).encode()
        for name, t in [("index.html", html), ("HUONG-DAN.txt", guide)]
    }
