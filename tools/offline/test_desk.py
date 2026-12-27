"""Offline desk. Tests read only synthetic scenarios; no server, browser or installation."""

from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZipFile

import pytest

from tools import portable_desk as desk


@pytest.fixture(scope="module")
def bundle():
    return desk.payload()


@pytest.fixture(scope="module")
def sources():
    return desk.read()


@pytest.fixture(scope="module")
def icon():
    svg = (desk.core.DOCS / "mark.svg").read_text(encoding="utf8")
    return desk.core.ICON + b64encode(svg.encode()).decode()


def test_inherits_v21_without_changing_original(bundle):
    old = desk.prior.payload()
    assert len(old) == 54 and len(bundle) == 55
    assert set(bundle) - set(old) == {desk.DESK}
    assert {n for n in old if old[n] != bundle[n]} == {desk.SUMS, desk.STUDIO, "HUONG-DAN.txt"}
    anchor = '<a href="../desk/index.html">Điều phối</a>'.encode()
    assert bundle[desk.STUDIO].replace(anchor,b"") == old[desk.STUDIO]
    assert sha256(old[desk.SUMS]).hexdigest() == desk.PREVIOUS
    guide = bundle["HUONG-DAN.txt"].decode()
    assert "v2.2" in guide and "desk/index.html" in guide and "Tạm dừng" in guide
    assert desk.core.NOTICE in guide
    assert desk.manifest(bundle) == bundle[desk.SUMS]
    assert not any("examples/" in k or k.endswith((".py",".js",".exe",".bat",".cmd")) for k in bundle)


def test_verification_and_metadata(bundle,tmp_path):
    target = tmp_path / "Bàn [điều phối] !.zip"
    meta = desk.build(target)
    assert meta == desk.build(target, check=True)
    assert meta["verified"] and meta["source"] == desk.VERSION and meta["exercises"] == 12
    assert meta["sha256"] == sha256(target.read_bytes()).hexdigest()
    assert target.read_bytes() == desk.core.archive(bundle)
    with ZipFile(target) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == 55
        assert z.namelist() == sorted(bundle)
        for line in z.read(desk.SUMS).decode().splitlines():
            hash_, name = line.split("  ")
            assert sha256(z.read(name)).hexdigest() == hash_
    target.write_bytes(target.read_bytes() + b"tamper")
    with pytest.raises(ValueError):
        desk.build(target,check=True)
    assert target.read_bytes().endswith(b"tamper")


@pytest.mark.parametrize("name", ["Lab-offline-v2.1.zip", "lab-OFFLINE-v2.0.ZIP"])
def test_previous_archive_preserved(tmp_path, name):
    target = tmp_path / name
    target.write_bytes(b"unchanged")
    with pytest.raises(ValueError, match="earlier"):
        desk.build(target)
    assert target.read_bytes() == b"unchanged"


def test_explicit_routes_and_order(bundle, sources, icon):
    text = bundle[desk.DESK].decode()
    desk.verify(bundle,sources,icon)
    assert text.count("<script>") == 2
    assert text.count('case "3701-combined": return JSON.parse(') == 2
    assert text.count("settleFor(") == 2
    assert 'href="../index.html"' in text
    assert 'href="../studio/index.html"' in text and 'href="../adaptive/index.html"' in text
    assert "Tạm dừng" in text and 'id="history"' not in text and 'id="custom"' not in text
    assert "fetch(" not in text and "connect-src 'none'" in text and "https://" not in text
    assert "id=\"decisionError\"" in text
    for script in re.findall(r"<script>(.*?)</script>", text, re.DOTALL):
        key = b64encode(sha256(script.encode()).digest()).decode()
        assert "'sha256-"+key+"'" in text
    for name in desk.SAMPLES:
        assert desk.prior.literal(sources[name]) in text


def test_crlf_and_unlisted_files(tmp_path,sources):
    for k,v in sources.items():
        target = tmp_path / "desk" / k
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(v.replace("\n","\r\n").encode())
    assert desk.read(tmp_path) == sources
    (tmp_path/"desk/examples/extra.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="inventory"):
        desk.read(tmp_path)


@pytest.mark.parametrize("name", sorted(set(desk.LOCK) | desk.SAMPLES))
def test_all_inputs_are_bound_to_source(name,sources):
    tampered = dict(sources)
    tampered[name] += "\n"
    with pytest.raises(ValueError, match="changed"):
        desk.validate(tampered)


def test_mixed_outcomes_rejected(sources):
    tampered = dict(sources)
    a,b = "examples/3701-combined-outcomes.json","examples/3702-contraction-outcomes.json"
    tampered[a],tampered[b] = tampered[b],tampered[a]
    with pytest.raises(ValueError, match="examples changed"):
        desk.validate(tampered)



@pytest.mark.parametrize("before,after",[
    ("<script>", "<script> "),
    ("<style>", "<style>@import 'remote';"),
    ("<body>", '<body><iframe src="other.html"></iframe>'),
    ("<body>", '<body onload="run()">'),
    ("<body>", '<body><a href="https://invalid.example/">test</a>'),
    ("<body>", '<body><a href="../outside.txt">test</a>'),
    ("<body>", '<body><p>fetch</p>'),
    ("<body>", '<body><p>C:/Users/someone/</p>'),
    ("connect-src 'none'", "connect-src 'self'"),
    ("#changes", "#missing"),
])
def test_unsafe_or_missing_resource(bundle,sources,icon,before,after):
    broken = dict(bundle)
    assert before.encode() in broken[desk.DESK]
    broken[desk.DESK] = broken[desk.DESK].replace(before.encode(),after.encode(),1)
    with pytest.raises(ValueError):
        desk.verify(broken,sources,icon)


def test_adjusting_csp_does_not_hide_edited_data(bundle,sources,icon):
    text = bundle[desk.DESK].decode()
    scripts = re.findall(r"<script>(.*?)</script>",text,re.S)
    x = "examples/3701-combined-outcomes.json"
    y = "examples/3702-combined-outcomes.json"
    swapped = scripts[1].replace(desk.prior.literal(sources[x]),desk.prior.literal(sources[y]))
    text = text.replace(scripts[1],swapped).replace(
        desk.core.policy(scripts),desk.core.policy([scripts[0],swapped]))
    with pytest.raises(ValueError, match="Embedded"):
        desk.verify({**bundle,desk.DESK:text.encode()},sources,icon)


def test_node_decisions(bundle):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js 18+ required for behavior checks")
    with ZipFile(BytesIO(desk.core.archive(bundle))) as z:
        html = z.read(desk.DESK)
    run = subprocess.run(
        [node,str(Path(__file__).with_name("desk_behavior.cjs"))],input=html,capture_output=True,
        timeout=60,check=False)
    assert run.returncode == 0,run.stderr.decode("utf8","replace")[:800]
    assert json.loads(run.stdout) == {
        "notice":desk.core.NOTICE,"choices":72,"pauses":48,"traffic":0}
