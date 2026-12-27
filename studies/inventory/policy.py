"""Stochastic lot sizing with a restricted menu and exact stock replay on that menu."""

import numpy as np

from projects.P13 import model
from .forecast import fit

INF = 10**16


def _clean(data: dict) -> dict:
    required = {"forecast", "initial", "capacities", "visits", "ids", "terminal",
                "trip_cost", "holding", "penalty"}
    if (not isinstance(data, dict) or set(data) != required | {
            "history", "source", "cutoff", "first_day"}
            or data["cutoff"] != -1 or data["first_day"] != -42
            or data["source"] != "simulation"):
        raise ValueError("Expected only the P13 observation at cutoff -1")
    d = model.from_forecast(**{k: data[k] for k in required})
    if (not 1 <= len(d["ids"]) <= 180 or len(d["forecast"][0]) != 14
            or not isinstance(data["history"], list)
            or len(data["history"]) != len(d["ids"])):
        raise ValueError("Misaligned inputs or unsupported size")
    order = sorted(range(len(d["ids"])), key=data["ids"].__getitem__)
    d["history"] = [data["history"][i] for i in order]
    return d


def _leftovers(volume: np.ndarray, width: int) -> np.ndarray:
    """For each row and y=0..width-1 return sum_s max(y-volume_s, 0)."""
    offsets = width * np.arange(len(volume))[:, None]
    bins = np.minimum(volume, width - 1) + offsets
    hist = np.bincount(bins.ravel(), minlength=len(volume) * width).reshape(-1, width)
    out = np.zeros_like(hist, dtype=np.int64)
    out[:, 1:] = hist[:, :-1].cumsum(axis=1).cumsum(axis=1)
    return out


def intervals(d: dict, paths: np.ndarray):
    """Price each segment assuming a reset to y, including surplus removal, for search only."""
    n, samples, horizon = paths.shape
    cap = np.asarray(d["capacities"])
    width = max(2, int(cap.max()) + 1)
    levels = np.arange(width)
    feasible = (levels > 0) & (levels <= cap[:, None])
    start = np.asarray(d["initial"])
    end = np.asarray(d["terminal"])[:, None]
    idle, lost = d["holding"], d["penalty"]
    edge = np.full((horizon, horizon + 1, n), INF, dtype=np.int64)
    target = np.zeros_like(edge, dtype=np.int16)
    prefix = np.zeros((horizon + 1, n), dtype=np.int64)
    for t in range(horizon):
        carry = np.zeros((n, width), dtype=np.int64)
        volume = np.zeros((n, samples), dtype=np.int64)
        for u in range(t + 1, horizon + 1):
            volume += paths[:, :, u - 1]
            surplus = _leftovers(volume, width)
            carry += idle * surplus
            # Lost demand plus terminal deficit equals the positive part
            # of (aggregate demand + terminal target - opening stock).
            effective = volume
            if u == horizon:
                effective = volume + end
                surplus = _leftovers(effective, width)
            shortage = effective.sum(axis=1)[:, None] - samples * levels + surplus
            value = carry + lost * shortage
            if t == 0:
                prefix[u] = value[np.arange(n), start]
            value = np.where(feasible, value + samples * d["trip_cost"], INF)
            y = value.argmin(axis=1)
            target[t, u] = y
            edge[t, u] = value[np.arange(n), y]
    return prefix, edge, target


def menus(d: dict, paths: np.ndarray):
    """One reset-model proposal per machine and exact visit count, including zero."""
    prefix, edge, target = intervals(d, paths)
    horizon, _, n = edge.shape
    maximum = min(horizon, d["visits"])
    suffix = np.full((horizon + 1, maximum + 1, n), INF, dtype=np.int64)
    suffix[horizon, 0] = 0
    tail = np.zeros(suffix.shape, dtype=np.int16)
    calendars = np.zeros((n, maximum + 1, horizon), dtype=np.int16)
    costs = np.full((n, maximum + 1), INF, dtype=np.int64)
    costs[:, 0] = prefix[horizon]
    for k in range(1, maximum + 1):
        for t in range(horizon - k + 1):
            options = edge[t, t + 1:] + suffix[t + 1:, k - 1]
            tail[t, k] = t + 1 + options.argmin(axis=0)
            suffix[t, k] = np.minimum(options.min(axis=0), INF)
        first = prefix[:-1] + suffix[:-1, k]
        costs[:, k] = np.minimum(first.min(axis=0), INF)
        machines = np.flatnonzero(costs[:, k] < INF)
        t = first.argmin(axis=0)[machines]
        for j in range(k, 0, -1):
            u = tail[t, j, machines]
            calendars[machines, k, t] = target[t, u, machines]
            t = u
    return calendars, costs


def reprice(d: dict, paths: np.ndarray, calendars: np.ndarray) -> np.ndarray:
    """Exact sums of costs over planning paths. A visit can only increase stock."""
    _, samples, horizon = paths.shape
    stock = np.asarray(d["initial"], dtype=np.int64)[:, None, None]
    costs = np.count_nonzero(calendars, axis=2).astype(np.int64) * d["trip_cost"] * samples
    for t in range(horizon):
        balance = np.maximum(stock, calendars[:, :, t, None]) - paths[:, None, :, t]
        stock = np.maximum(0, balance)
        costs += d["penalty"] * (stock - balance).sum(axis=2)
        costs += d["holding"] * stock.sum(axis=2)
    short = np.maximum(0, np.asarray(d["terminal"])[:, None, None] - stock)
    return costs + d["penalty"] * short.sum(axis=2)


def select(d: dict, paths: np.ndarray, alternatives: list[list[dict]]) -> list[dict]:
    calendars, surrogate = menus(d, paths)
    costs = np.where(surrogate < INF, reprice(d, paths, calendars), INF)
    # Add both incumbents at their own counts. Keep the proposal on an exact tie.
    idx = np.arange(len(d["ids"]))
    for rows in alternatives:
        proposal = model._book(d, rows)
        k = np.count_nonzero(proposal, axis=1)
        other = reprice(d, paths, proposal[:, None, :])[:, 0]
        win = other < costs[idx, k]
        costs[idx[win], k[win]] = other[win]
        calendars[idx[win], k[win]] = proposal[win]
    _, count = model._allocate(costs, d["visits"])
    chosen = calendars[idx, count]
    return [dict(id=d["ids"][i], day=int(t), target=int(chosen[i, t]))
            for t, i in zip(*np.nonzero(chosen.T))]


def plan(data: dict) -> dict:
    """No seed, scenario, future demand, or evaluator enters this function."""
    d = _clean(data)
    forecast = fit(d["history"])
    baseline = model.solve(d, {})["rows"]
    caps = dict(zip(d["ids"], d["capacities"]))
    reference = [{**r, "target": min(caps[r["id"]], r["target"] + 2)} for r in baseline]
    candidate = select(d, forecast.paths, [baseline, reference])
    return dict(baseline=baseline, reference=reference, candidate=candidate)
