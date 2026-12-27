"""Cross-policy examples use development seeds exclusively."""

import pytest

from workbench import pilots as p


@pytest.mark.parametrize("name", list(p.ROSTER))
def test_real_cluster(tmp_path, name):
    seed = p.DEVS[name]
    frozen = p.identity()
    p.batch(tmp_path, name, [seed], frozen)
    full = p.read(tmp_path / name / "index.json")
    assert len(full) == 3
    assert len({m["sha256"] for m in full}) == 3
    assert all(m["versions"] == p.versions() for m in full)
    for case, m in zip(p.SCENARIOS, full, strict=True):
        folder = tmp_path / name / "records" / str(seed) / case
        blob = (folder / "record.json.gz").read_bytes()
        raw = (folder / "manifest.json").read_bytes()
        r, meta = p.recall(name, seed, case, frozen["code_hash"], blob, raw, resolve=True)
        assert meta == m
        assert r["seed"] == seed and r["scenario"] == case
        assert r["unit"] and set(r["methods"]) == set(p.ROSTER[name])
    if name == "pricing":
        p.batch(tmp_path, name, [seed], frozen)
        assert p.read(tmp_path / name / "progress.json")["reused"] == 3
        assert p.read(tmp_path / name / "index.json") == full


def test_worst_is_difference_of_minima():
    def item(c, r):
        return dict(candidate=c, reference=r, baseline=3, guard=-2, worst=9)

    clusters = [[item(50, 10), item(20, 60), item(30, 40)], [item(1, 1), item(-3, -2), item(1, -5)]]
    report = p.analyze("pricing", clusters)
    assert report["worst"]["mean"] == 6
    assert report["worst"]["wins"] == 2
    assert report["primary"]["mean"] == pytest.approx(-5 / 6)
    assert report["scenarios"]["shift"]["paired"]["reference"]["losses"] == 2
    assert report["primary"]["n"] == 2
