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


def test_fractional_reserve_keeps_the_published_quote_reproducible(monkeypatch):
    from commercial import pricing
    from decimal import localcontext
    plans = list(pricing.PLANS)
    label, hosting, *rest = plans[1]
    plans[1] = (label, hosting+2, *rest)
    monkeypatch.setattr(pricing, "PLANS", tuple(plans))
    with localcontext() as ctx:
        ctx.prec = 7
        rows = list(csv.DictReader(pricing.render().splitlines()))
    assert rows[1]["reserved_cost_vnd"] == "103264002.24"
    assert rows[1]["pretax_vnd"] == "137685337"
    for row in rows:
        exact = int(row["base_cost_vnd"])*(1 + Fraction(row["contingency"]))
        assert Fraction(row["reserved_cost_vnd"]) == exact
        assert int(row["pretax_vnd"]) == math.ceil(exact / (1-Fraction(row["margin"])))


def test_price_and_estimates_ignore_ambient_decimal_context():
    from commercial import pricing
    from decimal import localcontext, ROUND_FLOOR, Inexact, Overflow
    baseline = pricing.render()
    with localcontext() as context:
        context.prec = 1
        context.Emax = 7
        context.rounding = ROUND_FLOOR
        context.traps[Inexact] = True
        context.traps[Overflow] = False
        assert pricing.price(92200000, ".12", ".25") == Decimal(137685334)
        assert pricing.render() == baseline
        assert context.prec == 1 and context.Emax == 7 and context.traps[Inexact]
        assert not context.traps[Overflow] and context.rounding == ROUND_FLOOR


@pytest.mark.parametrize("change", ["extra","short","negative","boolean","rate","rate_bool",
                                   "few_rates","negative_cost","mislabel","few_plans","few_cases","missing"])
def test_reject_misaligned_pilot_assumptions(monkeypatch,change):
    from commercial import pricing
    pilots = dict(pricing.PILOTS)
    days = list(pilots["P01"])
    plans = list(pricing.PLANS)
    rates = list(pricing.RATES)
    if change == "extra":
        days[1] += (100,)
    elif change == "short":
        days[1] = days[1][:-1]
    elif change in ("negative","boolean"):
        days[1] = days[1][:-1] + ((True if change=="boolean" else -1),)
    elif change in ("rate","rate_bool"):
        rates[2] = True if change=="rate_bool" else Decimal(rates[2])
    elif change == "few_rates":
        rates.pop()
    elif change == "negative_cost":
        plans[0] = (plans[0][0],-1,*plans[0][2:])
    elif change == "mislabel":
        plans.reverse()
    elif change == "few_plans":
        plans.pop()
    elif change == "few_cases":
        days.pop()
    elif change == "missing":
        del pilots["P07"]
    pilots["P01"] = tuple(days)
    monkeypatch.setattr(pricing, "PILOTS", pilots)
    monkeypatch.setattr(pricing, "PLANS", tuple(plans))
    monkeypatch.setattr(pricing, "RATES", tuple(rates))
    with pytest.raises(ValueError):
        pricing.render()
