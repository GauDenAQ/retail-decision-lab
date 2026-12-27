"""Build or verify the pinned offline study snapshots without running optimization."""
from base64 import b64decode
from io import BytesIO
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from tools.offline import build as core
from tools.offline.build import need, once
from tools.portable_catalog.build import FORBIDDEN
from tools.portable_catalog.chapters import scripts
from tools.portable_course import build as course
from tools.portable_course.pages import STATIC
from tools.portable_desk import SUMS, manifest

from . import pages, sources

# Key = (include scale, source includes the P07 registered trial note)
INVENTORIES = {
    (False, False): "6d3636f34502fec5014deda2c309b7cbe70f0f91940e11f88bb8e4e3e520dd89",
    (False, True): "4f190c89a90cce1bdf3d73f007f72cc4a53d3bb4106b3ce0df2e91ffbf47bd32",
    (True, False): "c9eaa5b06a7e37e19fd67ce51730e9c6c966d108149fe1f2be09d3d7da5d7877",
    (True, True): "efae1d78b26d7a0eab3233e3d41348a2acdcb8730f0ffa15a280a580da3b432c",
}
BASE_HASH = "13b9f321bce52481a8e1a1f3dfdae091d6c5fca69dfa273825ac36e394e20915"
SVG_NS = '.createElementNS("http://www.w3.org/2000/svg",'
PREFIX = "course/"
LIMIT = 12 * 2**20
digest = course.digest


def base_course():
    """Keep all lessons unchanged. Only the home page gains a way back."""
    files = course.payload()
    need(course.VERSION == "v2.7.0" and digest(files[SUMS]) == BASE_HASH, "Sai phiên bản bộ học")
    home = files["index.html"].decode()
    files["index.html"] = once(home, pages.OLD_NAV, pages.COURSE_NAV).encode()
    files[SUMS] = manifest(files)
    mark = re.search(r'<img src="(data:image/svg\+xml;base64,[^"]+)"', home)
    need(mark is not None, "Thiếu biểu trưng")
    return {PREFIX + k: v for k, v in files.items()}, mark[1]


def verify_course(files):
    base = {k[len(PREFIX):]: v for k, v in files.items() if k.startswith(PREFIX)}
    need(len(base) == 83 and "index.html" in base and base.get(SUMS) == manifest(base),
         "Sai danh sách tệp bộ học")
    base["index.html"] = once(base["index.html"].decode(), pages.COURSE_NAV, pages.OLD_NAV).encode()
    base[SUMS] = manifest(base)
    need(digest(base[SUMS]) == BASE_HASH, "Sai bản nền v2.7.0")
    course.verify(base)


def trial_note(files):
    return b'<details id="trial">' in files["appointments/index.html"]


def compose(with_scale):
    files, mark = base_course()
    for key in sources.modules(with_scale):
        src = sources.checked(key, sources.read(key))
        files.update(pages.page(key, src))
    files.update(pages.front(with_scale, trial_note(files), mark))
    files[SUMS] = manifest(files)
    return files


def inspect_page(name, html):
    period_ids = [int(v[1]) for v in pages.DATA.finditer(html)]
    need(period_ids == (list(range(1, 33)) if name == "refill/index.html" else []),
         "Sai số lượng hoặc thứ tự kỳ")
    if period_ids:
        # JSON was parsed and checked at build time. It is never executable.
        html = pages.DATA.sub("", html)
    parsed = core.Links()
    parsed.feed(html)
    parsed.close()
    head = name.split("/")[0]
    js = scripts(html)
    count = (len(sources.SCRIPTS[head]) or 1) if head in sources.SCRIPTS else 0
    need(len(js) == count and html.count("<script") == count,
         f"Sai số khối mã tại {name}")
    need(parsed.csp == [core.policy(js) if js else STATIC], f"Sai quyền chạy mã tại {name}")
    need(core.NOTICE in html and "{{NOTICE}}" not in html and 'rel="stylesheet"' not in html,
         f"Thiếu nhãn hoặc còn tài nguyên ngoài tại {name}")
    # An SVG namespace is an identifier, not an external request.
    need(html.count(SVG_NS) == int(head in ("reserve", "refill")), f"Sai định danh SVG tại {name}")
    need(not FORBIDDEN.search(html.replace(SVG_NS, "")), f"Còn thao tác ngoài gói tại {name}")
    if name != "index.html":
        need(pages.ROOT in parsed.links and "← Mục lục chuyên đề" in html, f"Thiếu đường về tại {name}")
    return parsed


def verify(files, with_scale):
    need(files.get(SUMS) == manifest(files), "Sai bảng SHA-256")
    verify_course(files)
    topics = {k + "/index.html" for k in sources.modules(with_scale)}
    front = {"HUONG-DAN.txt", SUMS, "index.html", *topics}
    if with_scale:
        front.add("scale/cases.json")
    need({k for k in files if not k.startswith(PREFIX)} == front, "Thiếu hoặc thừa tệp")
    pages_by_path = {}
    for name in sorted(front):
        if name == SUMS:
            continue
        text = files[name].decode("utf8")
        if name.endswith(".html"):
            pages_by_path[name] = inspect_page(name, text)
        else:
            need(core.NOTICE in text and not FORBIDDEN.search(text), "Thiếu nhãn hoặc chứa URL")
    links = pages_by_path["index.html"].links
    need({*topics, "course/index.html", "course/catalog/index.html#projects",
          "course/practice/index.html", SUMS, "HUONG-DAN.txt"} <= set(links), "Thiếu lối vào")
    icon = next((v for v in links if v.startswith(core.ICON)), None)
    need(icon and digest(b64decode(icon[len(core.ICON):], validate=True)) == core.LOCK["mark.svg"],
         "Sai biểu trưng")
    ids = {name: parser.ids for name, parser in pages_by_path.items()}
    # The catalog renders a hash route with JavaScript.
    ids["course/catalog/index.html"] = {"projects"}
    for name, parser in pages_by_path.items():
        for link in parser.links:
            if name == "index.html" and link.startswith("#"):
                need(link[1:] in parser.ids, "Sai liên kết nội trang")
            else:
                core.route(name, link, files, ids, icon)
    for a, b in (("shift", "appointments"), ("appointments", "shift")):
        need(f"../{b}/index.html" in pages_by_path[a + "/index.html"].links, "Thiếu liên kết P07")
    need(digest(files[SUMS]) == INVENTORIES[with_scale, trial_note(files)], "Sai dấu nội dung ấn bản")


def payload(with_scale=False):
    files = compose(with_scale)
    verify(files, with_scale)
    return files


def destination(path):
    target = Path(path).absolute()
    need(target.suffix.lower() == ".zip" and target.resolve() == target
         and not target.is_symlink() and not target.resolve().is_relative_to(core.DOCS)
         and (not target.exists() or target.is_file()), "Chọn tệp ZIP trực tiếp bên ngoài docs/")
    return target


def read_checked(target, files):
    need(target.is_file() and not target.is_symlink() and 0 < target.stat().st_size < LIMIT,
         "Thiếu ZIP hoặc vượt giới hạn dung lượng")
    raw = target.read_bytes()
    # No extraction and no decompression of unknown input before a canonical byte comparison.
    return raw, course.checked_bytes(raw, files)


def files_for_test(argument="", with_scale=False):
    """Read a pinned build for Node, even while two branches are being integrated."""
    if not argument:
        files = payload(with_scale)
        return course.checked_bytes(core.archive(files), files)
    target = destination(argument)
    need(target.is_file() and 0 < target.stat().st_size < LIMIT, "Sai kích thước ZIP")
    raw = target.read_bytes()
    with ZipFile(BytesIO(raw)) as packed:
        names = packed.namelist()
        need(len(names) == (93 if with_scale else 91) and names == sorted(set(names))
             and SUMS in names and packed.getinfo(SUMS).file_size < 16000, "Sai danh mục ZIP")
        listed = packed.read(SUMS)
        need(digest(listed) in {INVENTORIES[with_scale, trial] for trial in (False, True)},
             "Chưa phê duyệt bảng SHA-256")
        entries = {v[66:]: v[:64] for v in listed.decode().splitlines()}
        need(set(names) == {*entries, SUMS}
             and sum(x.file_size for x in packed.infolist()) < 40 * 2**20, "Sai thành phần ZIP")
        files = {SUMS: listed}
        for name, expected in entries.items():
            files[name] = packed.read(name)
            need(digest(files[name]) == expected, f"Sai nội dung {name}")
    verify(files, with_scale)
    return course.checked_bytes(raw, files)


def create(target, files):
    """Create a complete ZIP locally without replacing a file created by someone else."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, suffix=".partial", delete=False) as writer:
        temporary = Path(writer.name)
        try:
            writer.write(core.archive(files))
            writer.flush()
            os.fsync(writer.fileno())
        except BaseException:
            writer.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        read_checked(temporary, files)
        os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def build(out, *, with_scale=False, check=False):
    target = destination(out)
    files = payload(with_scale)
    if not check and not target.exists():
        create(target, files)
    raw, checked = read_checked(target, files)
    return dict(notice=core.NOTICE, edition=pages.EDITION, course=course.VERSION,
                studies=sources.modules(with_scale), p07_note=trial_note(checked),
                files=len(checked), html=sum(k.endswith(".html") for k in checked), bytes=len(raw),
                sha256=digest(raw), manifest=digest(checked[SUMS]), verified=True)
