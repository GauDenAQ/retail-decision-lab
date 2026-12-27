"""A moved test must run once and only once."""
from pathlib import Path

import pytest

from .batches import ISOLATE, ROOT, compare, inventory, split


@pytest.mark.parametrize("scope", list(ISOLATE))
def test_each_file_belongs_to_one_process(scope):
    _, parts = split(scope)
    visible = {ROOT / name for name in inventory()[scope]}
    assert visible
    assigned = []
    for group in parts:
        files = {p for s in group if not s.startswith("--ignore=")
                 for p in visible if ROOT/s in p.parents}
        for path in group:
            if path.startswith("--ignore="):
                files = {p for p in files if ROOT/path.split("=")[1] not in p.parents}
        assert files
        assigned.extend(files)
    compare([str(f) for f in visible], [str(f) for f in assigned])


@pytest.mark.parametrize("file", ["test_new.py", "new_test.py"])
def test_report_unknown_sibling_even_outside_existing_targets(tmp_path, file):
    assert inventory(tmp_path)["product"] == set()
    extra = tmp_path / "extra" / "package" / file
    extra.parent.mkdir(parents=True)
    extra.write_text("raise AssertionError('never import me')", encoding="utf8")
    with pytest.raises(ValueError, match="unregistered or overlapping test"):
        inventory(tmp_path)


def test_omit_data_and_virtualenv_before_traversal(tmp_path, monkeypatch):
    import os
    from .receipt import pytest_ignore_collect

    root = tmp_path / ".cache" / "A source checkout"
    hidden = (".cache", "runs", "Data", "evidence", "venv3", "qa", "QA-results",
              "quality/.hidden", "quality/raw", "tests/data", "tests/qa", "tests/runs",
              "node_modules", "tools/offline/.venv", "unrelated_environment")
    for path in hidden:
        ignore = root / path
        ignore.mkdir(parents=True,exist_ok=True)
        (ignore / "test_ignored.py").touch()
    (root / "unrelated_environment" / "pyvenv.cfg").touch()
    included = ("tests/data_test.py","tests/unit/test_foo.py","publication/evidence/test_data.py")
    for filename in included:
        f = root / filename
        f.parent.mkdir(parents=True,exist_ok=True)
        f.touch()

    scan = os.scandir

    def guarded(path):
        assert Path(path).relative_to(root).as_posix() not in hidden, "scanned excluded directory"
        return scan(path)

    with monkeypatch.context() as context:
        context.setattr(os, "scandir", guarded)
        assert inventory(root)["product"] == set(included)
    for path in hidden:
        assert pytest_ignore_collect(root/path) is True
    assert pytest_ignore_collect(root/"publication"/"evidence") is None


def test_scan_limit_does_not_return_a_partial_inventory(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").touch()
    with pytest.raises(ValueError,match="scan limit"):
        inventory(tmp_path,limit=1)


@pytest.mark.parametrize("a,b", [
    ([], []), (["1","1"], ["1","1"]), (["1","2"], ["1","1"]),
    (["1","2"], ["1"]), (["1"], ["1","2"]),
])
def test_reject_partial_receipts(a, b):
    with pytest.raises(ValueError):
        compare(a, b)


def test_ci_kernel_does_not_change_settlement_or_other_checks(monkeypatch):
    import json
    from .batches import environment
    monkeypatch.setenv("RDL_KERNEL_SCOPE", json.dumps({
        "OPENBLAS_CORETYPE": None, "NPY_DISABLE_CPU_FEATURES": "AVX512F"}))
    monkeypatch.setenv("OPENBLAS_CORETYPE","Haswell")
    monkeypatch.setenv("NPY_DISABLE_CPU_FEATURES","AVX512F,AVX512_SKX")
    for scope in ISOLATE:
        discovery, parts = split(scope)
        for args in (discovery, parts[-1]):
            native = environment(args)
            assert "OPENBLAS_CORETYPE" not in native and "RDL_KERNEL_SCOPE" not in native
            assert native["NPY_DISABLE_CPU_FEATURES"] == "AVX512F"
        for group in parts[:-1]:
            selected = environment(group)
            assert selected["OPENBLAS_CORETYPE"] == "Haswell"
            assert selected["NPY_DISABLE_CPU_FEATURES"] == "AVX512F,AVX512_SKX"
            assert "RDL_KERNEL_SCOPE" not in selected


@pytest.mark.parametrize("name", ["PYTEST_ADDOPTS","PYTEST_PLUGINS"])
def test_external_filters_refused(monkeypatch, name):
    from .batches import environment
    monkeypatch.setenv(name, "-k test_ok")
    with pytest.raises(ValueError, match="PYTEST_ADDOPTS"):
        environment(["quality"])


def test_non_windows_exemptions_only():
    from .batches import platform_skips
    approved = [
        ["tests/test_windows_layout.py::test_mock_setup_batch[valid]",
         "setup", "Skipped: Batch and PowerShell layout on Windows"],
        ["tests/test_windows_layout.py::test_mock_launch_batch[local]",
         "setup", "Skipped: Batch preference on Windows"],
    ]
    assert platform_skips(approved, windows=False) == [r[0] for r in approved]
    with pytest.raises(ValueError):
        platform_skips(approved, windows=True)
    for index,value in enumerate(("unrelated.py::test_mock_launch_batch[local]", "call", "other")):
        bad = list(approved[1])
        bad[index] = value
        with pytest.raises(ValueError):
            platform_skips([bad], windows=False)
    with pytest.raises(ValueError):
        platform_skips(approved+approved, windows=False)

@pytest.mark.parametrize("folder",["data_quality","data2vec","qa_checks","runs_engine","model/evidence","data_pipeline","docs"])
def test_tracked_files_bypass_folder_exclusions(tmp_path,folder):
    from .batches import compare_manifest
    p = tmp_path / folder
    p.mkdir(parents=True)
    (p / "__init__.py").touch()
    (p / "test_registration.py").touch()
    with pytest.raises(ValueError,match="source package in excluded"):
        inventory(tmp_path)
    names=["tests/test_live.py",folder+"/test_registration.py"]
    with pytest.raises(ValueError,match="missing=.*test_registration"):
        compare_manifest(names,{"product":{"tests/test_live.py"}})


def test_versioned_test_paths_only():
    from .batches import compare_manifest
    names=["tests/test_one.py","quality/two_test.py"]
    files={"product":{names[0]},"quality":{names[1]}}
    assert compare_manifest(names+["projects/test.cjs","tests/notatest.py","test_data/a.py"],files)==2
    with pytest.raises(ValueError,match="extra=.*two_test.py"):
        compare_manifest(names[:1],files)
