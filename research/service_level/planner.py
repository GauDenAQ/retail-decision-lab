"""Planning suffixes. No realized requests or simulation seed in this interface."""

from __future__ import annotations

import numpy as np

from pilots.refill import policy
from projects.P13 import model
from studies.inventory.policy import INF, _leftovers

from . import OPTIONS


def intervals(data, paths, premium):
    """Costs for a reset relaxation. A different price applies to actual and terminal shortage."""
    n, samples, horizon = paths.shape
    if (type(premium) is not int or premium < data["penalty"] or samples < 1
            or not horizon or paths.dtype.kind not in "iu" or np.any(paths < 0)
            or n != len(data["ids"])):
        raise ValueError("Invalid planning model")
    cap = np.array(data["capacities"])
    initial = np.array(data["initial"])
    floor = np.array(data["terminal"])[:,None]
    terminal_price = data["penalty"]
    width = max(2, int(cap.max())+1)
    levels = np.arange(width)
    ok = (levels > 0) & (levels <= cap[:,None])
    before = np.zeros((horizon+1,n), dtype=np.int64)
    cost = np.full((horizon,horizon+1,n), INF, dtype=np.int64)
    target = np.zeros_like(cost, dtype=np.int16)
    rows = np.arange(n)
    for t in range(horizon):
        demand = np.zeros((n,samples), dtype=np.int64)
        idle = np.zeros((n,width), dtype=np.int64)
        for u in range(t+1,horizon+1):
            demand += paths[:,:,u-1]
            balance = _leftovers(demand, width)
            idle += balance
            lost = demand.sum(axis=1)[:,None] - samples*levels + balance
            value = idle*data["holding"] + premium*lost
            if u == horizon:
                # (D+T-y)^+ - (D-y)^+ = [T-(y-D)^+]^+.
                residual = samples*floor + _leftovers(demand+floor,width) - balance
                value += terminal_price*residual
            if t == 0:
                before[u] = value[rows,initial]
            allowed = np.where(ok, value+samples*data["trip_cost"], INF)
            y = allowed.argmin(axis=1)
            cost[t,u] = allowed[rows,y]
            target[t,u] = y
    return before, cost, target


def propose(data, paths, premium):
    """Build exact-count menus using the same tie order as the previous policy."""
    before, edge, target = intervals(data,paths,premium)
    horizon, _, n = edge.shape
    maximum = min(horizon,data["visits"])
    tail = np.full((maximum+1,horizon+1,n), INF, dtype=np.int64)
    tail[0,-1] = 0
    after = np.zeros_like(tail, dtype=np.int16)
    frontier = np.zeros((n,maximum+1), dtype=np.int64)
    frontier[:,0] = before[-1]
    menu = np.zeros((n,maximum+1,horizon), dtype=np.int16)
    for k in range(1,maximum+1):
        for t in range(horizon-k+1):
            suffix = edge[t,t+1:] + tail[k-1,t+1:]
            after[k,t] = t+1 + suffix.argmin(axis=0)
            tail[k,t] = np.minimum(INF,suffix.min(axis=0))
        options = before[:-1] + tail[k,:-1]
        frontier[:,k] = np.minimum(INF,options.min(axis=0))
        rows = np.flatnonzero(frontier[:,k] < INF)
        t = options.argmin(axis=0)[rows]
        for j in range(k,0,-1):
            until = after[j,t,rows]
            menu[rows,k,t] = target[t,until,rows]
            t = until
    return menu,frontier


def reprice(data, paths, menu, premium):
    """True stock transition on planning paths. No inventory removal to meet a lower target."""
    levels = np.array(data["initial"], dtype=np.int64)[:,None,None]
    values = np.count_nonzero(menu,axis=2).astype(np.int64)*data["trip_cost"]*paths.shape[1]
    for t in range(paths.shape[2]):
        margin = np.maximum(levels,menu[:,:,t,None]) - paths[:,None,:,t]
        levels = np.maximum(margin,0)
        values += (levels*data["holding"] + (levels-margin)*premium).sum(axis=2)
    gap = np.maximum(0,np.array(data["terminal"])[:,None,None]-levels)
    return values+gap.sum(axis=2)*data["penalty"]


def choose(data, paths, previous, premium):
    menu, relaxed = propose(data,paths,premium)
    exact = np.where(relaxed < INF, reprice(data,paths,menu,premium), INF)
    n = len(menu)
    ix = np.arange(n)
    old = model._book(data,previous)
    k = np.count_nonzero(old,axis=1)
    legacy = reprice(data,paths,old[:,None,:],premium)[:,0]
    update = legacy < exact[ix,k]
    menu[ix[update],k[update]] = old[update]
    exact[ix[update],k[update]] = legacy[update]
    cost, counts = model._allocate(exact,data["visits"])
    if cost > int(legacy.sum()):
        raise ArithmeticError("Could not match the cost of the previous feasible suffix")
    matrix = menu[ix,counts]
    rows = [{"id": data["ids"][i], "day":int(t), "target":int(matrix[i,t])}
            for t,i in zip(*np.nonzero(matrix.T))]
    return rows, cost, int(legacy.sum())


def revise(data, forecast, method, start, window, budget, continuation):
    """Planning boundary matches pilots.refill. Only available and served quantities enter."""
    if method not in OPTIONS:
        plan, factor = policy.revise(data,forecast,method,start,window,budget,continuation)
        return plan, factor, None
    if not isinstance(window,policy.Window) or start not in (4,7,10):
        raise ValueError("Invalid decision epoch")
    width = 4 if start == 4 else 3
    if (window.available.shape != (len(data["ids"]),width)
            or type(budget) is not int or not 0 <= budget <= data["visits"]
            or np.any(window.available > np.asarray(data["capacities"])[:,None])):
        raise ValueError("Invalid observation or quota")
    mu = forecast.mean[:,start-width:start]
    factor = policy.estimate(mu,window,censored=True)
    premium, minimum = OPTIONS[method]
    rate = max(factor,minimum)
    stock = window.available[:,-1]-window.served[:,-1]
    d = policy.remaining(data,start,stock,budget,forecast.mean*rate)
    prior = [{**r, "day": r["day"]-start} for r in continuation]
    center = forecast.mean[:,None,start:]
    possible = rate*center+np.sqrt(rate)*(forecast.paths[:,:,start:]-center)
    paths = np.floor(np.maximum(possible,0.)+.5).astype(np.int64)
    relative, cost, old = choose(d,paths,prior,premium)
    report = dict(price=premium, rate=rate, projected_sum_k=cost, previous_sum_k=old)
    return [{**r, "day": r["day"]+start} for r in relative], factor, report

