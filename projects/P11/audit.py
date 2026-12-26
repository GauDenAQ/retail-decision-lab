"""P11 reader. Direct closing-balance recurrence, independent of geometric kernel."""

from __future__ import annotations

import math
from functools import lru_cache


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


@lru_cache(maxsize=1024)
def day_totals(
    region: int, seg: int, kind: int, length: int, season: float, persistence: float
) -> tuple[float, float]:
    closing = total = sales = 0.0
    fixed = min(1.0, persistence * (0.22 + 0.115 * seg + (0.07 if kind == 2 else 0)))
    for day in range(1, 91):
        business = 1 + season * (
            0.16 * math.sin(math.pi * (day + 3 * region) / 15)
            + 0.09 * math.cos(2 * math.pi * (day + region) / 7)
            + (0.12 if day % 30 < 4 else 0.0)
        )
        lift = 1.0 if day <= length else fixed + (1 - fixed) * math.exp((length - day) / 18)
        flow = business * lift
        closing = closing * (0.66 + 0.05 * seg) + flow
        total += closing
        sales += flow
    return sales, total


def ledger(data: dict, i: int, kind: int, length: int, cfg: dict, truth=None) -> tuple:
    d, active, seg, region = (data[k][i] for k in ("digital", "activity", "segment", "region"))
    rate = 0.17 + 0.16 * d if kind == 1 else 0.19 + 0.28 * active + 0.12 * seg
    demand = float(truth["demand"][2 * i]) if truth is not None else 1.0
    movement = float(truth["sensitivity"][2 * i]) if truth is not None else 1.0
    transfer = min(1.0, data["internal"][i] * cfg.get("internal_scale", 1.0) * movement)
    flow = (
        (0.93 - 0.4 * d - 0.15 * active)
        * (1 - math.exp(-demand * rate * length / 15))
        * data["turnover"][i]
    )
    volume, total = day_totals(
        region, seg, kind, length, cfg.get("season", 1.0), cfg.get("persistence", 1.0)
    )
    volume *= flow * (1 - transfer)
    gross = total * flow
    net = gross * (1 - transfer)
    fee = volume / 10000 * cfg.get("take_rate", 15.0)
    funding = net / 365 * cfg.get("funding_rate", 4.0) / 100
    cost = kind * (length // 15) * cfg.get("unit_k", 15)
    return fee + funding - cost, cost, gross / 90, net / 90


def _check(data: dict, decision: dict, cfg: dict) -> list[str]:
    n = len(data["household"])
    unit = cfg.get("unit_k", 15)
    if not number(unit) or int(unit) != unit or not 1 <= unit <= 100:
        return ["unit cost"]
    for k, maximum in (
        ("budget_per_household", 150),
        ("season", 2),
        ("persistence", 2),
        ("take_rate", 50),
        ("funding_rate", 15),
        ("internal_scale", 8),
    ):
        if k in cfg and (not number(cfg[k]) or not 0 <= cfg[k] <= maximum):
            return ["configuration"]
    if ("n" in cfg and (cfg["n"] + 1) // 2 != n) or data["household"] != list(range(n)):
        return ["household key or count"]
    cols = ("region", "segment", "activity", "digital", "internal", "turnover", "recent", "consent")
    if any(len(data[k]) != n for k in cols):
        return ["profile shape"]
    for i in range(n):
        if type(data["household"][i]) != int or type(data["consent"][i]) != bool:
            return ["household or permission"]
        if any(
            type(data[k][i]) != int or not 0 <= data[k][i] <= hi
            for k, hi in (("region", 3), ("segment", 2), ("recent", 3))
        ):
            return ["profile category"]
        if any(
            not number(data[k][i]) or not 0 <= data[k][i] <= 1
            for k in ("digital", "activity", "internal")
        ):
            return ["profile fraction"]
        if not number(data["turnover"][i]) or data["turnover"][i] < 0:
            return ["negative sales"]
    seen, amounts, spent = set(), [], 0
    if not isinstance(decision["rows"], list):
        return ["rows"]
    for row in decision["rows"]:
        i, kind, length = row["household"], row["package"], row["days"]
        if type(i) != int or not (0 <= i < n) or i in seen:
            return ["duplicate or absent merchant"]
        if (
            type(kind) != int
            or kind not in (1, 2)
            or type(length) != int
            or length not in (15, 30, 45)
        ):
            return ["unknown plan"]
        if not data["consent"][i] or data["recent"][i] >= 2:
            return ["permission or frequency"]
        amount, expense, _, _ = ledger(data, i, kind, length, cfg)
        amounts.append(amount)
        spent += expense
        seen.add(i)
    available = math.floor(n * cfg.get("budget_per_household", 15.0) + 1e-9)
    if not number(decision["spent"]) or spent != decision["spent"] or spent > available:
        return ["support budget"]
    score = math.fsum(amounts)
    if not number(decision["objective"]) or not math.isclose(
        score, decision["objective"], abs_tol=1e-7
    ):
        return ["net contribution"]
    method, status = decision["method"], decision["status"]
    bound, gap = decision["bound"], decision["gap"]
    if method in ("dynamic", "unconstrained", "empty"):
        if (
            status != "OPTIMAL"
            or not number(gap)
            or gap != 0
            or not number(bound)
            or not math.isclose(bound, score, abs_tol=1e-7)
        ):
            return ["exact method metadata"]
    elif method == "dual":
        if (
            status != "FEASIBLE"
            or not number(bound)
            or score > bound + 1e-7
            or (
                score > 1e-8
                and (
                    not number(gap)
                    or gap < 0
                    or not math.isclose((bound - score) / score, gap, abs_tol=1e-7)
                )
            )
        ):
            return ["invalid dual bound or status"]
    elif (
        method not in ("uniform", "ratio")
        or status != "FEASIBLE"
        or bound is not None
        or gap is not None
    ):
        return ["unknown method or inconsistent status"]
    return []


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        return _check(data, decision, cfg)
    except (KeyError, IndexError, OverflowError, TypeError, ValueError, AttributeError) as exc:
        return [f"invalid P11 decision: {exc}"]
