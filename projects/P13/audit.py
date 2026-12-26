"""Independent saved-file checks. State-space inventory recursion certifies the bound."""

from __future__ import annotations

from math import fsum

import numpy as np


def _integer(x, limit=10_000):
    return type(x) is int and 0 <= x <= limit


def _history_check(d, cfg, n, days):
    if d["cutoff"] != -1 or d["first_day"] != -42 or len(d["history"]) != n:
        return False
    if cfg.get("n", n) != n or (n and days != (3 if cfg.get("profile") == "tiny" else 14)):
        return False
    for k, default in (("holding", 1), ("trip_cost", 25), ("penalty", 12)):
        if cfg.get(k, default) != d[k]:
            return False
    if n * days * cfg.get("visits_pct", 24) // 100 != d["visits"]:
        return False
    if d["ids"] != list(range(n)):
        return False
    for i, history in enumerate(d["history"]):
        if not isinstance(history, list) or len(history) != 42:
            return False
        if any(type(a) is not int or a < -1 or a > 10_000 for a in history):
            return False
        # Reconstruct the public calendar independently from model._season.
        phase = [1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2
        phase[3] *= 1.45
        observed = [x / phase[t % 14] for t, x in enumerate(history) if x >= 0]
        rate = fsum(observed) / max(len(observed), 1)
        if min(d["capacities"][i], int(rate + 0.5)) != d["terminal"][i]:
            return False
        for j, actual in enumerate(d["forecast"][i]):
            prior = [x for x in history[j::14] if x >= 0]
            pred = (sum(prior) + 2 * rate * phase[j]) / (len(prior) + 2)
            if int(pred + 0.5) != actual:
                return False
    return True


def _minimum(d, n, days):
    """Minimize over possible starting stocks instead of planning intervals."""
    if not n:
        return 0
    large = 10**16
    caps = np.array(d["capacities"], dtype=np.int64)
    limit = min(d["visits"], n * days)
    max_local = min(days, limit)
    stock = np.arange(int(max(caps)) + 1)
    feasible = stock <= caps[:, None]
    terminal = np.array(d["terminal"])[:, None]
    values = np.full((n, max_local + 1, len(stock)), large, dtype=np.int64)
    values[:, 0] = np.maximum(terminal - stock, 0) * d["penalty"]
    for q in np.array(d["forecast"], dtype=np.int64).T[::-1]:
        remainder = stock - q[:, None]
        held = np.maximum(remainder, 0)
        lost = held - remainder
        costs = held * d["holding"] + lost * d["penalty"]
        # Every choice of the morning inventory has a known immediate cost and next state.
        options = np.take_along_axis(values, held[:, None, :], axis=2) + costs[:, None, :]
        options = np.where(feasible[:, None, :], np.minimum(options, large), large)
        values = options.copy()
        if max_local and len(stock) > 1:
            higher = np.minimum.accumulate(options[:, :-1, :0:-1], axis=2)[:, :, ::-1]
            values[:, 1:, :-1] = np.minimum(values[:, 1:, :-1], higher + d["trip_cost"])
    frontier = values[np.arange(n), :, np.array(d["initial"], dtype=np.int64)]
    # At-most total visits. This chain uses a loop over local quantities.
    dp = np.zeros(limit + 1, dtype=np.int64)
    for curve in frontier:
        best = dp + curve[0]
        for count in range(1, max_local + 1):
            best[count:] = np.minimum(best[count:], dp[:-count] + curve[count])
        dp = best
    return int(dp[-1])


def check(data, decision, cfg):
    try:
        if not isinstance(data, dict) or not isinstance(decision, dict):
            return ["invalid object"]
        keys = ("ids", "initial", "terminal", "capacities", "forecast")
        if not all(isinstance(data[k], list) for k in keys):
            return ["invalid input vector"]
        n = len(data["ids"])
        days = len(data["forecast"][0]) if n else 0
        if n > 1024 or (n and not 1 <= days <= 31) or any(len(data[k]) != n for k in keys):
            return ["shape mismatch"]
        if not _integer(data["visits"], 10**9) or not all(
            _integer(data[k]) for k in ("trip_cost", "penalty", "holding")
        ):
            return ["budget or cost domain"]
        codes = {}
        for i, code in enumerate(data["ids"]):
            if not _integer(code, 2**31 - 1) or code in codes:
                return ["duplicate or invalid machine"]
            codes[code] = i
            cap = data["capacities"][i]
            if not _integer(cap, 128) or not all(
                _integer(data[k][i], cap) for k in ("initial", "terminal")
            ):
                return ["invalid inventory"]
            forecast = data["forecast"][i]
            if (
                not isinstance(forecast, list)
                or len(forecast) != days
                or not all(_integer(x) for x in forecast)
            ):
                return ["invalid demand"]
        if data["source"] == "simulation":
            if not _history_check(data, cfg, n, days):
                return ["inconsistent historical forecast or configuration"]
        elif data["source"] != "adapter" or "history" in data:
            return ["unknown data source"]
        rows = decision["rows"]
        if not isinstance(rows, list) or len(rows) > data["visits"]:
            return ["too many appointments"]
        plans = {}
        for item in rows:
            if not isinstance(item, dict) or set(item) != {"day", "id", "target"}:
                return ["bad appointment"]
            code, day, amount = item["id"], item["day"], item["target"]
            if not _integer(code, 2**31 - 1) or code not in codes or not _integer(day, days - 1):
                return ["unknown day or machine"]
            if not _integer(amount, data["capacities"][codes[code]]) or not amount:
                return ["invalid refill level"]
            if (code, day) in plans:
                return ["duplicate trip"]
            plans[code, day] = amount
        cost = len(plans) * data["trip_cost"]
        for code, i in codes.items():
            left = data["initial"][i]
            for day, asked in enumerate(data["forecast"][i]):
                level = plans.get((code, day), 0)
                if level > left:
                    left = level
                issued = min(left, asked)
                left -= issued
                cost += (asked - issued) * data["penalty"] + left * data["holding"]
            cost += max(0, data["terminal"][i] - left) * data["penalty"]
        if type(decision["objective"]) not in (int, float) or decision["objective"] != -cost:
            return ["forecast cost mismatch"]
        bound, gap = decision["bound"], decision["gap"]
        if decision["status"] == "OPTIMAL":
            if type(bound) not in (int, float) or type(gap) not in (int, float):
                return ["bad certificate types"]
            if gap != 0 or bound != -cost or cost != _minimum(data, n, days):
                return ["false optimality certificate"]
        elif decision["status"] != "FEASIBLE" or bound is not None or gap is not None:
            return ["invalid status or unproven bound"]
    except (TypeError, KeyError, IndexError, ValueError, OverflowError) as exc:
        return [f"invalid schema {exc}"]
    return []
