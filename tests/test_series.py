import pytest

from retail_lab.benchmark import summarize
from retail_lab.cli import overrides
from retail_lab.engine import config, load


def test_paired():
    assert summarize([4])["ci95"] is None
    a = summarize([-1, 0, 1])
    assert a["wins"] == a["losses"] == a["ties"] == 1
    assert a["worst"] == -1 and a["sd"] == 1 and a["mean"] == 0
    assert a["ci95"][0] == pytest.approx(-a["ci95"][1])


def test_invalid_override():
    m, _ = load("P01")
    for params in (
        {"call_pct": -1},
        {"seed": 300},
        {"top_k": 0.1},
        {"cash_per_client": float("inf")},
    ):
        with pytest.raises(ValueError):
            config(m, "small", params)
    with pytest.raises(ValueError):
        overrides(["a=3", "a=4"])
