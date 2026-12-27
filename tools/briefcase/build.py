"""Build a deterministic presentation kit from the published inventory only."""
from base64 import b64decode
import json
from pathlib import Path
import re

from replay_view import build as replay
from tools.offline import build as core
from tools.offline.build import need
from tools.portable_course.build import digest
from tools.portable_course.pages import STATIC
from tools.portable_desk import SUMS, manifest
from tools.portable_studies import build as studies


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = "v3.0.0"
MATERIALS = "3e725f6bc039b3de56da5b8330a8c79c07b0d99dd68f22de8c7423f83660fb5d"
SCORES = "a0f093947002220f4aa9ecdeec9743017e75285064ba20693a4bcd3a4d46e470"
REPLAY = "1214d6ae0ff7de8f0be107e625932a52c6b79b6c17f6171d985d25c16a1f4ac5"
STUDIES = "efae1d78b26d7a0eab3233e3d41348a2acdcb8730f0ffa15a280a580da3b432c"
TABLE = re.compile(r"^\| ([^|\n]*) \| \[Word\]\((reports/[^)\n]+\.docx)\) "
                   r"\| \[PowerPoint\]\((reports/[^)\n]+\.pptx)\) \|", re.M)
BOOKS = "hoc/"
DOCS = "tai-lieu/"


def source(path, expected=None):
    """Read exact bytes only from regular files at their approved location."""
    need(path.is_relative_to(ROOT) and path.is_file() and not path.is_symlink()
         and path.resolve(strict=True) == path, f"Tệp thiếu hoặc sai đường dẫn · {path.name}")
    raw = path.read_bytes()
    need(expected is None or digest(raw) == expected, f"Sai SHA-256 · {path.name}")
    return raw


def inventory():
    # The manifest is not generated from a scan. Authenticate it before using
    # even one path. The Markdown table is used only as an ordered cross-check.
    raw = source(HERE / "materials.json").replace(b"\r\n", b"\n")
    need(digest(raw) == MATERIALS, "Dấu danh mục tài liệu đã đổi")
    info = json.loads(raw)
    pairs = info["pairs"]
    need(info["schema"] == "retail-briefcase/1" and info["notice"] == core.NOTICE
         and len(pairs) == 14, "Sai phiên bản hoặc số cặp tài liệu")
    table = TABLE.findall(source(ROOT / "README.md").decode("utf-8-sig"))
    need(table == [(q["title"], q["word"]["path"], q["slides"]["path"]) for q in pairs],
         "Bảng Word và PowerPoint của README.md không khớp danh mục")
    return pairs


def materials():
    files = {}
    for i, pair in enumerate(inventory(), 1):
        need(pair["number"] == f"{i:02d}", "Sai thứ tự tài liệu")
        for role, ext in [("word", ".docx"), ("slides", ".pptx")]:
            item = pair[role]
            name = item["path"]
            need(re.fullmatch(r"reports/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+" + re.escape(ext), name),
                 "Đường dẫn tài liệu không hợp lệ")
            dest = f"{DOCS}{i:02d}/{Path(name).name}"
            files[dest] = source(ROOT / name, item["sha256"])
    need(len(files) == len(set(map(digest, files.values()))) == 28, "Thiếu hoặc trùng tài liệu")
    return files


def extras():
    # These two published files must be copied byte-for-byte. In particular
    # the existing, optional source links on the replay page are preserved.
    scores = source(ROOT / "runs/summary.csv", SCORES)
    page = source(ROOT / "docs/replay/index.html", REPLAY)
    need(replay.render() == page, "Trang đối chiếu khác sổ điểm phát lại")
    return {"bang-diem.csv": scores, "doi-chieu.html": page}


class Landing(core.Links):
    """Permit only static anchors and the optional audited embedded mark."""
    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.library = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        need(len(a) == len(attrs) and tag not in {"script", "form", "template"} and
             not any(k.endswith(":href") for k in a), "Phần tử hoặc thuộc tính không hợp lệ")
        if "http-equiv" in a:
            need(tag == "meta" and a.get("content"), "Thiếu nội dung CSP")
        super().handle_starttag(tag, attrs)
        if tag == "a":
            need(a.get("href") and "src" not in a, "Thiếu đường dẫn trong thẻ liên kết")
            self.anchors.add(a["href"])
            label = a.get("aria-label", "") or ""
            if label.startswith(("Word · ", "PowerPoint · ")):
                self.library.append((a["href"], label))
        elif "href" in a or "src" in a:
            icon = a.get("href") if tag == "link" and a.get("rel") == "icon" else (
                   a.get("src") if tag == "img" else None)
            need(icon and icon.startswith(core.ICON) and not {"href", "src"} <= a.keys()
                 and digest(b64decode(icon[len(core.ICON):], validate=True)) == core.LOCK["mark.svg"],
                 "Chỉ dùng biểu trưng nhúng đã kiểm")


def check_appointment(html):
    """Recompute both bars and the exception from the registered comparison rows."""
    import csv
    from io import StringIO
    raw = source(ROOT / "reports/appointment/trial/observations.csv").replace(b"\r\n", b"\n")
    need(digest(raw) == "a99cac1b2aaf6f62a94bd1b38f6c8fad1c6d280d0bb70241eb838d15438f8758",
         "Sai dấu so sánh giữ hẹn")
    rows = [r for r in csv.DictReader(StringIO(raw.decode("utf-8-sig"))) if r["policy"]=="R30"]
    need([int(r["index"]) for r in rows] == list(range(1024)), "Thiếu lịch so sánh")
    gain, fewer = [], []
    for r in rows:
        need(r["delay"] == "30" and r["fee"] == "14000", "Sai quy tắc giữ hẹn")
        def totals(prefix):
            late = int(r[prefix+"cancelled"]) + int(r[prefix+"delayed"])
            return int(r[prefix+"score"]) - 14000*late, late
        a, x = totals("")
        b, y = totals("ref_")
        gain.append(a-b)
        fewer.append(y-x)

    def bars(data):
        return [sum(v>0 for v in data), sum(v==0 for v in data), sum(v<0 for v in data)]
    scale = bars(gain) + bars(fewer)
    conflict = sum(a>0 and b<0 for a,b in zip(gain,fewer))
    labels = ("cao hơn","bằng","thấp hơn","ít hơn","bằng","nhiều hơn")
    need(re.findall(r'<span style="flex:(\d+)"></span>', html) == list(map(str, scale))
         and re.findall(r'<span>([0-9]+ [^<]+)</span>', html) ==
             [f"{v} {k}" for v,k in zip(scale,labels)], "Biểu đồ giữ hẹn")
    need(f"giảm {sum(fewer)} cuộc hẹn" in html and f"trong {scale[5]} ca" in html
         and f"<b>{conflict} ca</b>" in html and "1.024 ca mô phỏng" in html
         and "xem ca 824" in html and gain[824] == 46153 and fewer[824] == -4,
         "Dẫn chứng giữ hẹn")


def check_home(raw, files):
    html = raw.decode("utf-8-sig")
    need(core.NOTICE in html and not re.search(
        r"(?i)@import\b|\burl\s*\(|(?:https?|ftp|file|wss?)://|[a-z]:[\\/]", html),
        "Trang đầu thiếu nhãn hoặc có tài nguyên ngoài")
    check_appointment(html)
    parsed = Landing()
    parsed.feed(html)
    parsed.close()
    need(parsed.csp == [STATIC], "Sai CSP trang đầu")
    required = {name for name in files if name.startswith(DOCS)}
    required.update(("bang-diem.csv", "doi-chieu.html", "hoc/index.html"))
    need(len(required) == 31 and required <= parsed.anchors, "Thiếu lối vào từ trang đầu")
    need("doi-chieu.html#P13/9001" in parsed.anchors, "Thiếu ví dụ P13 hạt 9001")
    expected = [(f"{DOCS}{q['number']}/{Path(q[role]['path']).name}", f"{name} · {q['title']}")
                for q in inventory() for role, name in (("word", "Word"), ("slides", "PowerPoint"))]
    need(parsed.library == expected, "Sai thứ tự hoặc nhãn tài liệu trong thư viện")
    for href in parsed.anchors:
        if href == "doi-chieu.html#P13/9001":
            need("doi-chieu.html" in files, "Thiếu bàn tính")
        elif href.startswith("#"):
            need(href[1:] and href[1:] in parsed.ids, "Sai đích trong trang đầu")
        else:
            need(href in files and (href in required or href == SUMS or href.startswith(BOOKS)),
                 "Sai đường dẫn trong gói")


def lessons():
    files = studies.payload(with_scale=True)
    need(len(files) == 93 and files[SUMS] == manifest(files) and digest(files[SUMS]) == STUDIES,
         "Sai bộ học 93 tệp, bản có thử tải và kiểm định giữ hẹn")
    return {BOOKS + path: content for path, content in files.items()}


def payload():
    files = materials()
    files.update(extras())
    files["index.html"] = source(HERE / "home.html")
    files.update(lessons())
    files[SUMS] = manifest(files)
    need(len(files) == len(set(k.casefold() for k in files)) == 125 and
         all(re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+", k) and ".." not in k
             for k in files), "Danh sách tệp không an toàn hoặc sai số lượng")
    check_home(files["index.html"], files)
    return files


def build(out, *, check=False):
    """Create by atomic no-clobber hard link, or verify without writing anything."""
    target = studies.destination(out)
    if check:
        need(target.is_file(), "Không tìm thấy ZIP để kiểm")
    files = payload()
    if not check and not target.exists():
        studies.create(target, files)
    # Exact canonical byte comparison precedes decompression of any supplied ZIP.
    raw, checked = studies.read_checked(target, files)
    need(checked[SUMS] == manifest(checked), "Bảng SHA-256 của gói không khớp")
    return dict(notice=core.NOTICE, version=VERSION, verified=True, files=len(checked),
                html=sum(k.endswith(".html") for k in checked),
                pairs=14, studies=sum(k.startswith(BOOKS) for k in checked),
                bytes=len(raw), sha256=digest(raw), manifest=digest(checked[SUMS]),
                study_manifest=digest(checked[BOOKS + SUMS]))
