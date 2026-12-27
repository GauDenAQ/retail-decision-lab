"""Development-only tests. Every temporary byte stays in this package."""
from copy import deepcopy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import shutil
import stat
import tempfile
import zipfile

import pytest
from threadpoolctl import threadpool_limits

from quality.scale_trial_review import NOTICE
from quality.scale_trial_review.common import encoded, tag
from quality.scale_trial_review.dev import build
from . import HERE
from .__main__ import main, package
from .journal import resources
from .storage import MIB, Inventory


@pytest.fixture(scope="module")
def sample():
    with tempfile.TemporaryDirectory(dir=HERE) as name, threadpool_limits(1):
        local = Path(name)
        src = local/"source"
        p, pin, head, commit, reviews, last = build(src, "100k")
        dest = shutil.copytree(src, local/"export", ignore=shutil.ignore_patterns("writer.lock"))
        (dest/"registration.json").write_bytes(encoded(p))
        yield dict(folder=dest, registration=pin, head=head, commit=commit, reviews=reviews,
                   stage=last, dry=True)


@pytest.fixture
def job(sample):
    with tempfile.TemporaryDirectory(dir=HERE) as name:
        root = Path(name)
        yield dict(sample, folder=shutil.copytree(sample["folder"], root/"export"),
                   archive=root/"sample.zip", report=root/"sample.json")


def test_zip_tree_sizes_and_roundtrip(job):
    result = package(**job)
    root = job["folder"]
    tree = sorted([p.relative_to(root).as_posix(), p.stat().st_size, sha256(p.read_bytes()).hexdigest()]
                  for p in root.rglob("*") if p.is_file())
    inv = result["inventory"]
    assert result["disclaimer"] == NOTICE and result["dry"] and not result["published_review_run"]
    assert inv["files"] == len(tree) == 78 and inv["records"] == 33
    assert inv["tree_sha256"] == sha256(encoded(tree)).hexdigest()
    assert inv["stored_bytes"] == sum(row[1] for row in tree)
    assert inv["events"] == dict(OPEN=4, GATE=1, DONE=3, PAUSE=1, VERIFY_OPEN=1, CHECKED=1)
    assert inv["max_record_json_bytes"] == max(len(gzip.decompress(p.read_bytes())) for p in root.rglob("*.gz"))
    assert inv["max_record_gzip_bytes"] == max(p.stat().st_size for p in root.rglob("*.gz"))
    assert inv["record_bytes"] == {p.relative_to(root).as_posix():
                                   [p.stat().st_size, len(gzip.decompress(p.read_bytes()))]
                                   for p in root.rglob("*.gz")}
    target = root.parent/"unpacked"
    with zipfile.ZipFile(job["archive"]) as z:
        assert z.testzip() is None and z.namelist() == [name for name, *_ in tree]
        for item in z.infolist():
            assert item.date_time == (1980,1,1,0,0,0) and item.compress_type == zipfile.ZIP_STORED
            assert stat.S_ISREG(item.external_attr >> 16)
            assert z.read(item) == (root/item.filename).read_bytes()
        z.extractall(target)
    assert package(**dict(job, folder=target), verify=True) == result
    twin = dict(job, archive=root.parent/"twin.zip", report=root.parent/"twin.json")
    assert package(**twin) == result
    assert all(job[k].read_bytes() == twin[k].read_bytes() for k in ("archive", "report"))


def test_timing_and_arithmetic(job):
    data = package(**job)
    log = [json.loads(path.read_bytes()) for path in sorted(job["folder"].glob("*.event"))]
    assert data["primary"]["inference"] is None
    for i, case in enumerate(data["cases"]):
        d = log[case["done_event"]]
        c = log[case["checked_event"]]
        assert d["kind"] == "DONE" and d["index"] == i and c["kind"] == "CHECKED"
        res = case["resources"]
        assert res["charged_s"] == c["data"]["timing"][i]["elapsed_s"]
        assert res["charged_s"] == pytest.approx(d["data"]["elapsed_s"] + res["checked"]["recheck_s"])
        assert res["recorded_lp_s"] == pytest.approx(sum(r["lp_s"] for r in
                                                        [*res["pauses"], res["done"], res["checked"]]))
        assert res["lost_attempts"] == 0 and len(res["pauses"]) == int(i == 0)
        assert case["metrics"] == d["data"]["metrics"]
        assert sum(case["gap_saved_vnd_steps"]) == case["metrics"]["g0"]-case["metrics"]["g1"]
        assert case["metrics"]["free_blocks"] == case["over_prefix_blocks"]["free"]
        assert case["over_prefix_blocks"]["pooled"] == case["over_prefix_blocks"]["v0"] == 0
        assert all(abs(lp["restricted_dual_minus_primal_k"]) < 1e-3 for lp in case["lp"].values())
    res = deepcopy(data["cases"][0]["resources"])
    res["done"]["metrics"] = data["cases"][0]["metrics"]
    res["pauses"][0].update(reason="process_lost", peak_mib=None, cpu_s=None, lp_s=None)
    cfg = data["stages"]["100k"]["config"]
    lost = resources(res["done"], res["pauses"], res["checked"], cfg)
    assert lost["coverage"] == "partial" and lost["lost_attempts"] == 1
    changed = dict(res["checked"], recheck_s=1.+res["checked"]["recheck_s"])
    with pytest.raises(ValueError):
        resources(res["done"], res["pauses"], changed, cfg)


@pytest.mark.parametrize("key", ["head", "registration", "reviews", "commit", "stage", "dry"])
def test_wrong_approval(job, key):
    job[key] = dict(head=tag(12), registration=tag(7), reviews=[tag(0)], commit=tag(3)[:40],
                    stage="1m", dry=False)[key]
    with pytest.raises(ValueError):
        package(**job)
    assert not job["archive"].exists() and not job["report"].exists()


@pytest.mark.parametrize("kind", ["missing", "anchor", "pending", "foreign", "extra_folder", "oversize",
                                  "trailing_gzip", "canonical", "event", "chronology", "bad_metrics"])
def test_mutations(job, kind):
    folder = job["folder"]
    case = folder/"100k_00"
    first = case/"000001.json.gz"
    if kind == "missing":
        first.unlink()
    elif kind == "anchor":
        (case/"000001.anchor").write_bytes((case/"000002.anchor").read_bytes())
    elif kind == "pending":
        (case/".pending-v0").write_bytes(b".")
    elif kind == "foreign":
        (folder/"writer.lock").write_bytes(b".")
    elif kind == "extra_folder":
        (folder/"export").mkdir()
    elif kind == "oversize":
        first.write_bytes(gzip.compress(b"x"*(2*MIB+1)))
    elif kind == "trailing_gzip":
        first.write_bytes(first.read_bytes() + gzip.compress(b""))
    elif kind == "canonical":
        first.write_bytes(gzip.compress(gzip.decompress(first.read_bytes()) + b"\n"))
    elif kind == "event":
        (folder/"00000.event").write_bytes((folder/"00001.event").read_bytes())
    else:
        # Re-sign the entire event chain to exercise semantic checks beyond hashing.
        from quality.scale_trial_review import ZERO
        prev = ZERO
        for p in sorted(folder.glob("*.event")):
            row = json.loads(p.read_bytes())
            if row["kind"] == "DONE":
                if kind == "chronology":
                    row["time_ns"] = 1
                else:
                    row["data"]["metrics"]["edges"] += 1
            row.pop("sha256")
            row["prev"] = prev
            prev = tag(row)
            p.write_bytes(encoded(dict(row, sha256=prev)))
        job["head"] = prev
    with pytest.raises((ValueError, OSError)):
        package(**job)
    assert not job["archive"].exists() and not job["report"].exists()


@pytest.mark.parametrize("path", ["archive", "report"])
def test_output_clobber_and_tamper(job, path):
    package(**job)
    with pytest.raises(ValueError):
        package(**job)
    before = job[path].read_bytes()
    job[path].write_bytes(before[:-1]+bytes([before[-1]^1]))
    with pytest.raises(ValueError):
        package(**job, verify=True)
    assert job[path].read_bytes() != before


def test_late_change(job):
    from .journal import inspect
    store = Inventory(job["folder"])
    inspect(store, job["registration"], job["head"], job["commit"], job["reviews"], "100k", True)
    path = job["folder"]/"00000.event"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError):
        store.archive()


def test_new_output_appears_mid_publish(job, monkeypatch):
    from . import storage
    real = storage.os.link
    def race(src, dest):
        if dest == job["report"]:
            dest.write_bytes(b"occupied")
        return real(src, dest)
    monkeypatch.setattr(storage.os, "link", race)
    with pytest.raises(FileExistsError):
        package(**job)
    assert not job["archive"].exists() and job["report"].read_bytes() == b"occupied"


@pytest.mark.parametrize("bad", ["private", ".cache", "tmp.private", "..", "export", "link"])
def test_paths(job, bad):
    root = job["folder"].parent
    target = root/bad
    if bad == "link":
        try:
            target.symlink_to(job["folder"], target_is_directory=True)
        except OSError:
            # Creating a real link on Windows needs a privilege not available in all CI jobs.
            from types import SimpleNamespace
            from .storage import plain
            with pytest.raises(ValueError):
                plain(SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0))
            with pytest.raises(ValueError):
                plain(SimpleNamespace(st_mode=stat.S_IFDIR,
                                      st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT))
            return
        job["folder"] = target
    else:
        if bad not in ("..", "export"):
            target.mkdir()
        job["archive"] = target/"sample.zip"
    with pytest.raises(ValueError):
        package(**job)


def test_cli(job, capsys):
    args = ["--dry", "--folder", str(job["folder"]), "--registration", job["registration"],
            "--head", job["head"], "--commit", job["commit"], "--reviews", ",".join(job["reviews"]),
            "--stage", "100k", "--zip", str(job["archive"]), "--report", str(job["report"])]
    assert main(args) == 0
    row = json.loads(capsys.readouterr().out)
    assert row["report_sha256"] == sha256(job["report"].read_bytes()).hexdigest()
    assert main(args + ["--verify"]) == 0 and main(args) == 1
    with pytest.raises(SystemExit) as fail:
        main(args + ["--stage", "100k"])
    assert fail.value.code == 2
