"""Exercise both the compact table and full reproducibility path on two development portfolios."""

import json
from hashlib import sha256
from shutil import copytree
from zipfile import ZipFile
import pytest

from . import publication as p
from .market import SCENARIO, canonical, stamp
from .trial import build, examine, lock, plan, write_new

SEEDS = [3701, 3702]


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    root = tmp_path_factory.mktemp("dispatch-src")
    for s in SEEDS:
        data = build(s, "smoke", SCENARIO)
        write_new(root / f"{s}.json", dict(code=lock(), data=data, seconds=1.0, hash=stamp(data)))
    write_new(root / "seeds.json", SEEDS)
    return root


def dev_mode(m):
    def dev_plan(path):
        assert json.loads(path.read_bytes()) == SEEDS
        return SEEDS

    def dev_check(data, seed, profile, scenarios, *, fresh, cross):
        assert profile == "small" and cross
        examine(data, seed, "smoke", scenarios, fresh=fresh, cross=cross)

    m.setattr(p, "plan", dev_plan)
    m.setattr(p, "examine", dev_check)


@pytest.fixture(scope="module")
def dev_package(original, tmp_path_factory):
    folder = tmp_path_factory.mktemp("dispatch-pub") / "doc"
    with pytest.MonkeyPatch.context() as m:
        dev_mode(m)
        source, archive = original / "seeds.json", folder.parent / "pack.zip"
        p.export(source, original, folder, archive)
        archive.rename(folder / archive.name)
    return folder


@pytest.fixture
def release(dev_package, monkeypatch):
    dev_mode(monkeypatch)
    return dev_package


@pytest.fixture
def pkg(release, tmp_path):
    folder = copytree(release, tmp_path / "bản thử")
    return folder, folder / "pack.zip"


def test_release(release, original):
    folder = release
    path = folder / "pack.zip"
    a = p.verify(folder)
    assert a == p.verify(folder, path) == p.verify(folder, path, True)
    assert a["samples"] == 2 and a["rows"] == 48
    with pytest.raises(ValueError, match="Plan commitment"):
        plan(original / "seeds.json")
    with pytest.raises(ValueError, match="Attach"):
        p.verify(folder, resolve=True)
    with pytest.raises(ValueError, match="unused"):
        p.export(folder / "seeds.json", original, folder, path)


@pytest.mark.parametrize(
    "key", ["score", "realized", "reference", "order", "minute", "input_hash", "size", "extra"]
)
def test_ledger(pkg, key):
    folder, path = pkg
    table = folder / "observations.csv"
    rows = p.parse(table.read_bytes(), SEEDS)
    if key == "order":
        rows.reverse()
    elif key == "size":
        rows.pop()
    elif key in ("reference", "input_hash"):
        rows[0][key] = "x"
    elif key == "extra":
        table.write_bytes(table.read_bytes().replace(b"seed,", b"new,seed,"))
    else:
        field = "minutes" if key == "minute" else key
        rows[0][field] += 1
    if key != "extra":
        table.write_bytes(p.table(rows))
    with pytest.raises(ValueError):
        p.verify(folder)
    with pytest.raises(ValueError):
        p.verify(folder, path)


@pytest.mark.parametrize(
    "key", ["fingerprint", "path", "time", "bind", "source", "mark", "settlement", "envelope"]
)
def test_archive(pkg, key):
    folder, path = pkg
    summary = folder / "summary.json"
    info = json.loads(summary.read_bytes())
    with ZipFile(path) as z:
        payload = {n: z.read(n) for n in z.namelist()}
    first = next(iter(payload))
    if key == "path":
        payload["../" + first] = payload.pop(first)
    elif key == "time":
        info["measured_seconds"][0] += 5
    elif key == "fingerprint":
        info["archive_sha256"] = "1" * 64
    else:
        row = json.loads(payload[first])
        if key == "bind":
            row["hash"] = "x"
        elif key == "source":
            row["code"] = "z"
        elif key == "mark":
            row["seconds"] = False
        elif key == "envelope":
            row["extra"] = 1
        else:
            row["data"]["scenarios"]["combined"]["methods"]["candidate"]["realized"] += 1
            row["hash"] = stamp(row["data"])
        payload[first] = canonical(row) + b"\n"

    with ZipFile(path, "w") as z:
        for n, raw in payload.items():
            z.writestr(n, raw)
    if key != "fingerprint":
        info["archive_sha256"] = sha256(path.read_bytes()).hexdigest()
    summary.write_bytes(canonical(info))
    with pytest.raises(ValueError):
        p.verify(folder, path)


def test_numbers():
    assert p.close([{"a": 1.01}], [{"a": 1.01 + 1e-14}])
    assert not p.close(True, 1)
    assert not p.close([1], [1, 2])
    assert not p.close(1.0, 1.00001)
    with pytest.raises(ValueError, match="too large"):
        p.read_record(bytes(p.MAX_INPUT + 1), 1, "anything", False)


def test_frozen_table():
    assert p.plan is plan and p.examine is examine
    assert p.verify()["rows"] == 2400
