"""Discrete plans, planned stop rules, and closed-form expected value."""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

HORIZON = 90
BATCH = 20
MAX_BLOCKS = 12
STRATA = 3
NORMAL = NormalDist()
CONTROLS = {
    "budget_k": ["Quỹ thử nghiệm (nghìn đồng)", 950, 0, 5000, 50],
    "alpha": ["Xác suất báo nhầm tối đa", 0.05, 0.001, 0.2, 0.001],
    "max_days": ["Số ngày tuyển tối đa", 28, 0, 60, 1],
    "effect_scale": ["Hệ số tác động", 1.0, -1.0, 2.0, 0.1],
    "uncertainty": ["Sai lệch hiệu ứng theo độ lệch chuẩn", 0.12, 0.0, 0.6, 0.02],
    "replications": ["Lượt mô phỏng mỗi thế giới", 5000, 100, 40000, 100],
}


def settings(cfg: dict) -> dict:
    out = {}
    for k, (_, default, lo, hi, _) in CONTROLS.items():
        x = cfg.get(k, default)
        if type(x) not in (float, int) or not math.isfinite(x) or not lo <= x <= hi:
            raise ValueError(k)
        if type(default) == int:
            if int(x) != x:
                raise ValueError(k)
            x = int(x)
        out[k] = x
    return out


@dataclass(frozen=True)
class Plan:
    segment: int
    blocks: int
    looks: int
    days: int
    cost: int
    value: float

    def row(self) -> dict:
        return dict(
            segment=self.segment, pairs=self.blocks * BATCH, days=self.days, looks=self.looks
        )


def power(mean: float, sigma: float, pairs: int, cutoff: float) -> tuple[float, float]:
    """Chance of positive release and chance of continuation after one block."""
    shift = mean * math.sqrt(pairs / 2) / sigma
    success = NORMAL.cdf(shift - cutoff)
    harm = NORMAL.cdf(-shift - cutoff)
    return success, max(0.0, 1 - success - harm)


def candidates(data: dict, cfg: dict, g: int) -> list[Plan]:
    """Reserve full cost even if the second enrollment block is rarely needed."""
    p = settings(cfg)
    delta = data["effect"][g]
    sd = data["sd"][g]
    people = data["traffic"][g]
    out = [Plan(g, 0, 0, 0, 0, 0.0)]
    if not data["capacity"][g]:
        return out
    for blocks in range(1, MAX_BLOCKS + 1):
        for looks in (1, 2):
            if blocks % looks:
                continue
            n = blocks * BATCH // looks
            days = math.ceil(n / data["capacity"][g])
            cost = data["unit_cost"][g] * n + data["day_cost"][g] * days
            if looks * days > p["max_days"] or looks * cost > p["budget_k"]:
                continue
            threshold = NORMAL.inv_cdf(1 - p["alpha"] / (STRATA * looks))
            success, more = power(delta, sd, n, threshold)
            value = n * delta - cost + success * (HORIZON - days) * people * delta
            if looks == 2:
                # The second independent block is tested on its own. The first
                # block contributes to revenue but is not tested a second time.
                value += more * (n * delta - cost + success * (HORIZON - 2 * days) * people * delta)
            out.append(Plan(g, blocks, looks, looks * days, looks * cost, value))
    return out


def choices(data: dict, cfg: dict, adaptive: bool) -> list[list[Plan]]:
    return [
        [item for item in candidates(data, cfg, g) if item.looks in (0, 2 if adaptive else 1)]
        for g in range(STRATA)
    ]


def allocate(data: dict, cfg: dict, *, adaptive=False, neyman=False) -> list[Plan]:
    """Fair rounds or a cost-adjusted Neyman heuristic, respecting actual day costs."""
    menus = choices(data, cfg, adaptive)
    weights = np.ones(STRATA)
    if neyman:
        average_pair_cost = np.array(data["unit_cost"]) + np.array(data["day_cost"]) / np.maximum(
            1, data["capacity"]
        )
        weights = np.array(data["traffic"]) * np.array(data["sd"]) / np.sqrt(average_pair_cost)
    index = [0] * STRATA
    remaining = settings(cfg)["budget_k"]
    while True:
        options = []
        for g, group in enumerate(menus):
            i = index[g]
            if i + 1 < len(group):
                extra = group[i + 1].cost - group[i].cost
                if extra <= remaining:
                    options.append((weights[g] / (i + 1), -g, extra))
        if not options:
            break
        _, neg, price = max(options)
        remaining -= price
        index[-neg] += 1
    return [menus[g][i] for g, i in enumerate(index)]
