"""Make each inherited chapter fully local, including the adaptive protocol links."""

from html import escape
import re

from tools.offline.build import NOTICE, need, once, policy, section
from .sources import PILOTS


def protocols(src):
    """Keep each protocol as escaped, wrapped plain text to preserve formulas and scope."""
    titles = ["P02 · Biểu phí", "P03 · Tái tục", "P04 · Hạn mức", "P09 · Điều ca", "P13 · Tiếp quỹ"]
    pages = [("all", "Giao thức chung", src["pilots/CONTRACT.md"])]
    for code, label in zip(PILOTS, titles):
        pages.append((code, label, src[f"pilots/{code}/PROTOCOL.md"]))
    toc = "".join(f'<a href="#{key}">{title}</a>' for key, title, _ in pages)
    body = "".join(
        f'<section id="{key}"><h2>{title}</h2><pre>{escape(content)}</pre>'
        '<a href="#top">Mục lục ↑</a></section>'
        for key, title, content in pages
    )
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Giao thức thử độ bền · Ngoại tuyến</title>
<style>
body{{max-width:54rem;margin:auto;padding:1.3rem;color:#153738;background:#f8faf8;
font:1.05rem/1.6 system-ui,sans-serif}} a{{color:#006a60;text-underline-offset:.18em}}
nav{{display:flex;flex-wrap:wrap;gap:1rem}} section{{border-top:1px solid #b8cbc6;
margin-top:2rem}} pre{{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere}}
</style></head><body id="top">
<nav><a href="index.html">← Về Độ bền</a><a href="../index.html">Danh mục</a></nav>
<h1>Giao thức thử độ bền</h1><p>{NOTICE}</p>
<p>Năm nghiên cứu có 500 hạt, tách riêng danh mục gốc. Các đề cương bên dưới
giữ nguyên văn bản trước thử nghiệm. Đường dẫn trong đề cương chỉ là tên tệp
trong kho mã nguồn. Phân tích xác nhận dùng quy tắc chung.</p>
<p><strong>Đính chính P03.</strong> Lượt đầu dừng ở hạt thứ 63 do đối chứng
có nghiệm khả thi tốt hơn. Bảng Độ bền loại toàn bộ đợt này, dùng 100 hạt
thay thế cho riêng P03 và giữ nguyên bốn nhóm còn lại.</p>
<nav>{toc}</nav>{body}</body></html>
""".encode()


def adaptive(html):
    """Remove release routes. Copy plain settings only, never a public or file URL."""
    html = section(
        html, "                CSV chỉ ghi điểm.", "              </p>",
        """                CSV chỉ ghi điểm. Gói ngoại tuyến không chứa hồ sơ quyết định thô.
                Lệnh dưới đây dành cho bản mã nguồn có môi trường Python riêng.
                Chọn thư mục đầu ra chưa tồn tại.
""",
    )
    html = section(
        html, '    el("protocolLink").href =', '    el("rival").replaceChildren(',
        '    el("protocolLink").href = "protocols.html#" + name;\n',
    )
    html = section(
        html, "  function share() {", "  async function load() {",
        """  function share() {
    copy(JSON.stringify({study:state.name, vs:state.method, track:state.track,
      weights:state.w, seed:state.seed, scenario:state.scenario}));
  }
""",
    )
    pattern = r'href="https://[^"]+/pilots/CONTRACT\.md"'
    html, n = re.subn(pattern, 'href="protocols.html"', html)
    need(n == 4, "Unexpected protocol links")
    html, n = re.subn(r'href="https://[^"]+/adaptive/README\.md"', 'href="protocols.html#all"', html)
    need(n == 1, "Unexpected adaptive references")
    for old, new in (
        ("Chép liên kết web", "Chép thiết lập"),
        ("Đọc giao thức trên GitHub", "Đọc giao thức kèm theo"),
        ("Bằng chứng và giới hạn ↗", "Giao thức và giới hạn ↗"),
        ("Mở trang qua HTTPS hoặc localhost để kiểm tra mã băm.", "Có thể so với tệp SHA256SUMS.txt."),
        ("Quá thời gian tải dữ liệu. Kiểm tra kết nối rồi thử lại.", "Quá thời gian kiểm tra dữ liệu."),
        ("Không tải hoặc đọc được dữ liệu công bố. Kiểm tra kết nối và hai tệp của trang.",
         "Không đọc được dữ liệu kèm theo. Hãy giải nén lại toàn bộ gói."),
    ):
        html = once(html, old, new)
    return html


def scripts(page):
    return re.findall(r"<script>(.*?)</script>", page, re.S)


def chapters(files, src):
    files["adaptive/protocols.html"] = protocols(src)
    for chapter in ("studio", "desk", "adaptive"):
        key = chapter + "/index.html"
        page = original = files[key].decode()
        if chapter == "adaptive":
            page = adaptive(page)
        # The SVG namespace is an identifier. Read it from a native SVG element in this
        # HTML document so even a literal URI scan can reject all http(s) text in the ZIP.
        anchor = "<script>" + scripts(page)[0] + "</script>"
        page = once(
            page, anchor,
            '<svg id="svg-ns" aria-hidden="true" width="0" height="0" style="display:none"></svg>\n'
            + anchor,
        )
        page = once(
            page, 'document.createElementNS("http://www.w3.org/2000/svg",',
            'document.createElementNS(document.getElementById("svg-ns").namespaceURI,',
        )
        page = once(page, policy(scripts(original)), policy(scripts(page)))
        if chapter == "studio":
            page = page.replace("github", "offline-badge")
        files[key] = page.encode()
