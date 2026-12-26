"""Reproducibility, prefix budgets, replay, and interrupted stream recovery."""
import numpy as np
import orjson
import pytest

from . import stream


def _keyed(data):
    keys = ("channel", "day", "product", "base", "response", "value", "cost")
    return sorted((data["offset"] + int(i), *(data[k][j] for k in keys)) for j, i in enumerate(data["id"]))


def test_population_is_fixed_across_block_boundaries():
    joined, t = stream.build_block(813, 480, 361)
    a, ta = stream.build_block(813, 250, 361)
    b, tb = stream.build_block(1063, 230, 361)
    assert _keyed(joined) == _keyed(a) + _keyed(b)
    for k in t:
        assert np.array_equal(t[k], np.concatenate([ta[k], tb[k]]))


def test_global_resource_ledger_and_exact_reference(tmp_path):
    exact = stream.execute(160, 160, 41, 50, tmp_path / "whole", exact=True)
    grouped = stream.execute(160, 41, 41, 50, tmp_path / "split")
    assert exact["product_counts"] == grouped["product_counts"]
    assert exact["status"] == "OPTIMAL" and grouped["status"] == "FEASIBLE"
    upper = grouped["bound"]
    optimum = exact["methods"]["solve"]["objective"]
    assert grouped["methods"]["solve"]["objective"] <= optimum + 1e-8
    assert optimum <= upper + 1e-8
    for m in grouped["methods"].values():
        assert all(a <= b for a, b in zip(m["used"], grouped["global_limits"]))
    assert stream.replay(tmp_path / "split", 3) == grouped


def test_wrong_cost_or_duplicate_range_rejected(tmp_path):
    stream.execute(80, 20, 42, 50, tmp_path)
    path = tmp_path / "P01" / "blocks.jsonl"
    raw = path.read_bytes()
    rows = [orjson.loads(r) for r in raw.splitlines()]
    rows[1]["methods"]["solve"]["charged"][3] = 999999
    path.write_bytes(b"".join(orjson.dumps(row) + b"\n" for row in rows))
    with pytest.raises(ValueError):
        stream.replay(tmp_path, 0)
    path.write_bytes(raw.splitlines()[0] + b"\n" + raw)
    with pytest.raises(ValueError):
        stream.replay(tmp_path, 0)


def test_resume_without_resolving_prior_blocks(tmp_path, monkeypatch):
    original = stream._batch
    def interrupted(start, *args):
        if start == 40:
            raise InterruptedError
        return original(start, *args)
    monkeypatch.setattr(stream, "_batch", interrupted)
    with pytest.raises(InterruptedError):
        stream.execute(90, 20, 41, 50, tmp_path)
    old = (tmp_path / "P01" / "blocks.jsonl").read_bytes()
    assert len(old.splitlines()) == 2
    monkeypatch.setattr(stream, "_batch", original)
    answer = stream.execute(90, 20, 41, 50, tmp_path, resume=True)
    assert (tmp_path / "P01" / "blocks.jsonl").read_bytes().startswith(old)
    assert stream.replay(tmp_path, 4) == answer
    assert answer == stream.execute(90, 20, 41, 50, tmp_path / "clean")
    with pytest.raises(ValueError):
        stream.execute(90, 20, 41, 50, tmp_path, resume=True)


def test_invalid_stream_limits(tmp_path):
    for count, size, products in ((0, 10, 50), (10, 0, 50), (20, 20001, 50), (50, 50, 5)):
        with pytest.raises(ValueError):
            stream.execute(count, size, 42, products, tmp_path)
