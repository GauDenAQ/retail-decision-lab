"""Annual, mutually exclusive multinomial choice model. Money in thousand VND.

The ex ante model uses only known attributes. Scenario multipliers may be
supplied by the evaluator after decisions have been persisted and checked.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import product

import numpy as np

CONTROLS = {
    "elasticity": ["Độ nhạy với phí (hệ số)", 1.0, 0.0, 3.0, 0.1],
    "waiver_scale": ["Ngưỡng miễn phí (hệ số)", 1.0, 0.0, 3.0, 0.1],
    "usage": ["Mức dùng quyền lợi (hệ số)", 1.0, 0.0, 2.0, 0.1],
    "fee_scale": ["Mức phí niêm yết (hệ số)", 1.0, 0.25, 3.0, 0.05],
    "max_tiers": ["Số bậc tối đa", 3, 2, 3, 1],
    "overhead": ["Vận hành mỗi gói (nghìn đồng/hồ sơ/tháng)", 0.85, 0.0, 5.0, 0.05],
}

# Month 1 corresponds to October. The weights average to one over 12 months.
SEASON = (1.0, 1.0, 1.12, 1.24, 1.13, 0.94, 0.88, 0.91, 0.96, 0.9, 0.94, 0.98)
PRICES = ((15, 25, 39), (49, 65, 79), (95, 119, 149))
WAIVERS = ((15_000, 30_000), (45_000, 70_000), (85_000, 120_000))
COSTS = (10.0, 25.0, 48.0)
NAMES = ("Giao dịch", "Tiện ích", "Toàn diện")
FEATURES = ("id", "segment", "income", "balance", "spend", "activity", "digital")


def settings(cfg: dict) -> dict:
    pars = {}
    for key, (_, default, lo, hi, _) in CONTROLS.items():
        x = cfg.get(key, default)
        if type(x) not in (int, float) or not math.isfinite(x) or not lo <= x <= hi:
            raise ValueError(f"Invalid P02 parameter: {key}")
        if key == "max_tiers":
            if int(x) != x:
                raise ValueError("max_tiers must be 2 or 3")
            x = int(x)
        pars[key] = x
    return pars


def features(table: dict, cfg: dict) -> dict:
    """Validate and select a fixed feature whitelist, then stabilize row order."""
    if not set(FEATURES) <= table.keys():
        raise ValueError("Missing P02 feature")
    x = {key: np.asarray(table[key]) for key in FEATURES}
    n = x["id"].size
    if n != cfg.get("n", n):
        raise ValueError("P02 population mismatch")
    for key, a in x.items():
        if a.shape != (n,) or a.dtype.kind not in "iuf" or not np.isfinite(a).all():
            raise ValueError(f"Invalid P02 column: {key}")
        if n and key in ("id", "segment") and a.dtype.kind not in "iu":
            raise ValueError(f"Expected integer {key}")
        if (a < 0).any() or (key in ("activity", "digital") and (a > 1).any()):
            raise ValueError(f"Invalid P02 domain: {key}")
    order = np.argsort(x["id"])
    if not np.array_equal(x["id"][order], np.arange(n)) or (x["segment"] > 2).any():
        raise ValueError("Expected unique customer ids and segments 0 to 2")
    return {k: a[order].astype(int if k in ("id", "segment") else float) for k, a in x.items()}


def catalog(cfg: dict) -> list[list[dict]]:
    p = settings(cfg)
    return [
        [
            dict(
                tier=k + 1,
                fee=fee * p["fee_scale"],
                waiver=threshold * p["waiver_scale"],
                benefit=b,
            )
            for fee, threshold, b in product(PRICES[k], WAIVERS[k], (1, 2))
        ]
        for k in range(p["max_tiers"])
    ]


@dataclass(frozen=True)
class Offer:
    row: dict
    weight: np.ndarray
    profit: np.ndarray
    waived: np.ndarray
    reward: np.ndarray
    stimulated: np.ndarray
    fee: np.ndarray


class Market:
    """Choice weights and conditional cash flows. No solver or optimization logic."""

    def __init__(self, table: dict, cfg: dict, *, demand=1.0, sensitivity=1.0):
        x = features(table, cfg)
        self.p = settings(cfg)
        self.id = x["id"]
        self.n = len(self.id)
        self.balance = x["balance"]
        self.active = x["activity"]
        self.digital = x["digital"]
        self.segment = x["segment"]
        self.demand = demand
        self.price_penalty = 0.063 - 0.017 * self.segment - 0.004 * self.digital
        self.price_penalty *= self.p["elasticity"] * sensitivity
        # Existing plan, unbundled transactions and exit. No reward in these states.
        self.outside = np.array(
            [
                np.exp(0.20 + self.active - 0.20 * self.digital),
                np.exp(0.05 + 0.50 * self.digital),
                np.ones(self.n),
            ]
        )
        self.z0 = self.outside.sum(axis=0)
        base = 0.0015 * x["spend"]
        self.g0 = 12 * (self.outside[0] * (base + 5.0) + self.outside[1] * (0.8 * base + 1.0))
        self.old = self.g0 / self.z0
        self.annual_base = 12 * base
        self.rollout = 12 * self.p["overhead"]
        # Average actual use is capped at once per month. Do not cap the mean
        # instead, as that would suppress seasonal saturation.
        propensity = self.p["usage"] * demand * (0.08 + 0.42 * self.active + 0.28 * self.digital)
        month_use = np.clip(np.multiply.outer(np.asarray(SEASON), propensity), 0, 1)
        self.redemptions = month_use.sum(axis=0)
        self.eligible_spend = (month_use * np.array(SEASON)[:, None]).sum(axis=0) * x["spend"]
        self.affinity = (
            0.48 * self.digital + 0.30 * self.active + 0.30 * np.log1p(x["income"] / 16000.0)
        )

    def offer(self, row: dict) -> Offer:
        k = row["tier"] - 1
        extra = row["benefit"] - 1
        waived = self.balance >= row["waiver"]
        paid = row["fee"] * (~waived)
        cost = self.redemptions * COSTS[k] * (1 + 0.50 * extra)
        # Extra usage is rewarded through its contribution margin, not gross spend.
        incremental = self.eligible_spend * (0.05 + 0.025 * k + 0.025 * extra)
        profit = self.annual_base + 0.009 * incremental + 12 * (paid - 2.0 - k) - cost
        appeal = (0.36 + 0.29 * k + 0.34 * extra) * self.redemptions / 6
        fit = -0.68 * np.abs(self.segment - k)
        utility = self.affinity + fit + appeal + np.log(self.demand) - paid * self.price_penalty
        return Offer(row, np.exp(utility), profit, waived, cost, incremental, 12 * paid)

    def individual(self, proposals: list[Offer]) -> tuple[np.ndarray, np.ndarray]:
        z, gain = self.z0.copy(), self.g0.copy()
        for item in proposals:
            z += item.weight
            gain += item.weight * item.profit
        return gain / z - self.old - len(proposals) * self.rollout, z

    def forecast(self, rows: list[dict]) -> float:
        return float(self.individual([self.offer(row) for row in rows])[0].sum())
