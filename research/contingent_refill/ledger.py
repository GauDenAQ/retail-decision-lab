"""Post-decision ledger. All charges apply to the whole network for 14 days."""

from __future__ import annotations

import numpy as np

from research.early_service import study


def check(condition, message):
    if not condition:
        raise ValueError(message)


def score(data, visits, demand, adaptive=True):
    calendar = study.targets(data, visits)
    check(demand.shape == calendar.shape and demand.dtype.kind in "iu" and
          np.all((demand >= 0) & (demand <= 10000)), "Invalid request stream")
    stock = np.array(data["initial"], dtype=np.int64)
    starts, deliveries, paid, empty, idle = (np.empty_like(calendar) for _ in range(5))
    for t, goals in enumerate(calendar.T):
        starts[:, t] = stock
        incoming = np.maximum(0, goals-stock)
        empty[:, t] = (incoming == 0) & (goals > 0)
        deliveries[:, t] = incoming
        stock += incoming
        paid[:, t] = np.minimum(stock, demand[:, t])
        stock -= paid[:, t]
        idle[:, t] = stock
    short = demand.astype(np.int64)-paid
    check(np.all(starts+deliveries == paid+idle), "Cash balance")
    daily = dict(visits=np.count_nonzero(calendar, axis=0).tolist(),
                 empty=empty.sum(axis=0).tolist(), opening=starts.sum(axis=0).tolist(),
                 loaded=deliveries.sum(axis=0).tolist(), served=paid.sum(axis=0).tolist(),
                 lost=short.sum(axis=0).tolist(), closing=idle.sum(axis=0).tolist())
    total = demand.sum(axis=1)
    valid = total > 0
    check(np.any(valid), "No demand")
    share = paid.sum(axis=1)[valid]/total[valid]
    card = study.matched(data, visits, demand, "shield" if adaptive else "reference")
    check(card["holding_k"] == int(idle.sum()) and card["trips"] == sum(daily["visits"])
          and card["served_bundles"] == int(paid.sum()) and card["shortage_bundles"] == int(short.sum())
          and card["terminal_cost_k"] == 12*int(np.maximum(0, np.asarray(data["terminal"])-stock).sum())
          and card["met"] == (100*int(paid.sum()) >= 98*int(demand.sum())), "Inconsistent ledger")
    return dict(card, daily=daily, empty_trips=int(empty.sum()), worst_machine=float(share.min()),
                machines_short3=int(np.count_nonzero(np.count_nonzero(short, axis=1) >= 3)),
                max_machine_lost=int(short.sum(axis=1).max()))
