"""Retrospective upper bound on served volume, never an argument to a policy."""

import numpy as np
from projects.P13 import model


def minimum_lost(initial, capacities, demand, budget):
    """Perfect foresight. Full visits and earliest service weakly dominate any smaller refill."""
    n,horizon = demand.shape
    if (demand.dtype.kind not in "iu" or np.any(demand < 0) or type(budget) is not int
            or budget < 0 or np.shape(initial) != (n,) or np.shape(capacities) != (n,)
            or np.any(np.asarray(initial)>np.asarray(capacities)) or np.min(initial) < 0):
        raise ValueError("Invalid bound inputs")
    kmax = min(horizon,budget)
    cumulative = np.vstack((np.zeros(n,dtype=np.int64),demand.T.cumsum(axis=0)))
    previous = np.maximum(cumulative-initial,0)
    cost = np.zeros((n,kmax+1), dtype=np.int64)
    cost[:,0] = previous[-1]
    for k in range(1,kmax+1):
        prices = np.full_like(previous, model.INF)
        for u in range(k,horizon+1):
            end_loss = np.maximum(cumulative[u]-cumulative[k-1:u]-capacities,0)
            prices[u] = np.min(previous[k-1:u]+end_loss,axis=0)
        cost[:,k] = prices[-1]
        previous = prices
    optimum,_ = model._allocate(cost,budget)
    return int(optimum)


def diagnostics(data, requested, locked):
    available = np.array(data["initial"])
    targets = model._book(data,locked)[:,:4]
    deficit = 0
    for day in range(4):
        net = np.maximum(available,targets[:,day])-requested[:,day]
        deficit += int(np.maximum(-net,0).sum())
        available = np.maximum(net,0)
    cap = data["capacities"]
    total = int(requested.sum())
    whole = minimum_lost(data["initial"],cap,requested,data["visits"])
    remaining = data["visits"] - int(np.count_nonzero(targets))
    restricted = deficit + minimum_lost(available,cap,requested[:,4:],remaining)
    if not (0 <= whole <= restricted <= total):
        raise ArithmeticError("Inconsistent perfect service limits")
    return dict(demand=total, min_lost_free=whole, min_lost_fixed4=restricted,
                locked4_lost=deficit, remaining=remaining)

