"""An alternate workflow. Commit day 10 and allow a single revision after that day."""

from __future__ import annotations

import numpy as np

from pilots.refill.policy import Window
from research.contingent_refill import kernel, policy as previous
from research.contingent_refill.ledger import check

from .policy import Block, Planner, update


def day_ten(planner: Planner, left, past, *, strategy):
    """Use only closed days 0–9. Return the day-10 orders and the observed regime."""
    stock = previous.observations_at(planner.data, 10, left, past)
    group, _ = previous.branches(10, planner.base, past, True)
    if strategy == "prefix" or group != "Q":
        rows, _ = planner.select(10, left, past)
        return [r for r in rows if r["day"] == 10], group
    check(strategy == "bridge", "Unknown day-10 rule")
    # A planned observation will separate the final regimes. Approximate that
    # future option with a branch-specific full-refill value, then commit only today.
    cfg = planner.cfg
    mean = update(planner.base, past, cfg.shrink)
    states = []
    for weight, level, price in ((1-cfg.late, .4, 12), (cfg.late, 1.6, cfg.price)):
        tail = Block(planner.cap, level * mean[:, 11:], cfg.shape, price).price(planner.end, 25.)
        law = kernel.transitions(level * mean[:, 10], int(planner.cap.max()) + 1, shape=cfg.shape)
        states.append(kernel.State(weight, price, 25., (law,), tail))
    offers = kernel.menus(planner.cap, states)
    targets, _, _ = kernel.commit(offers, stock, left)
    return [dict(id=int(i), day=10, target=int(targets[i, 0]))
            for i in np.flatnonzero(targets[:, 0])], group


def revise(planner: Planner, left, past, locked, closed, *, use_signal, high_price=360):
    """An owned day-10 window is required. No transaction after day 10 is admissible."""
    check(type(use_signal) is bool and type(high_price) is int and high_price in (36, 72, 180, 360),
          "Invalid signal setting")
    initial = previous.observations_at(planner.data, 10, left, past)
    cfg = planner.cfg
    check(isinstance(locked, list) and len(locked) <= left, "Over quota")
    target = np.zeros_like(initial)
    for v in locked:
        check(isinstance(v, dict) and set(v) == {"id", "day", "target"} and
              all(type(x) is int for x in v.values()) and v["day"] == 10 and
              0 <= v["id"] < len(initial) and 1 <= v["target"] <= planner.cap[v["id"]] and
              not target[v["id"]], "Invalid lock")
        target[v["id"]] = v["target"]
    check(isinstance(closed, Window) and all(isinstance(x, np.ndarray)
          and x.shape == (len(initial), 1) and x.dtype.kind in "iu" and np.all(x >= 0)
          for x in (closed.available, closed.served))
          and np.array_equal(closed.available[:, 0], np.maximum(initial, target))
          and np.all(closed.served <= closed.available), "Inconsistent day 10")
    stock = closed.available[:, 0] - closed.served[:, 0]
    seen = (*past, closed)
    before, _ = previous.branches(10, planner.base, past, True)
    signal = previous.signal(planner.base, seen, 10, 11) if use_signal else None
    # Control arm can use new inventory but does not revise its demand estimates.
    mean = update(planner.base, seen if use_signal else past, cfg.shrink)
    if before != "Q":
        modes = [(1., 1.6 if before == "H" else 1., cfg.price)]
    elif use_signal:
        modes = [(1., 1.6, high_price)] if signal >= 1. else [(1., .4, 12)]
    else:
        modes = [(1-cfg.late, .4, 12), (cfg.late, 1.6, cfg.price)]
    states = []
    for weight, level, price in modes:
        laws = tuple(kernel.transitions(level * mean[:, day], int(planner.cap.max()) + 1,
                                        shape=cfg.shape) for day in range(11, 14))
        states.append(kernel.State(weight, price, 25., laws, planner.end))
    offers = kernel.menus(planner.cap, states)
    matrix, _, _ = kernel.commit(offers, stock, left - len(locked))
    rows = [dict(id=int(i), day=11+int(t), target=int(matrix[i,t]))
            for t,i in zip(*np.nonzero(matrix.T))]
    return rows, dict(prior=before, signal=signal, remaining=left-len(locked),
                      high=bool(use_signal and signal >= 1.))
