"""Observed data and counterfactual scoring for P01."""
from __future__ import annotations

import math

import numpy as np


def _natural(x, name: str) -> int:
    if (isinstance(x, (bool, np.bool_)) or not isinstance(x, (int, float, np.integer, np.floating))
            or not math.isfinite(x) or x < 0 or int(x) != x):
        raise ValueError(f"{name} phải là số nguyên không âm")
    return int(x)


def from_offers(offers: list[dict], capacities, budget: float) -> dict:
    """Adapt a list of pre-priced offers, retaining the original row references."""
    caps = [_natural(c, "capacities") for c in capacities]
    if not caps or not math.isfinite(budget) or budget < 0:
        raise ValueError("Thiếu kênh hoặc ngân sách không hợp lệ")
    table = {name: [] for name in ("id", "channel", "product", "day", "value", "cost",
                                   "response", "eligible")}
    for row in offers:
        if not {"id", "channel", "value", "cost"} <= row.keys():
            raise ValueError("Thiếu trường đề xuất")
        i, ch = _natural(row["id"], "id"), _natural(row["channel"], "channel")
        val, cost, prob = float(row["value"]), float(row["cost"]), float(row.get("response", 0.))
        if (ch >= len(caps) or not math.isfinite(val) or not math.isfinite(cost)
                or cost < 0 or not 0 <= prob <= 1):
            raise ValueError("Giá trị, kênh, chi phí hoặc xác suất không hợp lệ")
        ok = row.get("eligible", True)
        if _natural(row.get("day", 0), "day") >= 30:
            raise ValueError("Ngày ngoài kỳ chiến dịch 0..29")
        if not isinstance(ok, (bool, np.bool_)):
            raise ValueError("eligible phải là bool")
        for name, x in zip(table, (i, ch, _natural(row.get("product", 0), "product"),
                                   _natural(row.get("day", 0), "day"), val, cost, prob, bool(ok))):
            table[name].append(x)
    return dict(table, capacities=caps, budget=float(budget), source="adapter", period=30)


def from_matrix(values, capacities, costs=None, budget: float | None = None) -> dict:
    """Small reference instances. Each column denotes a channel."""
    a = np.asarray(values, dtype=float)
    if not a.size:
        a = np.empty((0, len(capacities)))
    c = np.zeros_like(a) if costs is None else np.asarray(costs, dtype=float)
    if a.ndim != 2 or a.shape[1] != len(capacities) or a.shape != c.shape:
        raise ValueError("Sai kích thước ma trận")
    edges = [dict(id=i, channel=j, value=a[i, j], cost=c[i, j])
             for i, j in np.ndindex(a.shape)]
    return from_offers(edges, capacities, float(c.sum()) if budget is None else budget)


def generate(world: dict, cfg: dict) -> dict:
    from .simulation import build
    return build(world, cfg)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    from .simulation import score
    return score(data, decision, truth, cfg)


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    from .simulation import reasons
    return reasons(data, decision, cfg)
