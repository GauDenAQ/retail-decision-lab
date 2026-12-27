"""A moved test must run once and only once."""
from pathlib import Path

import pytest

from .batches import ISOLATE, ROOT, compare, split


@pytest.mark.parametrize("scope", list(ISOLATE))
def test_each_file_belongs_to_one_process(scope):
    targets, parts = split(scope)
    visible = {f for p in targets for f in (ROOT/p).rglob("test_*.py")
               if ".cache" not in f.parts[len(ROOT.parts):]}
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
