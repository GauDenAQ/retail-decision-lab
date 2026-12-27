"""Allowlist and generated file checks on the real P13 application."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import pytest

from . import build, data

HERE = Path(__file__).resolve().parent


def test_page_and_all_served_files():
    build.layout(build.ROOT)
    assert len(build.ASSETS) == len(set(build.PUBLIC_PATHS)) == 37
    assert set(build.ROUTES) == set(build.PUBLIC_PATHS) | {"/refill/"}
    assert build.asset("/refill/") == build.asset("/refill/index.html")
    for url, name in build.ROUTES.items():
        assert build.asset(url) == build.DOCS / name
    assert (build.DOCS / "index.html").is_file()
    for url in ("/", "/refill", "/refill/data", "/refill/data/p00.js", "/refill/data/p33.js",
                "/refill/../index.html", "/refill/app.js?extra=1", "/refill/data//p01.js",
                "/refill/data/p1.js", "/refill/unknown.js", "/refill/ledger.json"):
        assert build.asset(url) is None


def test_checked_in_documents_and_fresh_build(monkeypatch):
    # Build once. Compare the checked-in copy and the in-memory export against it.
    docs = data.documents()
    monkeypatch.setattr(data, "documents", lambda: docs)
    checked = build.build()
    assert not checked["generated"]
    assert checked["files"] == 33 and checked["static_assets"] == 37
    assert checked["max_period_bytes"] < 1_000_000
    with TemporaryDirectory(dir=HERE) as work:
        folder = Path(work) / "refill"
        folder.mkdir()
        for item in build.STATIC:
            copyfile(build.ROOT / item, folder / item)
        assert build.build(write=True, folder=folder) == dict(checked, generated=True)
        assert build.build(write=True, folder=folder) == checked
        first = folder / "data" / "p01.js"
        wrong = (folder / "data" / "p02.js").read_bytes()
        first.write_bytes(wrong)
        with pytest.raises(ValueError, match="p01.js"):
            build.build(write=True, folder=folder)
        assert first.read_bytes() == wrong


@pytest.mark.parametrize("file,old,new", [
    ("index.html", 'href="#network"', 'href="#absent"'),
    ("index.html", 'src="./model.js"', 'src="./missing.js"'),
    ("index.html", 'id="csvMap"', 'id="csvDay"'),
    ("index.html", 'id="netRate"', 'id="netMissing"'),
    ("app.css", ":root {", "@import 'broken.css'; :root {"),
    ("app.js", 'script.src="./data/"', 'script.src="./invalid/"'),
])
def test_layout_refuses_ambiguities(file, old, new):
    with TemporaryDirectory(dir=HERE) as work:
        folder = Path(work) / "refill"
        folder.mkdir()
        for item in build.STATIC:
            copyfile(build.ROOT / item, folder / item)
        target = folder / file
        source = target.read_text(encoding="utf-8")
        assert old in source
        target.write_text(source.replace(old, new), encoding="utf-8")
        with pytest.raises(ValueError):
            build.layout(folder)
