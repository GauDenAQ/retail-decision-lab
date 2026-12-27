"""Attach the reviewed public directory to the already offline v2.3 runtime."""

import csv
from io import StringIO
import json
import re

from tools.offline.build import NOTICE, need, once, policy, section

REPORTS = """  function reports(){
    return `<section id="pd-reports">${head('03 / Dữ liệu','Đọc kết quả ngoại tuyến',
      'Điểm càng cao càng tốt. Mỗi đề tài có đơn vị riêng. Các bảng này chứa kết quả đã lưu từ lần chạy gốc.')}
      <div class="pd-papers">
        <div><span><b>Danh mục 16 đề tài</b><small>100 cặp đề tài và hạt, 335 điểm số</small></span>
          <a href="portfolio.csv" download="portfolio.csv">Tải CSV ↓</a>
          <a href="portfolio.json">JSON ↗</a></div>
        <div><span><b>Hướng dẫn đối chiếu</b><small>Cách chọn đối chứng, đọc nhãn và đơn vị</small></span>
          <a href="HUONG-DAN.txt">Đọc ↗</a><a href="SHA256SUMS.txt">SHA-256 ↗</a></div>
        <div><span><b>Giao diện gốc</b><small>44 lượt cỡ nhỏ và bài tập ba khách</small></span>
          <a href="classic.html">Mở ↗</a><a href="catalog.json">JSON ↗</a></div>
      </div>
    </section>`
  }

"""

TRAIL = """    <aside class="pd-trail">
      <div><span class="pd-index">04 / Tự kiểm</span><h2>Đổi đối chứng, kiểm lại kết luận</h2>
      <p>Thử P09. Đề xuất thua cả năm lượt trước đối chứng “Tối ưu ca, gần hạn trước”.
      Đổi sang quy tắc “Đến trước” để xem chênh lệch đổi chiều.</p></div>
      <div class="pd-foot"><a href="#evidence/P09/3127/roster_edf">Mở P09 →</a>
        <a href="#evidence/P13">Thử thêm P13 →</a></div>
      <small>Không kèm hồ sơ quyết định thô, báo cáo Office hay môi trường giải.
      Có thể đối chiếu điểm và mã băm khi không có mạng.</small>
    </aside>`
"""


def csv_table(table):
    output = StringIO(newline="")
    fields = (
        "project", "seed", "method", "role", "score", "unit", "n", "n_unit",
        "solve_minus_method", "classification", "input_sha256", "decision_sha256", "notice",
    )
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(fields)
    for p in table["projects"]:
        for r in p["runs"]:
            values = r["scores"]
            for key, score in values.items():
                role = "proposal" if key == "solve" else (
                    "strongest" if key == p["comparator"] else "reference"
                )
                writer.writerow([
                    p["project"], r["seed"], key, role, score, p["unit"], p["n"], p["n_unit"],
                    "" if key == "solve" else values["solve"] - score, p["outcome"],
                    r["input_hash"], r["decision_hashes"][key], NOTICE,
                ])
    return output.getvalue().encode("utf-8-sig")


def block(text, first, last):
    need(text.count(first) == text.count(last) == 1, f"Directory boundaries {first}")
    a, b = text.index(first), text.index(last)
    need(a < b, "Reversed boundaries")
    return text[a:b]


def directory(source):
    js = block(source, "function verifyDirectory(snapshot)", "// END DIRECTORY")
    js = section(js, "  const source = path", "  const study =", "")
    js = section(js, "  const safeStudio =", "  let selected =", "")
    js = section(js, "  const files = [", "  const series =", "")
    js = section(js, "  function reports(){", "  function showcase(){", REPORTS)
    js = section(js, '    <aside class="pd-trail">', "    document.querySelectorAll('[data-focus-case]')", TRAIL)
    js = section(js, "    const fileLink=", "    const prefix=", "")
    js = section(js, "    const sample =", "    main.innerHTML=", "")
    js = section(
        js, '        <div class="pd-foot">${links.map(', "        </div>",
        """        <div class="pd-foot"><a href="portfolio/${id}.json">Hồ sơ JSON ↗</a>
          <a href="#reports">Dữ liệu kèm theo</a><a href="classic.html#results">Bảng gốc →</a></div>
""",
    )
    js = section(
        js, "          <p>Lệnh chạy mới</p>", "          <details><summary>SHA-256",
        """          <p>Tra trong portfolio.csv theo mã đề tài, hạt và phương pháp.</p>
          <code>${id} · ${row.seed} · solve / ${ref}</code>
""",
    )
    for old, new in [
        ("${safeStudio('impact/')}impact/", "impact/index.html"),
        ("${safeStudio(path)+path}", "${path}index.html"),
        ("${fileLink(p.warning_path,'Căn cứ và giới hạn')}", '<a href="HUONG-DAN.txt">Cách đọc và giới hạn ↗</a>'),
        ('href="${gh}/releases/download/v2.4.0/${archive.name}">Tải dữ liệu gốc',
         'href="portfolio.csv" download="portfolio.csv">Tải bảng điểm'),
        ("Chọn một hạt để xem lệnh tái tạo và mã băm.", "Chọn một hạt để xem cách tra điểm và mã băm."),
        ("Dấu băm dùng cho dữ liệu gốc. Kết quả giải lại có thể khác theo thư viện, giới hạn thời gian và cấu hình máy.",
         "Mã băm chỉ định danh tệp gốc. Các tệp quyết định thô nằm ngoài gói này."),
        ("Ngân hàng bán lẻ &nbsp; / &nbsp; AI &amp; Tối ưu hóa", "Ngoại tuyến &nbsp; / &nbsp; 16 đề tài"),
        ("Báo cáo']", "Dữ liệu']"),
        ("đề tài có mã chạy", "đề tài"),
        ("Vui lòng tải lại trang để nhận bảng số liệu mới nhất.", "Thiếu bảng đã đóng gói."),
        ("Hãy tải lại trang.", "Hãy giải nén lại toàn bộ gói."),
        ("Mỗi kết quả đều có thể kiểm đến từng lượt chạy.", "Xem điểm đã lưu của từng lượt chạy."),
    ]:
        js = once(js, old, new)
    old = 'href="${source(\'publication/evidence/README.md\')}"'
    need(js.count(old) == 2, "Expected two how-to links")
    return js.replace(old, 'href="HUONG-DAN.txt"')


def pages(files, sources, table):
    """Leave the original interaction logic accessible on both entry pages."""
    html = files["index.html"].decode()
    (js,) = re.findall(r"<script>(.*?)</script>", html, re.S)
    sandbox = '<a class="repo" href="studio/sandbox/index.html">Xếp ca →</a>'
    classic = once(html, sandbox, '<a class="repo" href="index.html">Danh mục mới →</a>')
    files["classic.html"] = classic.encode()
    html = once(html, sandbox, '<a class="repo" href="classic.html">Bản gốc →</a>')
    html = once(html, "Ngoại tuyến</title>", "Ngoại tuyến · v2.4.1</title>")
    html = section(
        html, "<style>", "</style>",
        "<style>" + sources["docs/style.css"],
    )
    js_new = once(js, "function navigate(){", directory(sources["docs/app.js"]) + "function navigate(){")
    js_new = once(js_new, " if(p)sandbox(p)", " if(directory(hash))return\n if(p)sandbox(p)")
    js_new = once(js_new, "window.addEventListener('hashchange',navigate)",
                  "verifyDirectory(catalog)\nwindow.addEventListener('hashchange',navigate)")
    html = once(html, policy([js]), policy([js_new]))
    packed = json.dumps(table, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    safe = packed.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    tag = '<script type="application/json" id="portfolio-data">' + safe + "</script>\n"
    html = once(html, "<script>" + js + "</script>", tag + "<script>" + js_new + "</script>")
    files["index.html"] = html.encode()
    files["portfolio.json"] = (packed + "\n").encode()
    files["portfolio.csv"] = csv_table(table)
    for project in table["projects"]:
        detail = {"notice": NOTICE, **project}
        files["portfolio/" + project["project"] + ".json"] = (
            json.dumps(detail, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        ).encode()
