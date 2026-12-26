"""Actual-day accrual, household substitution and group-level assignment."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from itertools import product
from math import exp, fsum

import numpy as np
import pytest

from .checks import config, persisted, plain


@pytest.mark.parametrize("start,months,finish", [
    ("2023-01-31", 1, "2023-02-28"),
    ("2024-01-31", 1, "2024-02-29"),
    ("2024-02-29", 12, "2025-02-28"),
    ("2023-11-30", 3, "2024-02-29"),
    ("2026-12-31", 2, "2027-02-28"),
    ("2024-01-31", 2, "2024-03-31"),
])
def test_calendar_clipping(start, months, finish):
    from projects.P03.funding import term_days
    origin, end = date.fromisoformat(start), date.fromisoformat(finish)
    assert term_days(origin, months) == (end - origin).days


@pytest.mark.parametrize("basis", [360, 365])
def test_transfer_limited_by_account_balance_and_preexisting_renewals(basis):
    from projects.P03.funding import cashflows
    # Of 10k additional product-level funding, 1.2k comes from the same holder.
    r = cashflows(100000, 1200, .5, .6, .9, 91, basis, 200, 10)
    wanted = (8800 * Decimal(".020") - 60000 * Decimal(".001")) * 91 / basis
    assert r["value"] == pytest.approx(float(wanted))
    assert r["bank"] == pytest.approx(8800)
    assert r["shifted"] == pytest.approx(1200)
    assert r["cost"] == pytest.approx(r["reserve"] * .6)
    auto = cashflows(100000, 0., 1., 1., 0., 91, basis, 200, 10)
    assert auto["value"] == pytest.approx(-auto["reserve"])
    assert auto["bank"] == 0.
    no_action = cashflows(100000, 0., .2, .2, 0., 91, basis, 200, 0)
    assert all(x == 0 for x in no_action.values())


def portfolio_value(data, policies):
    """Compute from individual clients. Our fixture matures only on the 1st or 18th."""
    contracts = {row["group"]: row for row in policies}
    by_month = {term["months"]: term for term in data["terms"]}
    cap_used = defaultdict(float)
    reserve, value = [], []
    for client in data["clients"]:
        plan = contracts.get(client["group"])
        if plan is None:
            continue
        term = by_month[plan["months"]]
        start = date.fromisoformat(client["maturity"])
        assert start.day <= 28
        year, month = divmod(start.month - 1 + plan["months"], 12)
        end = date(start.year + year, month + 1, start.day)
        accrual = (end - start).days / data["basis"] / 10000.
        principal = client["principal"]
        increase = (1. - client["p0"]) * (1. - exp(-client["elasticity"] * plan["bp"] * term["fit"]))
        delta = principal * increase
        delta -= min(client["balance"], delta * client["shift"])
        held = principal * accrual * plan["bp"]
        reserve.append(held)
        value.append(delta * term["spread_bp"] * accrual - (client["p0"] + increase) * held)
        cap_used[plan["months"]] += principal
    if fsum(reserve) > data["budget"] + 1e-8:
        return None
    if any(amount > by_month[month]["cap"] + 1e-8 for month, amount in cap_used.items()):
        return None
    return fsum(value)


def make_case(update):
    from retail_lab.world import make_world
    from projects.P03 import model
    w, _ = make_world(6, seed=710)
    w.update(deposit=np.array([50000., 20000., 10000., 42000., 70000., 60000.]),
             deposit_due=np.array([1, 1, 18, 18, 1, 1]),
             recent=np.array([0, 0, 1, 0, 0, 2]), consent=np.array([True] * 4 + [False, True]),
             activity=np.array([.14, .45, .69, .95, .3, .5]),
             segment=np.array([0, 0, 1, 2, 1, 2]))
    cfg = {**config(model), "n": 6, **update}
    data = model.generate(w, cfg)
    assert {c["id"] for c in data["clients"]} == {0, 1, 2, 3}
    return data, cfg


@pytest.mark.parametrize("update", [
    {}, {"budget_bp": 0.}, {"basis": 360, "curve_bp": -240.},
    {"short_cap": 0., "middle_cap": .1, "long_cap": .95, "sensitivity": 1.9},
    {"market_bp": 170., "sensitivity": .2}, {"sensitivity": 0.},
])
def test_independent_deposit_sweep(update):
    from projects.P03 import model
    data, cfg = make_case(update)
    groups = sorted({q["group"] for q in data["clients"]})
    assert len(groups) == 3
    options = [[None] + [dict(group=g, months=m, bp=b) for m, b in product([3, 6, 12], [10, 20, 30])]
               for g in groups]
    feasible = []
    for choice in product(*options):
        value = portfolio_value(data, [row for row in choice if row])
        if value is not None:
            feasible.append(value)
    expected = max(feasible)
    actual = model.solve(data, cfg)
    assert actual["status"] == "OPTIMAL"
    assert actual["objective"] == pytest.approx(expected)
    assert portfolio_value(data, actual["rows"]) == pytest.approx(expected)
    if update.get("sensitivity") == 0 or update.get("budget_bp") == 0:
        assert actual["rows"] == []


def test_deposit_hard_limits_and_independent_hidden_cashbook(tmp_path):
    from projects.P03 import model, audit
    data, cfg = make_case({"budget_bp": 30., "sensitivity": 1.9})
    actual = model.solve(data, cfg)
    assert actual["rows"]
    assert not audit.check(plain(data), actual, cfg)
    # A customer doubled into a second term, an invalid basis-point level, a cancelled consent.
    for i, rows in enumerate([actual["rows"] + [actual["rows"][0]],
                              [dict(actual["rows"][0], bp=11), *actual["rows"][1:]]]):
        forged = persisted(tmp_path, f"invalid_deposit_{i}.json", dict(actual, rows=rows))
        assert audit.check(plain(data), forged, cfg)
    changed = plain(data)
    member = next(c for c in changed["clients"] if c["group"] == actual["rows"][0]["group"])
    member["consent"] = False
    assert audit.check(changed, actual, cfg)
    neutral = {"demand": np.ones(6), "sensitivity": np.ones(6)}
    scored = model.evaluate(data, actual, neutral, cfg)
    assert scored["kpi"] == pytest.approx(portfolio_value(data, actual["rows"]))
    assert scored["extra_bank_k"] == pytest.approx(scored["extra_product_k"] - scored["internal_k"])
    assert 0 <= scored["already_renewing_cost_k"] <= scored["expected_cost_k"] <= scored["reserved_k"]
