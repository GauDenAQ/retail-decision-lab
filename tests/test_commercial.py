"""Independent reconciliation of pilot costs using exact fractions."""

import csv
import math
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from commercial.pricing import price, render


def test_margin_divisor_and_rounding():
    assert price(100, ".2", ".25") == Decimal(160)
    assert price(1, 0, ".1") == Decimal(2)
    assert price(0, ".5", ".2") == Decimal(0)
    assert price(100, Decimal(".1"), 0) == Decimal(110)
    assert price(10_000_000, 0, ".999999999999") == Decimal(10**19)


@pytest.mark.parametrize(
    "invalid", [1, "1.01", "-.1", True, float("nan"), "Inf", "NaN", "", "20%", 0.3]
)
def test_bad_target(invalid):
    with pytest.raises(ValueError):
        price(100, 0, invalid)


def test_bad_cost():
    with pytest.raises(ValueError):
        price(-100, 0, ".2")
    with pytest.raises(ValueError):
        price("10.5", 0, ".2")
    with pytest.raises(ValueError):
        price(100, "-.2", 0)


def test_frozen_quote_matches_exact_arithmetic():
    file = Path(__file__).resolve().parents[1] / "commercial" / "estimate.csv"
    assert file.read_text(encoding="utf-8-sig") == render()
    with file.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(set((r["project"], r["scenario"]) for r in rows)) == 9
    assert set(r["project"] for r in rows) == {"P01", "P03", "P07"}
    for r in rows:
        labor = sum(
            int(r[k + "_days"]) * int(r[k + "_vnd_per_day"])
            for k in ("product", "data", "optimization", "engineering", "qa")
        )
        assert labor == int(r["labor_vnd"])
        cost = labor + sum(
            int(r[k + "_vnd"]) for k in ("hosting", "licenses", "extra_testing", "warranty")
        )
        reserve = cost * (1 + Fraction(r["contingency"]))
        target = Fraction(r["margin"])
        assert int(r["base_cost_vnd"]) == cost and int(r["reserved_cost_vnd"]) == reserve
        assert math.ceil(reserve / (1 - target)) == int(r["pretax_vnd"])
