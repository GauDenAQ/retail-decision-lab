from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile

import pytest

from tools import portable_impact as kit


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    dest = tmp_path_factory.mktemp("offline") / "practice.zip"
    result = kit.build(dest)
    assert result["files"] == 56
    assert kit.build(dest, check=True)["sha256"] == sha256(dest.read_bytes()).hexdigest()
    with ZipFile(dest) as archive:
        return {item:archive.read(item) for item in archive.namelist()}


def test_prior_intact(bundle):
    base = kit.prior.payload()
    assert sha256(base[kit.prior.SUMS]).hexdigest() == kit.PREVIOUS
    assert set(bundle) == set(base) | {kit.PAGE}
    assert {k for k in base if base[k] != bundle[k]} == {
        kit.prior.STUDIO, kit.prior.SUMS, "HUONG-DAN.txt"
    }
    assert bundle[kit.prior.SUMS] == kit.prior.manifest(bundle)


@pytest.mark.parametrize("before,after", [
    ("connect-src 'none'", "connect-src 'self'"),
    ("<script>", "<script src='code.js'>"),
    ('href="../index.html"', 'href="https://invalid.example/"'),
    ('id="plot"', 'id="plot" onclick="0"'),
    ("3072000","3072001"),
    ("#102f39", "#102f38"),
    ("Chốt và xem kết quả","Chốt ngay"),
])
def test_edited_html_fails(bundle, before, after):
    original = bundle[kit.PAGE].decode()
    assert before in original
    edited = {**bundle,kit.PAGE:original.replace(before,after).encode()}

    edited[kit.prior.SUMS] = kit.prior.manifest(edited)
    icon = kit.core.ICON + b64encode((kit.core.DOCS / "mark.svg").read_text(encoding="utf8").encode()).decode()
    with pytest.raises(ValueError):
        kit.verify(edited,kit.read(kit.core.DOCS),icon)


@pytest.mark.parametrize("name", list(kit.LOCK))
def test_unexpected_source(tmp_path,name):
    target = tmp_path / "impact"
    shutil.copytree(kit.core.DOCS / "impact",target)
    file = target / name
    file.write_bytes(file.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Different source"):
        kit.read(tmp_path)


def test_node_archive(bundle):
    node = shutil.which("node")
    if not node:
        pytest.skip("Requires Node.js")
    client = Path(__file__).resolve().parents[2]/"quality"/"impact"/"test_client.cjs"
    checked = subprocess.run(
        [node, str(client), "--verified-bundle"], input=bundle[kit.PAGE],
        capture_output=True, timeout=100,
    )
    assert checked.returncode == 0, (checked.stdout + checked.stderr).decode("utf8","replace")[-1700:]
