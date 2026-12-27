"""Offline Windows installer checks using generated ZIPs, no real Python downloads or installs."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock
from zipfile import ZipFile

import pytest

from tools.windows import prepare as setup

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://files.pythonhosted.org/packages/test/"
FILENAME = "example-1.0-py3-none-any.whl"


def tiny(name="example/info.txt", value=b"sample"):
    data = BytesIO()
    with ZipFile(data, "w") as z:
        z.writestr(name, value)
    return data.getvalue()


def row(contents, file=FILENAME):
    return dict(
        name="example",
        version="1.0",
        file=file,
        url=HOST + file,
        sha256=sha256(contents).hexdigest(),
        size=len(contents),
    )


@pytest.fixture
def offline(monkeypatch):
    mock = MagicMock(side_effect=AssertionError("Unexpected network request"))
    monkeypatch.setattr(setup, "urlopen", mock)
    return mock


@pytest.fixture
def project(tmp_path, monkeypatch, offline):
    root = (tmp_path / "Thử [nội bộ] !").resolve()
    root.mkdir()
    dest = root / ".local" / "win313"
    lock = root / "mock-runtime.json"
    lock.write_text(json.dumps([row(tiny())]), encoding="utf8")
    (root / "requirements.lock").write_text("Example==1.0\n", encoding="utf8")
    monkeypatch.setattr(setup, "ROOT", root)
    monkeypatch.setattr(setup, "DEST", dest)
    monkeypatch.setattr(setup, "LOCK", lock)
    return root


def test_real_pin_consistency():
    rows = setup.records()
    versions = {
        line.split("==")[0].lower(): line.split("==")[1]
        for line in (ROOT / "requirements.lock").read_text().splitlines()
    }
    assert len(rows) == len(versions) == 14
    assert {r["name"].lower(): r["version"] for r in rows} == versions
    assert len({r["file"] for r in rows}) == len({r["sha256"] for r in rows}) == 14
    for item in rows:
        assert item["url"].startswith("https://files.pythonhosted.org/packages/")
        assert item["url"].endswith("/" + item["file"])
        assert re.fullmatch("[0-9a-f]{64}", item["sha256"])
        assert item["file"].endswith(
            ("py3-none-any.whl", "cp313-cp313-win_amd64.whl", "cp37-abi3-win_amd64.whl")
        )


@pytest.mark.parametrize(
    "edit",
    [
        {"version": "1.1"},
        {"sha256": "1" * 63},
        {"size": 0},
        {"size": 64000001},
        {"size": True},
        {"size": 200.0},
        {"url": "http://files.pythonhosted.org/packages/test/" + FILENAME},
        {"url": "https://example.invalid/" + FILENAME},
        {"url": HOST + FILENAME + "?bad"},
        {"url": HOST + "another.whl"},
        {"file": "example-1.0-cp312-cp312-win32.whl"},
        {"file": "example-1.0-cp313-cp313-manylinux.whl"},
        {"file": "other-1.0-py3-none-any.whl"},
        {"file": "../example-1.0-py3-none-any.whl"},
    ],
)
def test_manifest_validation(project, edit):
    item = setup.records()[0]
    item.update(edit)
    if "file" in edit:
        item["url"] = HOST + item["file"]
    setup.LOCK.write_text(json.dumps([item]))
    with pytest.raises(ValueError):
        setup.records()


@pytest.mark.parametrize("duplicate", ["requirements", "manifest", "empty"])
def test_duplicates(project, duplicate):
    if duplicate == "requirements":
        (project / "requirements.lock").write_text("example==0.9\nExample==1.0\n")
    elif duplicate == "manifest":
        setup.LOCK.write_text(json.dumps(setup.records() * 2))
    else:
        (project / "requirements.lock").write_text("")
        setup.LOCK.write_text("[]")
    with pytest.raises(ValueError):
        setup.records()


def response(offline, body, url=HOST + FILENAME):
    offline.side_effect = None
    reader = offline.return_value.__enter__.return_value
    reader.geturl.return_value = url
    reader.read.return_value = body
    return reader


def test_verified_cache_read_without_network(project, offline):
    data = tiny()
    file = project / FILENAME
    file.write_bytes(data)
    assert setup.download(row(data), project) == file
    offline.assert_not_called()


@pytest.mark.parametrize("change", ["size", "hash", "short"])
def test_bad_response_never_published(project, offline, change):
    data = tiny()
    content = {"size": data + b"0", "short": data[:-1], "hash": b"0" + data[1:]}[change]
    reader = response(offline, content)
    with pytest.raises(ValueError):
        setup.download(row(data), project)
    reader.read.assert_called_once_with(len(data) + 1)
    assert not (project / FILENAME).exists()


@pytest.mark.parametrize(
    "url", ["http://files.pythonhosted.org/" + FILENAME, "https://example.invalid/" + FILENAME]
)
def test_redirect_guard(project, offline, url):
    with pytest.raises(ValueError, match="redirect"):
        setup.WheelRedirect().redirect_request(None, None, 302, "", {}, url)
    data = tiny()
    reader = response(offline, data, url)
    with pytest.raises(ValueError, match="redirect"):
        setup.download(row(data), project)
    reader.read.assert_not_called()
    assert not (project / FILENAME).exists()


def test_retry_does_not_replace_corrupt_cache(project, offline):
    old = project / FILENAME
    old.write_bytes(b"interrupted")
    data = tiny()
    reader = response(offline, data)
    reader.read.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        setup.download(row(data), project)
    reader.read.side_effect = None
    path = setup.download(row(data), project)
    assert path.parent == project and path != old and path.read_bytes() == data
    assert old.read_bytes() == b"interrupted"
    assert not list(project.glob("*.partial"))


def test_concurrent_arrival_is_preserved(project, offline):
    data = tiny()
    path = project / FILENAME
    reader = response(offline, data)

    def other_writer(n):
        path.write_bytes(b"competing write")
        return data

    reader.read.side_effect = other_writer
    with pytest.raises(ValueError, match="Concurrent"):
        setup.download(row(data), project)
    assert path.read_bytes() == b"competing write"


def test_unpack_nested_and_refuse_collision(project):
    vendor = project / "vendor"
    with ZipFile(BytesIO(tiny())) as z:
        setup.unpack(z, vendor)
    with ZipFile(BytesIO(tiny(value=b"replacement"))) as z:
        with pytest.raises(FileExistsError):
            setup.unpack(z, vendor)
    assert (vendor / "example/info.txt").read_bytes() == b"sample"


@pytest.mark.parametrize(
    "bad",
    [
        "../wrong",
        "/outside",
        "C:/bad",
        "x/a:b",
        r"x\y",
        "abc.data/thing",
        "Abc.DATA/a",
        "add.pth",
        "nested/abc.PTH",
        "nested  /z",
        "nested./z",
        "a//b",
        "a/./b",
        "./x",
        ".",
        "NUL.txt",
        "aux",
        "com1.info",
        "nested/LPT5",
        "CONOUT$.txt",
        "sym",
        "large",
    ],
)
def test_reject_nonportable_zip_layout(project, bad):
    vendor = project / "vendor"
    # Mutate metadata only. Block before creating any nonportable Windows path.
    with ZipFile(BytesIO(tiny())) as z:
        info = z.infolist()[0]
        if bad == "sym":
            info.external_attr = 0o120777 << 16
        elif bad == "large":
            info.file_size = 300 * 1024**2 + 1
        else:
            info.filename = bad
        with pytest.raises(ValueError, match="wheel layout"):
            setup.unpack(z, vendor)
    assert not vendor.exists()


@pytest.fixture
def fake_runtime(project, monkeypatch):
    stage = setup.DEST.with_name("setup-" + "b" * 32)
    stage.mkdir(parents=True)
    (stage / "python313._pth").write_text("python313.zip\n.\n")
    executable = stage / "python.exe"
    executable.write_bytes(b"not run")
    flags = SimpleNamespace(isolated=1)
    runtime = SimpleNamespace(
        executable=str(executable), flags=flags, maxsize=2**63 - 1, version_info=(3, 13, 17)
    )
    monkeypatch.setattr(setup, "sys", runtime)
    monkeypatch.setattr(setup, "os", SimpleNamespace(name="nt"))
    runner = Mock()
    monkeypatch.setattr(setup, "subprocess", SimpleNamespace(run=runner))
    cache = project / ".cache" / "windows-kit"
    cache.mkdir(parents=True)
    data = tiny()
    (cache / FILENAME).write_bytes(data)
    setup.LOCK.write_text(json.dumps([row(data)]))
    return stage, runner


@pytest.mark.parametrize(
    "fault", ["version", "isolation", "bitness", "executable", "location", "existing", "ready"]
)
def test_private_interpreter_guards(fake_runtime, fault):
    stage, runner = fake_runtime
    if fault == "version":
        setup.sys.version_info = (3, 13, 16)
    elif fault == "isolation":
        setup.sys.flags.isolated = 0
    elif fault == "bitness":
        setup.sys.maxsize = 2**31 - 1
    elif fault == "executable":
        setup.sys.executable = str(stage / "other.exe")
    elif fault == "location":
        setup.sys.executable = str(stage.parent / "other" / "python.exe")
    elif fault == "existing":
        setup.DEST.mkdir()
        (setup.DEST / "prior").write_bytes(b"keep")
    else:
        (stage / "ready.txt").write_text("incomplete")
    with pytest.raises(ValueError):
        setup.setup()
    runner.assert_not_called()
    assert not (stage / "vendor").exists()
    if fault == "existing":
        assert (setup.DEST / "prior").read_bytes() == b"keep"


@pytest.mark.parametrize("failure", [1, 2, 3])
def test_no_ready_on_failed_subprocess(fake_runtime, failure):
    stage, runner = fake_runtime
    runner.side_effect = [None] * (failure - 1) + [subprocess.CalledProcessError(1, "fake")]
    with pytest.raises(subprocess.CalledProcessError):
        setup.setup()
    assert runner.call_count == failure
    assert not (stage / "ready.txt").exists() and not setup.DEST.exists()


def test_changed_bytes_after_download(fake_runtime, monkeypatch):
    stage, runner = fake_runtime
    bad = stage / "bad.tmp"
    bad.write_bytes(tiny(value=b"broken"))
    monkeypatch.setattr(setup, "download", lambda item, cache: bad)
    with pytest.raises(ValueError, match="Wrong wheel"):
        setup.setup()
    runner.assert_not_called()
    assert not (stage / "ready.txt").exists()


def test_stage_ready_and_repeat_check(fake_runtime):
    stage, runner = fake_runtime
    setup.setup()
    assert not setup.DEST.exists()
    assert (stage / "ready.txt").read_text(encoding="ascii") == setup.READY
    assert (stage / "vendor/example/info.txt").read_bytes() == b"sample"
    entries = (stage / "python313._pth").read_text().splitlines()
    assert entries == ["python313.zip", ".", "vendor", r"..\..", r"..\..\src"]
    assert runner.call_count == 3
    commands = [call.args[0][4:] for call in runner.call_args_list]
    assert commands == [
        ["lab.py", "doctor"],
        ["studio.py", "list"],
        ["-m", "workbench.publication", "verify"],
    ]
    assert all(call.kwargs == dict(cwd=setup.ROOT, check=True) for call in runner.call_args_list)
    stage.rename(setup.DEST)
    setup.sys.executable = str(setup.DEST / "python.exe")
    setup.installed()
    assert runner.call_count == 6
    runner.side_effect = subprocess.CalledProcessError(1, "doctor")
    with pytest.raises(subprocess.CalledProcessError):
        setup.installed()
    assert (setup.DEST / "ready.txt").read_text() == setup.READY


@pytest.mark.parametrize("file", ["ready.txt", "python313._pth"])
def test_incomplete_install_is_never_assumed_ready(fake_runtime, file):
    stage, runner = fake_runtime
    setup.setup()
    (stage / file).write_text("wrong")
    stage.rename(setup.DEST)
    setup.sys.executable = str(setup.DEST / "python.exe")
    with pytest.raises(ValueError, match="Incomplete"):
        setup.installed()
    assert runner.call_count == 3


def test_original_batch_contract():
    install = (ROOT / "Setup_Lab.cmd").read_text(encoding="ascii")
    launch = (ROOT / "Open_Lab.cmd").read_text(encoding="ascii")
    assert "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip" in install
    assert "-OutFile" not in install and "-MaximumRedirection 0" in install
    assert "[IO.File]::Open($part,[IO.FileMode]::CreateNew" in install
    assert "RawContentStream.CopyTo($output)" in install
    assert install.index("Set-Location -LiteralPath $root") < install.index("CreateDirectory")
    assert install.index("Test-RetailArchive $part") < install.index("[IO.File]::Move")
    assert install.index("Test-RetailArchive $file") < install.index("ExtractToDirectory")
    assert install.index("$LASTEXITCODE") < install.index("[IO.Directory]::Move")
    for text in (launch, install):
        assert "--check-installed" in text
        assert not re.search(r"(?i)ExecutionPolicy|Remove-Item|^\s*(?:rd|del|erase)\s", text, re.M)


def batch(root, text, arg):
    """The only wrappers executed have downloads, installers and servers stubbed out."""
    assert not re.search(r"(?i)Invoke-WebRequest|https?://|prepare\.py|studio\.py", text)
    if "powershell.exe" in text:
        assert text.count("$local=Join-Path") == 1
        assert text.index("$local=Join-Path") < text.index("CreateDirectory")
        text = text.replace(
            "$local=Join-Path",
            "if($root -ne $env:RDL_TEST_ROOT){throw 'Outside fixture'};$local=Join-Path",
        )
    (root / "mock.cmd").write_bytes(text.replace("\n", "\r\n").encode("ascii"))
    return subprocess.run(
        [str(Path(os.environ["SystemRoot"]) / "System32/cmd.exe"), "/d", "/c", "mock.cmd", arg],
        cwd=root,
        env={**os.environ, "RDL_TEST_ROOT": str(root)},
        timeout=25,
        capture_output=True,
        check=False,
    )


PROBE = r'".local\win313\python.exe" -B -X utf8 tools\windows\prepare.py --check-installed >nul'


@pytest.mark.skipif(os.name != "nt", reason="Batch and PowerShell layout on Windows")
@pytest.mark.parametrize(
    "mode", ["ready_only", "valid", "corrupt", "interrupted", "collision", "reject"]
)
def test_mock_setup_batch(project, mode):
    trusted = tiny("marker.txt", b"only test data")
    archive = project / "embedded.zip"
    archive.write_bytes(trusted if mode != "reject" else b"wrong")
    stage = project / ".local"
    destination = stage / "win313"
    cache = project / ".cache/windows-kit/python-3.13.17-embed-amd64.zip"
    if mode == "ready_only":
        destination.mkdir(parents=True)
        (destination / "ready.txt").write_bytes(b"unverified")
    if mode == "corrupt":
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b"old bytes")
    text = (ROOT / "Setup_Lab.cmd").read_text(encoding="ascii")
    text = text.replace(PROBE, "exit /b 11")
    text, n = re.subn(r"\$hash='[0-9A-F]{64}'", "$hash='" + sha256(trusted).hexdigest() + "'", text)
    assert n == 1
    text, n = re.subn(
        r'Invoke-WebRequest [^"]+;',
        "@{RawContentStream=[IO.File]::OpenRead((Join-Path $root 'embedded.zip'))};",
        text,
    )
    assert n == 1
    substitute = "[IO.File]::WriteAllText((Join-Path $stage 'ready.txt'),'ok');$LASTEXITCODE=0"
    if mode == "interrupted":
        substitute = "$LASTEXITCODE=99"
    if mode == "collision":
        substitute = "[IO.Directory]::CreateDirectory($dest)|Out-Null;" + substitute
    text = text.replace(
        r"& (Join-Path $stage 'python.exe') -B -X utf8 'tools\windows\prepare.py'", substitute
    )
    result = batch(project, text, "--quiet")
    assert b"Outside fixture" not in result.stderr
    success = mode in ("valid", "corrupt")
    assert result.returncode == (0 if success else 1), result.stderr[-500:]
    assert (destination / "marker.txt").exists() == success
    if success:
        assert (destination / "ready.txt").read_bytes() == b"ok"
    if mode == "corrupt":
        assert cache.read_bytes() == b"old bytes"
    if mode == "ready_only":
        assert (destination / "ready.txt").read_bytes() == b"unverified"
    if mode == "collision":
        assert not list(destination.iterdir())
    if mode in ("interrupted", "reject"):
        assert not destination.exists()
    if mode == "interrupted":
        assert cache.read_bytes() == trusted and list(stage.glob("setup-*"))
    if mode == "reject":
        assert not cache.exists() and list(cache.parent.glob("*.partial"))


@pytest.mark.skipif(os.name != "nt", reason="Batch preference on Windows")
@pytest.mark.parametrize("kind", ["local", "venv", "both", "bad", "missing"])
def test_mock_launch_batch(project, kind):
    if kind in ("venv", "both", "bad"):
        python = project / ".venv/Scripts/python.exe"
        python.parent.mkdir(parents=True)
        python.write_bytes(b"unused")
    if kind != "venv":
        setup.DEST.mkdir(parents=True)
        (setup.DEST / "ready.txt").write_text("fake")
        if kind != "missing":
            (setup.DEST / "python.exe").write_bytes(b"unused")
    text = (ROOT / "Open_Lab.cmd").read_text(encoding="ascii")
    text = text.replace(PROBE, "call :probe")
    text, n = re.subn(
        r'"%LAB_PYTHON%" -B -X utf8 studio\.py serve [^\n]*', "echo SELECTED %LAB_PYTHON%", text
    )
    assert n == 2
    text += "\n:probe\nexit /b " + ("1" if kind == "bad" else "0") + "\n"
    result = batch(project, text, "--no-browser")
    if kind in ("bad", "missing"):
        assert result.returncode == 1 and b"SELECTED" not in result.stdout
    else:
        folder = b".venv" if kind == "venv" else b".local"
        assert result.returncode == 0 and b"SELECTED " + folder in result.stdout
