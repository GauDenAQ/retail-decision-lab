"""Assemble a local-only bundle and reject drift before writing or checking the ZIP."""

from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import re

from tools import portable_impact as prior
from tools.offline import build as core
from tools.offline.build import need
from tools.portable_desk import manifest, SUMS
from . import chapters, directory, sources

VERSION = "v2.4.1 · Danh mục ngoại tuyến"
GUIDE = f"""RETAIL DECISION LAB · {VERSION}
{core.NOTICE}

1. Giải nén cả gói rồi mở index.html bằng trình duyệt có bật JavaScript.
   Giữ nguyên các thư mục. Không cần cài Python hoặc khởi động máy chủ.
   Dùng nút Bản gốc để chuyển sang classic.html. Nút Danh mục mới đưa
   bạn trở lại. Không có liên kết ra mạng. Đổi trang có thể mất lựa chọn.

2. Trong Đề tài, tìm "hang doi" để mở P09. Chọn hạt và đổi đối chứng.
   Với đối chứng mạnh nhất, chênh lệch trung bình là −15,4 hồ sơ/ngày.
   Với cách đến trước, chênh lệch là +164,2. Nhãn lịch sử vẫn Kém hơn.
   Thử P13 để xem một ví dụ khác. Dữ liệu gốc có 100 cặp đề tài và hạt
   nhưng chỉ 10 giá trị hạt phân biệt. Mỗi bài dùng 5 hoặc 10 hạt.

3. Điểm càng cao càng tốt. Đối chứng mạnh nhất được chọn sau quan sát
   theo điểm trung bình. Hòa nếu hiệu tuyệt đối không quá 0,00000001.
   Tốt hơn đòi hỏi thắng mọi đối chứng ở từng lượt. Hòa hoặc Kém hơn
   đòi hỏi hòa hoặc thua đối chứng mạnh nhất ở mọi lượt. Các trường hợp
   còn lại là Hỗn hợp. Khoảng t chỉ để mô tả. Không cộng các đơn vị khác
   nhau. P04 có 6/10 lượt vượt trần vốn sau biến động dù đạt khi chốt.

4. Trong Dữ liệu, mở portfolio.csv (UTF-8, phân cách bằng dấu phẩy)
   hoặc portfolio.json. Có 335 hàng điểm, mỗi hàng là một quyết định.
   Tra theo project, seed và method. role nhận proposal (đề xuất),
   strongest (đối chứng mạnh nhất) hoặc reference (đối chứng khác).
   solve_minus_method là hiệu với từng đối chứng, để trống cho đề xuất.
   classification là xếp loại gốc cả đề tài. Thư mục portfolio có một
   JSON cho mỗi bài. Nếu trình duyệt tải tệp, mở bằng trình đọc văn bản.
   Tên tệp nguồn, lệnh chạy và mã băm của quyết định trong JSON chỉ dùng
   tra cứu khi có kho mã và dữ liệu gốc. Các hồ sơ quyết định thô,
   trình giải Python, Word và slide nằm ngoài gói mang theo này.

5. Các lối vào khác
   classic.html               44 kết quả cỡ nhỏ, bài tập ba khách
   studio/index.html          1.200 lượt chấm và 600 cặp
   studio/sandbox/index.html  Tự xếp lịch và thay ngân sách
   adaptive/index.html        1.500 lượt chấm của năm nghiên cứu
   adaptive/protocols.html    Giao thức chung và năm giao thức riêng
   desk/index.html            12 tình huống đổi lịch
   impact/index.html          Ba danh mục giữ chân, năm chính sách
                              và ba giả định

   Trên trang Độ bền, Chép thiết lập chỉ chép cấu hình đang chọn dưới
   dạng JSON. Nếu cần sao chép thủ công, làm theo hộp thoại trình duyệt.
   Trên trang Giữ chân, thử quỹ gốc của 8801, ghim lịch rồi tăng quỹ
   4.000 đồng. Bài tập chạy trên thiết bị. Kết quả ẩn chỉ để luyện tập.
   Xuất thông tin cần giữ trước khi tải lại trang.
   SHA256SUMS.txt chứa dấu kiểm SHA-256 của mọi tệp khác trong gói.
"""

# No remote URI even in plain text. The only CSS URL reference is the inline flow pattern.
FORBIDDEN = re.compile(
    r"(?i)(?:https?|ftp|file|wss?)://|github|www\.|localhost|/api/|@import|"
    r"\burl\s*\((?!#grid\))|[a-z]:[\\/]|/users/|/home/|"
    r"\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|"
    r"serviceWorker|localStorage|sessionStorage|indexedDB|eval)\b"
)
SCRIPT_COUNTS = {
    "index.html": 1, "classic.html": 1, "studio/index.html": 1,
    "studio/sandbox/index.html": 2, "adaptive/index.html": 2,
    "adaptive/protocols.html": 0, "desk/index.html": 2, "impact/index.html": 3,
}


def verify(files):
    need(files[SUMS] == manifest(files), "Inconsistent manifest")
    need(len(files) == 76, "Unexpected inventory")
    ids, routes, icon = {}, {}, None
    for name, data in files.items():
        need(re.fullmatch(r"[a-zA-Z0-9_./-]+", name) and not name.startswith("/")
             and ".." not in name, "Unsafe archive member")
        text = data.decode("utf8")
        need(not FORBIDDEN.search(text), f"Non-local reference in {name}")
        if not name.endswith(".html"):
            continue
        parsed = core.Links()
        parsed.feed(text)
        parsed.close()
        js = chapters.scripts(text)
        need(name in SCRIPT_COUNTS and len(js) == SCRIPT_COUNTS[name], f"Script count {name}")
        expected = core.policy(js) if js else (
            "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
        )
        need(parsed.csp == [expected], f"Unexpected CSP in {name}")
        need(core.NOTICE in text, f"Missing disclaimer in {name}")
        need("<script src" not in text and "<link rel=\"stylesheet\"" not in text, "External dependency")
        ids[name] = parsed.ids
        routes[name] = parsed.links
        if name == "index.html":
            icon = next((s for s in parsed.links if s.startswith(core.ICON)), None)
    need(set(routes) == set(SCRIPT_COUNTS), "Page inventory")
    need(icon and sha256(b64decode(icon[len(core.ICON):], validate=True)).hexdigest()
         == core.LOCK["mark.svg"], "Unexpected embedded icon")
    ids["classic.html"].update({"home", "flow", "practice", "results", *sources.IDS[:12]})
    for name, links in routes.items():
        for link in links:
            core.route(name, link, files, ids, icon)
    for pilot in sources.PILOTS:
        need(pilot in ids["adaptive/protocols.html"], "Missing pilot protocol")
    need(all(f"portfolio/{code}.json" in files for code in sources.IDS), "Missing detail")


def payload(docs=core.DOCS):
    src = sources.read(docs)
    files = prior.payload(docs)
    need(files[SUMS] == manifest(files) and sha256(files[SUMS]).hexdigest() == sources.PREVIOUS,
         "Previous edition is not the approved v2.3 package")
    table = sources.portfolio(src, files)
    directory.pages(files, src, table)
    chapters.chapters(files, src)
    files["HUONG-DAN.txt"] = GUIDE.encode()
    files[SUMS] = manifest(files)
    verify(files)
    return files


def build(out, *, check=False, docs=core.DOCS):
    """Use the previous deterministic ZIP writer. Never replace another edition."""
    target = Path(out)
    need(not re.fullmatch(r"lab-offline-v2\.[0-4](?:\.0)?\.zip", target.name, re.I),
         "Keep previous versions")
    need(not target.is_symlink() and target.resolve() == target.absolute(),
         "Use a direct target without redirections")
    need(not target.exists() or target.is_file(), "Expected regular ZIP path")
    files = payload(docs)
    # An existing archive is only checked. A mismatch must never replace it.
    result = core.write_archive(target, files, check=check or target.is_file(), docs=docs)
    return dict(result, source=VERSION, projects=16, pairs=100, decisions=335)
