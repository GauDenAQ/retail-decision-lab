"""Regression checks against accidental changes to the archived table and reviewer."""

from copy import deepcopy

import pytest

from . import fixtures, market, oracle, panel, probes


def test_uncompressed_checker_on_tiny_problems():
    for i in range(24):
        p = fixtures.random_case(i)
        rows, best = oracle.exact(p)
        x = oracle.result(p, rows, fixtures.prices(p, i))
        assert market.evaluate(p, x)["score"] == best
        bad = deepcopy(x)
        bad["ceiling"] += 1
        with pytest.raises(ValueError):
            market.evaluate(p, bad)


def test_tiny_runner_is_nonvacuous():
    out = probes.tiny(15)
    assert out["trials"] == 90 and out["full"] == 180
    assert 0 < out["proved"] < 90 and out["improved"] > 0


@pytest.mark.parametrize(
    "kind",
    [
        "score",
        "price",
        "upper",
        "seed",
        "order",
        "peak",
        "cut",
        "step",
        "stage",
        "summary",
        "clock",
        "basis",
        "count",
    ],
)
def test_tampered_development_table(kind):
    f = panel.read(panel.REPORT)
    panel.check_panel(f)
    q = f["rows"][0]
    if kind == "score":
        q["v2"]["score"] = float(q["v2"]["score"])
    elif kind == "price":
        q["v3"]["ceiling"] -= 1
    elif kind == "upper":
        q["v3"]["upper"] -= 1
    elif kind == "seed":
        q["seed"] += 1
    elif kind == "order":
        q["order"].reverse()
    elif kind == "peak":
        q["peak_process_mib_to_date"] *= 10
    elif kind == "cut":
        f["rows"].pop()
    elif kind == "step":
        q["progress"]["search"] = "clock"
    elif kind == "stage":
        q["seconds"]["history_s"] += 5
    elif kind == "clock":
        q["outside_s"]["v0"] = -1
    elif kind == "basis":
        q["v3"]["basis"] = "compared"
    elif kind == "count":
        q["n"] = True
    else:
        f["summary"]["market"]["vs_v2"]["wins"] += 1
    with pytest.raises(ValueError):
        panel.check_panel(f)


def test_snapshot_hash_cannot_claim_altered_sources():
    data = panel.read(panel.REPORT)
    panel.fingerprint(data)
    data["source"]["dispatch/optimizer.py"] = "0" * 64
    with pytest.raises(ValueError):
        panel.fingerprint(data)
