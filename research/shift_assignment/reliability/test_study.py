"""Check post-hoc files without running the optimizer or expanding the panel."""

import json

import pytest

from . import study


def test_inventory_and_proof_integrity(monkeypatch):
    def stop(*args, **kwargs):
        pytest.fail("A stored repeat must never call the optimizer")

    monkeypatch.setattr(study.api, "decide", stop)
    record = json.loads((study.FOLDER / "evidence.json").read_bytes())
    missing = dict(record, plans=record["plans"][1:])
    with pytest.raises(ValueError):
        study.review(missing)
    record["plans"][0][1]["ceiling"] += 1
    with pytest.raises(ValueError):
        study.review(record)
