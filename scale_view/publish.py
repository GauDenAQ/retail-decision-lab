"""Prepare or check the five offline P01 files under docs/scale/. No network or solver."""
import argparse
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

from . import build as b


DEST = b.HERE.parent / "docs/scale"
FILES = ("index.html", "app.css", "app.js", "model.js", "cases.js")
HOME = '<a class="home" href="../">← Trang chính</a>'


def lf(path):
    b.check(path.is_file() and not path.is_symlink() and path.resolve() == path,
            "file missing or linked: " + path.name)
    raw = path.read_bytes().decode("utf8").replace("\r\n", "\n")
    b.check("\r" not in raw and not raw.startswith("\ufeff"), "use UTF-8 without BOM and LF")
    return raw.encode("utf8")


class Assets(HTMLParser):
    """Check this page's small static resource list, CSP and in-page references."""
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.urls, self.csp = set(), set(), [], []

    def handle_starttag(self, tag, attrs):
        pairs = dict(attrs)
        b.check(len(pairs) == len(attrs) and tag not in ("iframe", "base", "object", "embed", "form"),
                "unexpected markup")
        for key, value in attrs:
            b.check(not key.startswith("on") and key not in ("style", "srcdoc", "srcset"),
                    "inline control or resource")
            if key == "id":
                b.check(value and value not in self.ids, "duplicate ID")
                self.ids.add(value)
            if key in ("aria-describedby", "aria-labelledby", "for"):
                self.refs.update(value.split())
            if key in ("src", "href"):
                if value.startswith("#"):
                    self.refs.add(value[1:])
                else:
                    self.urls.append((tag, key, value))
        if tag == "script":
            b.check("src" in pairs and "defer" in pairs, "external deferred file required")
        if tag == "meta" and "http-equiv" in pairs:
            self.csp.append((pairs["http-equiv"].lower(), pairs.get("content")))

    def validate(self, html):
        self.feed(html)
        self.close()
        b.check(self.refs <= self.ids and b.NOTICE in html, "reference or notice")
        b.same(self.csp, [("content-security-policy",
                          "default-src 'none'; script-src 'self'; style-src 'self'; "
                          "base-uri 'none'; form-action 'none'")], "CSP changed")
        b.same(self.urls, [("link", "href", "./app.css"), ("script", "src", "./cases.js"),
                           ("script", "src", "./model.js"), ("script", "src", "./app.js"),
                           ("a", "href", "../"), ("a", "href", "./cases.js")], "asset paths changed")


def package():
    # Build in memory even in --check mode. A stale projection must not ship.
    files = {name: lf(b.HERE / name) for name in FILES}
    b.check(files["cases.js"] == b.render(b.REPORT, b.REPORT_SHA),
            "cases.js differs from approved campaign; run python -B -m scale_view.build")
    html = files["index.html"].decode("utf8")
    b.check(html.count("<!-- home -->") == 1, "home link slot")
    html = html.replace("<!-- home -->", HOME)
    Assets().validate(html)
    files["index.html"] = html.encode("utf8")
    b.check(not re.search(rb"@import\b|url\s*\(", files["app.css"], re.I), "external CSS reference")
    return files


def sync(folder, files, readonly):
    folder = Path(folder).absolute()
    b.check(not folder.is_symlink() and folder.resolve() == folder, "linked destination")
    b.check(set(files) == set(FILES), "incomplete package")
    b.check((folder.parent/"index.html").is_file(), "missing parent index")
    if not readonly:
        folder.mkdir(exist_ok=True)
    b.check(folder.is_dir(), "missing page folder")
    present = {child.name for child in folder.iterdir()}
    b.check(present <= set(FILES), "unexpected file in docs/scale")
    if readonly:
        b.check(present == set(FILES), "missing file in docs/scale")
    original = {name: lf(folder/name) for name in present}
    for name, raw in files.items():
        if original.get(name) == raw:
            continue
        b.check(not readonly, "Pages copy out of date: " + name)
        # An interrupted replacement leaves the prior file intact.
        with NamedTemporaryFile(dir=folder, prefix="."+name+".", delete=False) as tmp:
            path = Path(tmp.name)
        try:
            path.write_bytes(raw)
            os.replace(path, folder/name)
        finally:
            path.unlink(missing_ok=True)
    for name, raw in files.items():
        b.check(lf(folder/name) == raw, "post-write mismatch: " + name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only, without writing files")
    args = parser.parse_args(argv)
    try:
        files = package()
        sync(DEST, files, args.check)
        print(b.NOTICE)
        print(("Checked" if args.check else "Synced"), "docs/scale · 5 files · 34 reviewed · 9 rehearsal")
        print("cases.js SHA-256 (LF)", b.digest(files["cases.js"]))
        return 0
    except (ValueError, OSError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        print("Cannot prepare P01:", str(exc) if type(exc) is ValueError else type(exc).__name__,
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
