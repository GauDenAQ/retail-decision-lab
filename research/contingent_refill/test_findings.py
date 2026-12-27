"""Recompute the reported comparisons and the two worked failures from the public ledger."""

import csv
from decimal import Decimal
import json

import pytest

from . import SCENES, limits, report, runner, verify


@pytest.fixture(scope="module")
def detail():
    with (runner.HERE/"observations.csv").open(encoding="utf-8", newline="") as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows) == 32*3*23
    series = {(int(row["position"]),row["scene"],row["method"]):row for row in rows}
    assert len(series) == len(rows)
    return series


@pytest.mark.parametrize("scene,main,other,pass_weak,added", [
    ("base", 26, 20, 24, Decimal("119.59375")),
    ("reversal", 23, 20, 23, Decimal("2647")),
    ("shift", 32, 32, 13, Decimal("1680.75")),
])
def test_observed_tradeoffs(detail,scene,main,other,pass_weak,added):
    def reached(row):
        return 50*int(row["shortage_bundles"]) <= int(row["demand_bundles"])
    def cost(row):
        return 25*int(row["trips"])+int(row["holding_k"])+12*int(row["shortage_bundles"])+300

    new = [detail[i,scene,report.BOTH] for i in range(1,33)]
    old = [detail[i,scene,report.CONTROL] for i in range(1,33)]
    assert sum(map(reached,new)) == main
    assert sum(map(reached,old)) == other
    assert sum(reached(x) and int(x["below90"]) > 0 for x in new) == pass_weak
    assert sum(cost(x)-cost(y) for x,y in zip(new,old)) == 32*added
    assert all(cost(x) == int(x["operating_k"]) for x in new+old)


def test_portfolio_has_multiple_efficiency_criteria():
    stats = json.loads((runner.HERE/"summary.json").read_text(encoding="utf-8"))["all32"]
    assert stats["ranking"][:3] == ["p360-w50-c1-s1", report.CARRY, report.BOTH]
    assert report.BOTH in stats["scenes"]["reversal"]["efficient_by_pass"]
    assert report.BOTH not in stats["scenes"]["base"]["efficient_by_pass"]
    assert all(min(stats["scenes"][s]["scores"][name]["attained"] for s in SCENES) < 29
               for name in runner.NAMES)


@pytest.mark.parametrize("position", [5,23])
def test_when_success_ceases_to_be_possible(position):
    entry = verify.read()[position-1]
    fresh = limits.period(entry,position)
    persisted = json.loads(limits.OUTPUT.read_text(encoding="utf-8"))["records"][position-1]
    assert persisted == fresh
    case = fresh["observations"]["reversal"][report.BOTH]
    if position == 23:
        assert case["first_unrecoverable_at"] == 4 and case["least_total_visits"][1] == 617
        assert case["required_loss_at_most"] == 268 and case["minimum_lost"] == [179,327,330,486,684]
    else:
        assert case["first_unrecoverable_at"] == 14
        assert case["required_loss_at_most"] == 234 and case["minimum_lost"][-2:] == [106,348]


def test_same_calendar_has_different_settlements():
    one = verify.read()[0]
    low, high = [one["panels"][report.BOTH][k] for k in ("shift","reversal")]
    assert one["traces"][low["trace"]][:3] == one["traces"][high["trace"]][:3]
    assert sum(low["daily"]["visits"][7:10]) == sum(high["daily"]["visits"][7:10]) == 170
    assert sum(low["daily"]["visits"][10:]) == 6
    assert sum(high["daily"]["visits"][10:]) == 284
    assert low["shortage_bundles"] == 16 and high["shortage_bundles"] == 230
