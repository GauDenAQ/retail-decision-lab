"""Build or verify the self-contained P13 page inside docs/refill."""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[1] / "docs"
ROOT = DOCS / "refill"
STATIC = ("index.html", "app.css", "model.js", "app.js")
DATA = ("catalog.js",) + tuple(f"p{i:02d}.js" for i in range(1, 33))
# No directory walk or flag-controlled downloads when serving. Importing this module
# never imports the numerical stack or the experiment source.
ASSETS = tuple("refill/" + item for item in STATIC) + tuple("refill/data/" + item for item in DATA)
PUBLIC_PATHS = tuple("/" + name for name in ASSETS)
ROUTES = {"/" + name: name for name in ASSETS}
ROUTES["/refill/"] = "refill/index.html"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def asset(path: str) -> Path | None:
    """Resolve an exact URL from the allowlist. Pass the request path without query."""
    name = ROUTES.get(path)
    if name is None:
        return None
    item = DOCS / name
    if any(part.is_symlink() for part in (ROOT, item.parent, item)) or not item.is_file():
        return None
    if item.resolve().parent not in (ROOT, ROOT / "data"):
        return None
    return item


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        require(len(fields) == len(attrs), "Duplicate HTML attribute")
        require(not any(k.startswith("on") or k in ("style", "srcset") for k in fields),
                "Unexpected inline code or media")
        if "id" in fields:
            key = fields["id"]
            require(key and key not in self.ids, f"Duplicate or missing ID {key}")
            self.ids.add(key)
        if tag == "script":
            require("defer" in fields, "Missing defer")
            self.scripts.append(fields.get("src"))
        elif tag == "link":
            require(fields.get("rel") == "stylesheet", "Unrecognized resource")
            self.styles.append(fields.get("href"))
        elif tag == "a":
            self.links.append(fields["href"])
        else:
            require("href" not in fields and "src" not in fields, "Unrecognized resource")


def layout(folder: Path):
    require(folder.is_dir() and not folder.is_symlink(), "Missing application")
    require(set(f.name for f in folder.iterdir()) - {"data"} == set(STATIC),
            "Missing or unexpected files in page")
    for name in STATIC:
        p = folder / name
        require(p.is_file() and not p.is_symlink(), f"Invalid {name}")
    markup = (folder / "index.html").read_text(encoding="utf-8")
    page = Page()
    page.feed(markup)
    page.close()
    require(page.styles == ["./app.css"] and
            page.scripts == ["./data/catalog.js", "./model.js", "./app.js"], "Wrong asset order")
    require(all(h == "../index.html" or (h.startswith("#") and h[1:] in page.ids)
                for h in page.links), "Unresolved page anchor")
    require("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận" in markup,
            "Missing simulation notice")
    app = (folder / "app.js").read_text(encoding="utf-8")
    for target in re.findall(r'\$\("([\w-]+)"\)|put\("([\w-]+)"|fill\("([\w-]+)"', app):
        require("".join(target) in page.ids, f"Missing DOM target {''.join(target)}")
    require('script.src="./data/"+C.files[state.position-1]' in app, "Unexpected period loader")
    for name in ("model.js", "app.js", "app.css"):
        source = (folder / name).read_text(encoding="utf-8")
        require(not re.search(r"fetch\s*\(|XMLHttpRequest|@import|\burl\s*\(|\bhttps://",
                              source, re.I), f"Unexpected network dependency in {name}")


def build(*, write=False, folder=ROOT):
    from . import data

    layout(folder)
    target = folder / "data"
    require(not target.is_symlink(), "Invalid data folder")
    require(DATA == ("catalog.js", *data.FILES), "Wrong period sequence")
    fresh = write and (not target.exists() or target.is_dir() and not any(target.iterdir()))
    receipt = data.build(target, check=not fresh)
    require(all((folder.parent / name).is_file() for name in ASSETS), "Broken allowlist")
    require(receipt["hash"] in (folder / "model.js").read_text(encoding="utf-8"),
            "Browser expects a different release")
    return {**receipt, "static_assets": len(ASSETS), "generated": fresh}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--write", action="store_true", help="Write to empty data/ or verify in place")
    command.add_argument("--check", action="store_true", help="Recompute and compare without writing")
    command.add_argument("--paths", action="store_true", help="Emit the exact URL to asset mapping")
    args = parser.parse_args()
    print(json.dumps(ROUTES if args.paths else build(write=args.write), ensure_ascii=False))


if __name__ == "__main__":
    main()
