"""Exact choice inside a finite, four-day nonanticipating order-up-to menu."""

from __future__ import annotations

import numpy as np

from projects.P13 import model


def calendars(paths, capacities, old):
    """Try every date pattern. Targets use a common quantile until the next appointment."""
    n, draws, days = paths.shape
    if days != 4 or draws != 128 or len(capacities) != n or old.shape != (n, days):
        raise ValueError("Expected 128 historical paths over four days")
    levels = np.asarray([63, 95, 111, 119, 123, 125, 126, 127])
    cap = np.asarray(capacities)
    cumulative = np.cumsum(paths, axis=2)
    available = {}
    for start in range(days):
        for end in range(start+1, days+1):
            amount = cumulative[:, :, end-1] - (cumulative[:, :, start-1] if start else 0)
            targets = np.sort(amount, axis=1)[:, levels]
            available[start, end] = np.column_stack((np.maximum(1, np.minimum(cap[:, None], targets)), cap))
    yield old
    yield np.zeros_like(old)
    for mask in range(1, 1 << days):
        visits = [t for t in range(days) if mask & (1 << t)]
        proposed = np.zeros((n, len(levels)+1, days), dtype=np.int64)
        for t, next_day in zip(visits, visits[1:]+[days]):
            proposed[:, :, t] = available[t, next_day]
        for one in proposed.transpose(1, 0, 2):
            yield one


def losses(initial, calendar, demand, premium):
    """Return the sum of forecast holding and stockout costs, by machine."""
    stock = np.asarray(initial, dtype=np.int64)[:, None]
    cost = np.zeros(len(stock), dtype=np.int64)
    for t in range(4):
        difference = np.maximum(stock, calendar[:, t, None])-demand[:, :, t]
        stock = np.maximum(0, difference)
        cost += stock.sum(axis=1) + premium*(stock-difference).sum(axis=1)
    return cost


def reduced_paths(forecast):
    mu = forecast.mean[:, None, :4]
    low = .4*mu + np.sqrt(.4)*(forecast.paths[:, :, :4]-mu)
    return np.floor(.5 + np.maximum(0, low)).astype(np.int64)


def frontier(data, forecast, reference, premium):
    paths = forecast.paths[:, :, :4]
    old = model._book(data, reference)[:, :4]
    n = len(old)
    quiet = reduced_paths(forecast)
    optimal = np.full((n, 5), model.INF, dtype=np.int64)
    options = np.zeros((n, 5, 4), dtype=np.int64)
    ix = np.arange(n)
    baseline = None
    for proposal in calendars(paths, data["capacities"], old):
        trips = np.count_nonzero(proposal, axis=1)
        objective = (losses(data["initial"], proposal, paths, premium) +
                     losses(data["initial"], proposal, quiet, 12) + 25*256*trips)
        if baseline is None:
            baseline = int(objective.sum())
        win = objective < optimal[ix, trips]
        optimal[ix[win], trips[win]] = objective[win]
        options[ix[win], trips[win]] = proposal[win]
    return options, optimal, baseline, int(np.count_nonzero(old))


def plan(data, forecast, reference, premium):
    options, costs, baseline, quota = frontier(data, forecast, reference, premium)
    value, counts = model._allocate(costs, quota)
    prefix = options[np.arange(len(costs)), counts]
    if value > baseline or np.count_nonzero(prefix) > quota:
        raise ArithmeticError("Reference lost despite menu inclusion")
    rows = [dict(id=data["ids"][i], day=int(t), target=int(prefix[i, t]))
            for t, i in zip(*np.nonzero(prefix.T))]
    return rows + [dict(r) for r in reference if r["day"] >= 4], value, baseline
