"""Deterministic course archive. No solver, browser, network or global installation."""
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from tools.offline import build as core
from tools.offline.build import need, once
from tools.offline.lab_variants import transform
from tools.portable_catalog import build as catalog
from tools.portable_catalog.chapters import scripts
from tools.portable_desk import SUMS, manifest
from . import pages, source

VERSION = "v2.7.0"
INVENTORY = "13b9f321bce52481a8e1a1f3dfdae091d6c5fca69dfa273825ac36e394e20915"
PAGES = {"index.html": 0, "scheduling/index.html": 3, "stress/index.html": 2, "practice/index.html": 3}
PREFIX = "catalog/"
CATALOG = PREFIX + "index.html"
MEMBERS = 83
OLD_SCRIPT = "0c2c09812de2f66317325c133cb4360f07c901687ca30096514e99bf6e8d4f4f"
NEW_SCRIPT = "5aa036a5269b4ca6f58882db798362e6393d385285c36ee26138aef55358c4bf"


def digest(data):
    return sha256(data).hexdigest()


def catalog_page(raw, *, modern):
    """Change only the executable block and its exact CSP, title and home link."""
    text = raw.decode("utf8")
    blocks = scripts(text)
    need(len(blocks) == 1, "Catalog script count")
    parsed = core.Links()
    parsed.feed(text)
    parsed.close()
    need(parsed.csp == [core.policy(blocks)], "Catalog CSP mismatch")
    before = blocks[0]
    need(digest(before.encode()) == (OLD_SCRIPT if modern else NEW_SCRIPT), "Catalog script mismatch")
    after = transform(before, modern=modern)
    need(digest(after.encode()) == (NEW_SCRIPT if modern else OLD_SCRIPT), "Unexpected transformed script")
    need(transform(after, modern=not modern) == before, "Irreversible catalog script")
    text = once(text, "<script>"+before+"</script>", "<script>"+after+"</script>")
    text = once(text, core.policy(blocks), core.policy([after]))
    for old, new in [(pages.ORIGINAL,pages.BACK),
                     ("Ngoại tuyến · v2.4.1</title>",f"Ngoại tuyến · {VERSION}</title>")]:
        text = once(text,old,new) if modern else once(text,new,old)
    return text.encode()


def check_catalog(files):
    """Require exact reversal to the approved, independently checked 2.4.1 catalog."""
    nested = {k[len(PREFIX):]:v for k,v in files.items() if k.startswith(PREFIX)}
    need(len(nested) == 76 and nested.get(SUMS) == manifest(nested), "Catalog manifest")
    need("index.html" in nested, "Missing catalog page")
    nested["index.html"] = catalog_page(nested["index.html"], modern=False)
    nested[SUMS] = manifest(nested)
    need(digest(nested[SUMS]) == source.PREVIOUS, "Changed catalog v2.4.1")
    catalog.verify(nested)


def verify(files):
    need(len(files) == MEMBERS and files.get(SUMS) == manifest(files), "Course manifest or size")
    check_catalog(files)
    need({k for k in files if not k.startswith(PREFIX)} ==
         {*PAGES,"stress/summary.json","HUONG-DAN.txt",SUMS}, "Course members")
    ids, routes = {}, {}
    mark = None
    for name, raw in files.items():
        text = raw.decode("utf8")
        need(not catalog.FORBIDDEN.search(text), "Unexpected external action: "+name)
        if not name.endswith(".html"):
            continue
        parser = core.Links()
        parser.feed(text)
        parser.close()
        ids[name],routes[name] = parser.ids,parser.links
        if name.startswith(PREFIX):
            continue
        js = scripts(text)
        need(len(js) == PAGES[name] and parser.csp == [core.policy(js) if js else pages.STATIC],
             "Unexpected code or CSP: "+name)
        need(core.NOTICE in text and text.count("<script") == len(js)
             and 'rel="stylesheet"' not in text, "Missing notice or non-inline source")
        if name == "index.html":
            mark = next((s for s in parser.links if s.startswith(core.ICON)),None)
            need(mark and digest(b64decode(mark[len(core.ICON):], validate=True)) == core.LOCK["mark.svg"],
                 "Incorrect logo")
            need({CATALOG,CATALOG+"#lab",CATALOG+"#P04",*[k for k in PAGES if k!="index.html"]} <= set(parser.links),
                 "Missing course entry point")
        else:
            need(pages.ROOT in parser.links, "Missing link home")
    need(len(routes) == 12 and pages.ROOT in routes[CATALOG], "Missing catalog link")
    # These are logical hash routes, built by the applications rather than static elements.
    ids[CATALOG].add("lab")
    for name in (CATALOG,PREFIX+"classic.html"):
        ids[name].update({"home","projects","practice","flow","results",*[f"P{i:02d}" for i in range(1,13)]})
    ids["stress/index.html"].update(("P02","P03","P13"))
    ids["practice/index.html"].update(f"P{i:02d}" for i in range(5,17))
    for name,links in routes.items():
        for link in links:
            # The old router reserves root fragments for the original catalog.
            if name == "index.html" and link.startswith("#"):
                need(link[1:] in ids[name], "Unknown local target")
            else:
                core.route(name, link, files, ids, mark)
    need(digest(files[SUMS]) == INVENTORY, "Unapproved edition manifest")


def compose(docs=core.DOCS):
    src = source.read(docs)
    old = catalog.payload(docs)
    need(len(old) == 76 and old[SUMS] == manifest(old) and digest(old[SUMS]) == source.PREVIOUS,
         "Expected approved catalog v2.4.1")
    # Never change the inherited mapping or any old ZIP on disk.
    old = dict(old)
    old["index.html"] = catalog_page(old["index.html"], modern=True)
    old[SUMS] = manifest(old)
    files = {PREFIX+k:v for k,v in old.items()}
    files.update(pages.course(src))
    files[SUMS] = manifest(files)
    return files


def payload(docs=core.DOCS):
    result = compose(docs)
    verify(result)
    return result


def checked_bytes(raw, files):
    """Reject noncanonical input before opening any attacker-supplied member."""
    need(raw == core.archive(files), "ZIP contents, order, metadata or compressed bytes differ")
    with ZipFile(BytesIO(raw)) as z:
        need(z.namelist() == sorted(files), "Unexpected members")
        checked = {}
        for entry in z.infolist():
            name = entry.filename
            need(entry.file_size == len(files[name]), "Incorrect member size")
            checked[name] = z.read(entry)
            need(checked[name] == files[name], "Contents differ: "+name)
    return checked


def destination(path, docs):
    out = Path(path).absolute()
    need(out.suffix.lower() == ".zip" and out.resolve() == out and not out.is_symlink()
         and not out.resolve().is_relative_to(Path(docs).resolve())
         and (not out.exists() or out.is_file()), "Use a direct ZIP path outside docs")
    labels = re.findall(r"(?i)(?<![a-z0-9])v?\d+\.\d+(?:\.\d+)*",out.stem)
    need(all(x.lower().lstrip("v") == VERSION[1:] for x in labels), "Filename has a different version")
    return out


def read_checked(out, files):
    need(not out.is_symlink() and out.is_file() and out.stat().st_size < 8*2**20,
         "Missing or oversized course ZIP")
    raw = out.read_bytes()
    return raw,checked_bytes(raw,files)


def files_for_test(argument=""):
    """For Node, only expose verified archive members, never arbitrary host paths."""
    files = payload()
    if argument:
        return read_checked(destination(argument,core.DOCS),files)[1]
    return checked_bytes(core.archive(files),files)


def build(out, *, check=False, docs=core.DOCS):
    target = destination(out,docs)
    files = payload(docs)
    if not check and not target.exists():
        raw = core.archive(files)
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent,suffix=".partial",delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            read_checked(temporary,files)
            # Atomic create-if-absent, including the race after the existence check.
            os.link(temporary,target)
        finally:
            temporary.unlink(missing_ok=True)
    raw, contents = read_checked(target,files)
    return dict(notice=core.NOTICE, source=VERSION, files=len(contents), bytes=len(raw),
                sha256=digest(raw), manifest=digest(contents[SUMS]), verified=True)
