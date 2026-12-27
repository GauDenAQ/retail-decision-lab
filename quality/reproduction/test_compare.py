"""Local sensitivity regression and negative controls."""
import json
import shutil
import sys

import pytest

from quality.reproduction import compare


def test_sensitivity_is_isolated():
    report = compare.fixture()
    old, new = report["base_original"], report["base_recomputed"]
    key = "coordination"
    assert report["matched"] == 1199
    assert old[key]["mean"] > 0 > new[key]["mean"]
    assert old[key]["holm_p"] > 0.9 and new[key]["holm_p"] > 0.9
    for k in old:
        if k != key:
            assert old[k] == new[k]


@pytest.mark.parametrize("kind", ["input_hash", "seed", "blob", "code_hash"])
def test_mismatch_is_not_a_timeout(kind, tmp_path):
    old = dict(compare.original()[0]["coordination", 313893907, "base"])
    folder = tmp_path / "limit"
    shutil.copytree(compare.HERE / "limit", folder)
    if kind == "blob":
        with (folder / "record.json.gz").open("ab") as f:
            f.write(b"x")
    else:
        old[kind] = "1"
    with pytest.raises(ValueError):
        compare.inspect(folder, old)


def test_difference_exit_code_no_overwrite(monkeypatch, tmp_path):
    report = compare.fixture()
    monkeypatch.setattr(compare, "compare", lambda _: report)
    path = tmp_path / "difference.json"
    monkeypatch.setattr(sys, "argv", ["cmp", "--root", ".", "--out", str(path)])
    assert compare.main() == 2
    assert json.loads(path.read_bytes()) == report
    with pytest.raises(FileExistsError):
        compare.main()


def test_identical_table():
    data, _ = compare.original()
    same = compare.describe(data, [])
    assert same["matched"] == same["compared"] == 1200
    assert same["base_original"] == same["base_recomputed"]
