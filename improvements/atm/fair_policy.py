"""Redistribute a fixed final quota. This module has no access to evaluation paths."""

import numpy as np

from research.contingent_refill import kernel, policy as original
from research.contingent_refill.ledger import check

from .extra_lock import revise
from .policy import update


def expected_loss(calendars, laws, stock):
    n, choices, days = calendars.shape
    width = laws[0].mass.shape[1]
    remaining = np.zeros((n, width, choices))
    levels = np.arange(width)[None, :, None]
    for day in reversed(range(days)):
        law = laws[day]
        forecast = law.lost[:, :, None] + law.mass @ remaining
        supply = np.maximum(levels, calendars[:, None, :, day])
        remaining = np.take_along_axis(forecast, supply, axis=1)
    return remaining[np.arange(n), stock]


def widen(offers, states, cap):
    """Reprice every fixed schedule under one additional bundle or full capacity."""
    limit = cap[:, None, None]
    base = offers.calendars
    calendars = np.concatenate((base, np.where(base, np.minimum(base+1, limit), 0),
                                np.where(base, limit, 0)), axis=1)
    width = states[0].laws[0].mass.shape[1]
    levels = np.arange(width)[None, :, None]
    expected = 0.
    tails = []
    for state in states:
        value = state.tail.value[:, :, None]
        for day in reversed(range(len(state.laws))):
            law = state.laws[day]
            before = (law.held + state.shortage * law.lost)[:, :, None] + law.mass @ value
            target = calendars[:, None, :, day]
            value = (np.take_along_axis(before, np.maximum(levels, target), axis=1)
                     + state.price * (target > 0))
        expected = expected + state.mass * value
        tails.append(kernel.Tail(value, np.broadcast_to(np.count_nonzero(calendars, axis=2)[:, None, :],
                                                       value.shape)))
    check(np.allclose(expected[:, :, :base.shape[1]], offers.expected), "Repricing drift")
    return kernel.Plans(calendars, tuple(tails), expected)


def proposals(planner, left, past, locked, view, weights, *, expanded=False, threshold=.03):
    control, _ = revise(planner, left, past, locked, view, use_signal=False)
    result = {"stock_100":control}
    # Only change the day-11 optimization in the low-signal branch. An unseen
    # regime, including a quiet or a rising day 10, is not passed to this call.
    prior, _ = original.branches(10, planner.base, past, True)
    if prior != "Q":
        return dict(result, **{f"fair_{w}":control for w in weights})
    stock = view.available[:, 0] - view.served[:, 0]
    cfg = planner.cfg
    mean = update(planner.base, past, cfg.shrink)[:, 11:]
    states = []
    for mass, level, price in ((1-cfg.late, .4, 12), (cfg.late, 1.6, cfg.price)):
        laws = tuple(kernel.transitions(level * mu, int(planner.cap.max()) + 1,
                                        shape=cfg.shape) for mu in mean.T)
        states.append(kernel.State(mass, price, 25., laws, planner.end))
    offers = kernel.menus(planner.cap, states)
    if expanded:
        offers = widen(offers, states, planner.cap)
    # A forward-looking penalty for concentration of losses under high demand.
    # The denominator is a proxy. Unserved prior demand is unavailable.
    served = sum(w.served.sum(axis=1) for w in (*past, view))
    volume = np.maximum(1., served + 1.6 * mean.sum(axis=1))
    projected = expected_loss(offers.calendars, states[1].laws, stock)
    tail = np.maximum(0., projected / volume[:, None] - threshold)
    for weight in weights:
        check(type(weight) is int and weight >= 0, "Invalid risk weight")
        adjusted = kernel.Plans(offers.calendars, offers.outcomes,
                                offers.expected + weight * tail[:, None, :])
        matrix, _, _ = kernel.commit(adjusted, stock, len(control))
        rows = [dict(id=int(i), day=11+int(t), target=int(matrix[i,t]))
                for t,i in zip(*np.nonzero(matrix.T))]
        result[f"fair_{weight}"] = rows
    return result
