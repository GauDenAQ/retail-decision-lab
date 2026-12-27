"""Exercise the artifact, including the disconnected route and allowed local links."""

from hashlib import sha256
from pathlib import Path
import re

import pytest

from tools import portable_adaptive as p


@pytest.fixture(scope="module")
def files():
    return p.payload()


def test_assets(files):
    assert len(files) == 54
    assert b'href="../adaptive/index.html"' in files["studio/index.html"]
    assert files["adaptive/observations.csv"].count(b"\n") == 8701
    for k, data in files.items():
        if k != "SHA256SUMS.txt":
            assert f"{sha256(data).hexdigest()}  {k}\n".encode() in files["SHA256SUMS.txt"]
    html = files["adaptive/index.html"].decode()
    assert html.count("<script>") == 2
    assert not re.search(r'<script\s+src|fetch\(|location.href|<link rel="stylesheet"', html)
    assert "connect-src 'none'" in html and p.core.NOTICE in html
    for url in re.findall(r'(?:src|href)="([^"]+)"', html.split("<script>")[0]):
        if url.startswith("#"):
            assert f'id="{url[1:]}"' in html
        elif not url.startswith(("https://github.com/GauDenAQ/retail-decision-lab/", p.core.ICON)):
            path = Path("adaptive", url.split("#")[0]).resolve().relative_to(Path.cwd().resolve())
            assert path.as_posix() in files


@pytest.mark.parametrize("name", p.LOCK)
def test_stale_input(name):
    src = {k: (p.core.DOCS / "adaptive" / k).read_text(encoding="utf8") for k in p.LOCK}
    src[name] += " "
    with pytest.raises(ValueError, match="inputs changed"):
        p.page(src, "test")


def test_zip(files, tmp_path):
    target = tmp_path / "Mở [RDL] !.zip"
    meta = p.core.write_archive(target, files)
    assert p.core.write_archive(target, files, check=True) == meta
    target.write_bytes(target.read_bytes() + b"!")
    with pytest.raises(ValueError):
        p.core.write_archive(target, files, check=True)


def test_escape():
    assert "<" not in p.literal("</script>")
