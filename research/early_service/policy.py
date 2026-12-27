"""Blind policies. No seed, demand path, world identifier or future outcomes enter this module."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pilots.refill import policy as legacy
from projects.P13 import model
from research.service_level import planner
from studies.inventory.policy import _clean

from . import OPENINGS
from . import opening


@dataclass(frozen=True)
class Rule:
    opening: str
    price: int
    surge: int

    def __post_init__(self):
        if (self.opening not in OPENINGS or type(self.price) is not int or self.price not in (12, 30, 72, 180)
                or type(self.surge) is not int or self.surge not in (0, 110, 150)):
            raise ValueError("Unsupported policy")

    @property
    def name(self):
        return f"{self.opening}-{self.price}-{self.surge}"


def validate(data):
    _clean(data)
    if (data["ids"] != list(range(180)) or data["visits"] != 604 or
            [data[k] for k in ("trip_cost", "holding", "penalty")] != [25, 1, 12]):
        raise ValueError("Expected the unmodified P13 public profile")


def open_plan(data, forecast, reference, rule):
    """Construct before any requests are drawn. Only the first four days will execute."""
    validate(data)
    if rule.opening == "locked":
        return [dict(r) for r in reference]
    if rule.opening == "full":
        return [dict(r, target=data["capacities"][r["id"]]) if r["day"] < 4 else dict(r) for r in reference]
    if rule.opening == "menu":
        return opening.plan(data, forecast, reference, rule.price)[0]
    if rule.opening == "block":
        first = [r for r in reference if r["day"] < 4]
        suffix = [dict(r) for r in reference if r["day"] >= 4]
        local = model.from_forecast(np.asarray(data["forecast"])[:, :4], data["initial"],
                                    data["capacities"], len(first), ids=data["ids"])
        chosen, _, _ = planner.choose(local, forecast.paths[:, :, :4], first, rule.price)
        return chosen + suffix
    return planner.choose(data, forecast.paths, reference, rule.price)[0]


def pressure(start, factor, surge):
    """Use a calendar-based contingency, never a predicted or observed scenario label."""
    if start not in (4, 7, 10) or not .2 <= factor <= 2:
        raise ValueError("Invalid observation")
    if surge == 0:
        return np.full(14-start, factor)
    if start == 10:
        return np.full(4, min(1.65, max(.4, factor)) if factor < .75 or factor > 1.25 else 1.)
    if factor >= .75:
        return np.ones(14-start)
    # The first week is unusually quiet. Carry the low estimate through day 6,
    # but use the stated stress rate in the next block, still paying for the risk of a false alarm.
    return np.where(np.arange(start, 14) < 7, factor, surge / 100)


def revise(data, forecast, rule, start, window, budget):
    """Rebuild the full suffix. Nothing from an unexecuted opening schedule is carried over."""
    if not isinstance(window, legacy.Window) or start not in (4, 7, 10):
        raise ValueError("Wrong update boundary")
    days = 4 if start == 4 else 3
    available, served = window.available, window.served
    if (available.shape != (len(data["ids"]), days) or
            np.any(available > np.asarray(data["capacities"])[:, None]) or
            type(budget) is not int or not 0 <= budget <= data["visits"]):
        raise ValueError("Observation shape or quota")
    factor = legacy.estimate(forecast.mean[:, start-days:start], window, censored=True)
    rates = pressure(start, factor, rule.surge)
    stock = available[:, -1] - served[:, -1]
    d = legacy.remaining(data, start, stock, budget, forecast.mean)
    center = forecast.mean[:, None, start:]
    possible = rates * center + np.sqrt(rates) * (forecast.paths[:, :, start:] - center)
    paths = np.floor(np.maximum(0, possible) + .5).astype(np.int64)
    # An empty suffix always fits. Even a previous plan exceeding the new budget cannot leak in.
    proposed, value, empty = planner.choose(d, paths, [], rule.price)
    detail = dict(factor=factor, rates=rates.tolist(), projected_sum_k=value, empty_sum_k=empty)
    return [dict(r, day=r["day"]+start) for r in proposed], detail
