"""Reconcile all 90 statement days and enumerate supports for tiny merchant cohorts."""
from itertools import product
from math import sin, cos, exp, pi, fsum
from copy import deepcopy

import numpy as np
import pytest

from .checks import plain, persisted, config


def daily(region, segment, package, duration, season, persistence):
    carry = .66 + .05 * segment
    minimum = min(1., persistence * (.22 + .115 * segment + .07 * (package - 1)))
    running = 0.
    turnover = balance = 0.
    for t in range(1, 91):
        active = 1. if t <= duration else minimum + (1. - minimum) * exp((duration - t)/18.)
        boost = .12 if t % 30 in (0, 1, 2, 3) else 0.
        factor = 1 + season * (boost + .16*sin((t+3*region)*pi/15) + .09*cos(2*pi*(t+region)/7))
        turnover += active * factor
        running = running * carry + active * factor
        balance += running
    return turnover, balance, active


@pytest.mark.parametrize("season,persistence", [(0., 0.), (.7, 1.3), (1., 1.)])
def test_seasonal_kernel_against_daily_recurrence(season, persistence):
    from projects.P11.flows import kernel
    actual = kernel(season, persistence)
    for r, g, kind, term in product(range(4), range(3), (1, 2), (15, 30, 45)):
        ix = (kind - 1) * 3 + term // 15 - 1
        observed = tuple(arr[r, g, ix] for arr in actual)
        assert observed == pytest.approx(daily(r, g, kind, term, season, persistence))
    with pytest.raises(ValueError):
        actual[0][0, 0, 0] = 0.


def profit(data, cfg, i, kind, term, demand=1., sensitivity=1.):
    group, region = data["segment"][i], data["region"][i]
    t, balances, _ = daily(region, group, kind, term, cfg["season"], cfg["persistence"])
    propensity = .93 - .4 * data["digital"][i] - .15 * data["activity"][i]
    rate = .17 + .16 * data["digital"][i] if kind == 1 else .19 + .28 * data["activity"][i] + .12 * group
    added = propensity * (1. - exp(-demand * rate * term / 15.))
    inside = min(1., data["internal"][i] * cfg["internal_scale"] * sensitivity)
    external = data["turnover"][i] * added * (1. - inside)
    cost = cfg["unit_k"] * kind * term // 15
    return external*(t*cfg["take_rate"] / 10000 + balances * cfg["funding_rate"]/36500) - cost


def test_tiny_catalog_over_all_budget_breakpoints(tmp_path):
    from projects.P11 import model, audit
    from retail_lab.world import make_world
    world, truth = make_world(7, 2287)
    world["income"][:] = 65000.
    world["consent"][:] = True
    world["recent"][:] = 0
    world["consent"][2] = False  # member 3 cannot override member 2
    cfg = {**config(model), "n": 7, "internal_scale": .7}
    data = plain(model.generate(world, cfg))
    assert data["household"] == [0, 1, 2, 3]
    choices = [None, *product([1, 2], [15, 30, 45])]
    order = [0, 2, 3]
    values = {(i, action): profit(data, cfg, i, *action) if action else 0.
              for i in order for action in choices}
    possibilities = []
    for plan in product(choices, repeat=3):
        expense = sum(cfg["unit_k"] * a[0] * a[1] // 15 for a in plan if a)
        benefit = fsum(values[i, a] for i, a in zip(order, plan))
        possibilities.append((expense, benefit))
    for limit in (0, 14, 15, 29, 30, 44, 45, 59, 60, 90):
        current = {**cfg, "budget_per_household": limit / 4.}
        optimal = max(value for cost, value in possibilities if cost <= limit)
        answer = model.solve(data, current)
        assert answer["objective"] == pytest.approx(optimal, abs=1e-6)
        assert answer["spent"] <= limit
        assert all(row["household"] in order for row in answer["rows"])
        forced = model.solve(data, {**current, "dp_cells": 0})
        assert forced["objective"] <= optimal + 1e-6
        assert forced["bound"] >= optimal - 1e-6
    assert answer["rows"]
    assert not audit.check(data, plain(answer), current)
    altered = deepcopy(answer)
    altered["rows"].append(dict(answer["rows"][0]))
    assert audit.check(data, persisted(tmp_path, "duplicate_merchant.json", altered), current)
    observed = model.evaluate(data, answer, truth, current)
    expected = []
    for row in answer["rows"]:
        i = row["household"]
        expected.append(profit(data, current, i, row["package"], row["days"],
                               demand=truth["demand"][2*i], sensitivity=truth["sensitivity"][2*i]))
    assert observed["kpi"] == pytest.approx(fsum(expected))
    assert observed["new_active_day90"] <= observed["new_active"] <= observed["selected"]
    assert observed["avg_daily_gross_k"] == pytest.approx(
        observed["avg_daily_net_k"] + observed["avg_daily_internal_k"])
    data["internal"] = [1.] * len(data["household"])
    assert model.solve(data, {**current, "internal_scale": 1.})["rows"] == []
