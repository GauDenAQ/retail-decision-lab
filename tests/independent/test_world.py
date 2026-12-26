"""Observability, key integrity, randomness and basic distribution checks."""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pytest


def test_distinct_streams_and_independent_world_replay():
    from retail_lab.world import AS_OF, canonical, make_world
    assert AS_OF.utcoffset() == timedelta(hours=7)
    first, latent = make_world(997, 707)
    second, other = make_world(997, 707)
    features = ("id", "region", "segment", "consent", "recent", "income", "spend",
                "balance", "deposit", "limit", "activity", "risk", "digital")
    secret = ("demand", "sensitivity", "default", "u")
    assert set(secret).isdisjoint(first) and "seed" not in first
    for key in features:
        np.testing.assert_array_equal(first[key], second[key])
        assert np.isfinite(first[key]).all()
    assert not np.array_equal(first["rng"].integers(0, 1000, 50),
                              latent["rng"].integers(0, 1000, 50))
    for key in secret:
        np.testing.assert_array_equal(latent[key], other[key])
        assert all(not np.shares_memory(first[f], latent[key]) for f in features)
    ordered = canonical({**{key: first[key][::-1] for key in features},
                         "rng": first["rng"], "future_outcome": latent["u"]})
    assert "future_outcome" not in ordered
    for key in features:
        np.testing.assert_array_equal(ordered[key], first[key])
    # Sanity checks for directional correlations in this deterministic synthetic population.
    for field in ("spend", "balance"):
        assert np.corrcoef(first["income"], first[field])[0, 1] > 0
    assert np.corrcoef(first["digital"], first["activity"])[0, 1] > 0
    assert 0 < first["consent"].mean() < 1
    assert 0 < (first["deposit"] > 0).mean() < 1


@pytest.mark.parametrize("field, bad", [
    ("id", 1), ("region", 7), ("segment", -1), ("recent", -1),
    ("income", -1), ("spend", float("nan")), ("digital", 1.001),
    ("risk", float("inf")), ("limit", -5), ("deposit", -3),
])
def test_invalid_record_not_accepted(field, bad):
    from retail_lab.world import make_world, validate_world
    world, _ = make_world(5, 707)
    world[field][0] = bad
    with pytest.raises(ValueError):
        validate_world(world)


def test_event_time_does_not_replace_knowledge_time():
    from datetime import datetime
    from retail_lab.world import known
    cutoff = datetime.fromisoformat("2024-02-29T23:59:00+07:00")
    at_cutoff = dict(event_at="2024-01-31T01:00:00+07:00",
                     observed_at="2024-02-29T16:59:00+00:00")
    late = dict(at_cutoff, observed_at="2024-02-29T16:59:01+00:00")
    assert known([late, at_cutoff], cutoff) == [at_cutoff]
    with pytest.raises(ValueError):
        known([dict(at_cutoff, observed_at="2024-01-30T00:00:00+07:00")], cutoff)
    with pytest.raises(ValueError):
        known([dict(at_cutoff, event_at="2024-01-31T01:00:00")], cutoff)
    with pytest.raises(ValueError):
        known([], cutoff.replace(tzinfo=None))


def test_relational_view_has_no_duplicate_or_future_labels(tmp_path):
    import csv
    from datetime import datetime
    from retail_lab.world import AS_OF, export_tables
    folder = tmp_path / "Kịch bản ngoài mẫu"
    export_tables(folder, n=97, seed=334)

    def table(name):
        with (folder / (name + ".csv")).open(encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))

    customers = table("customers")
    ids = [row["id"] for row in customers]
    assert len(ids) == len(set(ids)) == 97
    assert sum(int(row["members"]) for row in table("households")) == 97
    assert {row["id"] for row in table("accounts")} == set(ids)
    subjects = {row["id"] for row in customers if row["consent"] == "True"}
    observed, later = table("history"), table("future")
    assert len(observed) and len(later)
    assert len(observed) + len(later) == 12 * len(subjects)
    assert len({(r["id"], r["event_at"]) for r in observed + later}) == 12 * len(subjects)
    for r in observed + later:
        assert r["id"] in subjects
        event = datetime.fromisoformat(r["event_at"])
        learned = datetime.fromisoformat(r["observed_at"])
        assert learned >= event + timedelta(days=30)
    assert all(datetime.fromisoformat(r["observed_at"]) <= AS_OF for r in observed)
    assert all(datetime.fromisoformat(r["observed_at"]) > AS_OF for r in later)
    assert any(r["spend"] == "" for r in observed)


def test_default_channels_and_margin_align_with_offers(tmp_path):
    """Check the shared catalog and the actual solver under default assumptions."""
    import csv
    from projects.P01 import model
    from retail_lab.world import export_tables, make_world
    w, _ = make_world(100, seed=909)
    data = model.generate(w, {})
    output = tmp_path / "Kênh"
    export_tables(output, n=100, seed=909)
    with (output / "channels.csv").open(encoding="utf-8", newline="") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["channel"]))
    assert [int(r["capacity"]) for r in rows] == list(data["capacities"])
    assert [float(r["unit_cost"]) for r in rows] == pytest.approx(list(data["fees"]))
    with (output / "products.csv").open(encoding="utf-8", newline="") as f:
        products = sorted(csv.DictReader(f), key=lambda r: int(r["product"]))
    assert [float(r["margin"]) for r in products] == pytest.approx(list(data["margin"]))
    from projects.P07 import model as staff
    actual = staff.generate(w, {})["staff"]
    with (output / "staff.csv").open(encoding="utf-8", newline="") as f:
        roster = list(csv.DictReader(f))
    assert len(roster) == len(actual)
    for j, person in enumerate(roster):
        assert int(person["staff_id"]) == j
        assert int(person["region"]) == actual[j]["region"]
        assert int(person["minutes"]) == actual[j]["minutes"]
        assert [int(v) for v in person["skills"].split("|")] == actual[j]["skills"]


def test_empty_duplicate_and_missing():
    from retail_lab.world import make_world, validate_world
    empty, score = make_world(0, 33)
    assert len(empty["id"]) == len(score["u"]) == 0
    world, _ = make_world(3, 33)
    del world["consent"]
    with pytest.raises(ValueError):
        validate_world(world)
