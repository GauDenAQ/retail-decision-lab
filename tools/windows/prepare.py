"""Assemble an application-local Python layout from the pinned Windows wheels.

The launcher has already verified the official embedded interpreter. This module
runs isolated with the standard library and never installs into user/global Python.
"""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.parse import urlsplit
from uuid import uuid4
from zipfile import ZipFile
import sys
import os
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / ".local" / "win313"
LOCK = ROOT / "tools/windows/runtime.json"
READY = "Retail Decision Lab / embedded CPython 3.13.17 / win_amd64\n"
PTH = "python313.zip\n.\nvendor\n..\\..\n..\\..\\src\n"
TAGS = {"py2.py3-none-any", "py3-none-any", "cp313-cp313-win_amd64", "cp37-abi3-win_amd64"}
DEVICE = re.compile(r"(?i)^(?:con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³])(?: *\.|$)")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def trusted_url(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.netloc == "files.pythonhosted.org"


class WheelRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(trusted_url(newurl), "Unexpected redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urlopen(url, timeout):
    require(trusted_url(url), "Unexpected download origin")
    return build_opener(WheelRedirect()).open(url, timeout=timeout)


def records():
    rows = json.loads(LOCK.read_bytes())
    pins = (ROOT / "requirements.lock").read_text(encoding="utf8").splitlines()
    wanted = {k.lower(): v for k, v in (line.split("==") for line in pins)}
    found = {item["name"].lower(): item["version"] for item in rows}
    require(
        rows and len(rows) == len(found) == len(wanted) == len(pins) and found == wanted,
        "Wheel versions differ from the locked environment",
    )
    for item in rows:
        u = urlsplit(item["url"])
        require(
            trusted_url(item["url"])
            and not u.query
            and not u.fragment
            and u.path.endswith("/" + item["file"])
            and re.fullmatch(r"[a-zA-Z0-9_.-]+\.whl", item["file"])
            and item["file"] in {f"{item['name']}-{item['version']}-{tag}.whl" for tag in TAGS}
            and re.fullmatch("[a-f0-9]{64}", item["sha256"])
            and type(item["size"]) is int
            and 1 <= item["size"] <= 64000000,
            "Invalid wheel reference",
        )
    return rows


def verify(path, item):
    require(
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size == item["size"]
        and hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"],
        "Wrong wheel content: " + item["file"],
    )


def download(item, cache):
    path = cache / item["file"]
    if path.exists() or path.is_symlink():
        try:
            verify(path, item)
        except ValueError:
            # Preserve prior contents and use a new name, even after an interrupted install.
            print("  Preserving mismatched cache entry:", item["file"], flush=True)
            path = cache / (uuid4().hex + "-" + item["file"])
    if not path.exists():
        with urlopen(item["url"], timeout=50) as source:
            require(trusted_url(source.geturl()), "Unexpected redirect")
            content = source.read(item["size"] + 1)
        require(
            len(content) == item["size"] and hashlib.sha256(content).hexdigest() == item["sha256"],
            "Download could not be verified",
        )
        part = cache / (uuid4().hex + ".partial")
        with part.open("xb") as f:
            f.write(content)
        verify(part, item)
        # Windows rename refuses to overwrite a competing download.
        require(not path.exists() and not path.is_symlink(), "Concurrent setup in progress")
        part.rename(path)
    verify(path, item)
    print("  OK", item["file"], flush=True)
    return path


def unpack(z: ZipFile, vendor: Path):
    total = 0
    for entry in z.infolist():
        name = entry.filename
        p = PurePosixPath(name)
        total += entry.file_size
        require(
            name
            and p.parts
            and name.removesuffix("/") == p.as_posix()
            and not p.is_absolute()
            and ".." not in p.parts
            and "\\" not in name
            and ":" not in name
            and not p.parts[0].lower().endswith(".data")
            and not name.lower().endswith(".pth")
            and not any(t.endswith((" ", ".")) or DEVICE.match(t) for t in p.parts)
            and total <= 300 * 1024**2
            and (entry.external_attr >> 16) & 0o170000 != 0o120000,
            "Unexpected wheel layout",
        )
        target = vendor.joinpath(*p.parts)
        require(
            target.resolve().is_relative_to(vendor.resolve()), "Path escaped installation folder"
        )
        if entry.is_dir():
            target.mkdir(exist_ok=True, parents=True)
        else:
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as out:
                out.write(z.read(entry))


def interpreter():
    stage = Path(sys.executable).resolve().parent
    require(
        os.name == "nt"
        and sys.version_info[:3] == (3, 13, 17)
        and sys.flags.isolated
        and sys.maxsize > 2**32
        and stage.parent == DEST.parent
        and Path(sys.executable).name.lower() == "python.exe",
        "Start with Setup_Lab.cmd using a fresh private interpreter",
    )
    return stage


def checks():
    for args in [
        ("lab.py", "doctor"),
        ("studio.py", "list"),
        ("-m", "workbench.publication", "verify"),
    ]:
        subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=ROOT, check=True)


def installed():
    stage = interpreter()
    vendor = stage / "vendor"
    require(
        stage == DEST
        and vendor.is_dir()
        and vendor.resolve() == vendor
        and (stage / "python313._pth").read_text(encoding="ascii") == PTH
        and (stage / "ready.txt").read_text(encoding="ascii") == READY,
        "Incomplete local environment",
    )
    records()
    checks()


def setup():
    stage = interpreter()
    require(re.fullmatch("setup-[a-f0-9]{32}", stage.name), "Expected a fresh staging folder")
    require(not DEST.exists(), "Destination already present")
    pin = records()
    cache = ROOT / ".cache" / "windows-kit"
    require(cache.resolve() == cache, "Unexpected cache location")
    cache.mkdir(exist_ok=True, parents=True)
    vendor = stage / "vendor"
    require(not (stage / "ready.txt").exists(), "Already prepared")
    vendor.mkdir()
    with ThreadPoolExecutor(3) as pool:
        files = list(pool.map(lambda r: download(r, cache), pin))
    for item, f in zip(pin, files, strict=True):
        verify(f, item)
        with ZipFile(f) as z:
            unpack(z, vendor)
    # No site import. Relative paths keep this folder relocatable with the project.
    pth = stage / "python313._pth"
    require(pth.is_file() and pth.resolve() == pth, "Expected the original interpreter path file")
    pth.write_text(PTH, encoding="ascii")
    checks()
    with (stage / "ready.txt").open("x", encoding="ascii") as marker:
        marker.write(READY)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--check-installed"]:
            installed()
        else:
            require(len(sys.argv) == 1, "Unexpected setup argument")
            setup()
    except Exception as exc:
        print(type(exc).__name__, str(exc)[:250], file=sys.stderr)
        raise SystemExit(1)
