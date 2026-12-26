import csv
from datetime import datetime

import numpy as np
import pytest

from retail_lab.world import (
    AS_OF,
    canonical,
    export_tables,
    history,
    known,
    make_world,
    validate_world,
)


def test_isolation():
    a, b = make_world(256, 77)
    x, y = make_world(256, 77)
    b["default"] *= 2
    b["rng"].random(30)
    assert "risk" in a and not ({"default", "u", "seed", "response", "demand"} & a.keys())
    assert np.array_equal(a["rng"].random(20), x["rng"].random(20))
    assert np.corrcoef(a["income"], a["spend"])[0, 1] > 0.6
    assert np.array_equal(
        canonical({k: v[::-1] if k != "rng" else v for k, v in a.items()})["spend"], x["spend"]
    )
    for key, bad in [
        ("id", np.zeros(256)),
        ("region", np.full(256, 4)),
        ("digital", np.full(256, np.nan)),
        ("income", -a["income"]),
    ]:
        with pytest.raises(ValueError):
            validate_world({**a, key: bad})
    validate_world(make_world(0, 42)[0])


def test_time(tmp_path):
    a, _ = make_world(40, 42)
    rows = history(a, 42)
    past = known(rows)
    assert 0 < len(past) < len(rows)
    assert known([*rows, dict(rows[-1], response=8)]) == past
    assert any(x["spend"] is None for x in past)
    with pytest.raises(ValueError):
        known(rows, datetime(2024, 2, 29))
    with pytest.raises(ValueError):
        known([{**rows[0], "event_at": AS_OF.isoformat()}])
    out = tmp_path / "Dữ liệu có dấu"
    export_tables(out, 40, 42)
    with (out / "history.csv").open() as f:
        assert len(list(csv.DictReader(f))) == len(past)
    assert len(list(out.glob("*.csv"))) >= 12
