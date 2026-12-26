"""Merchant adoption: multiple-choice knapsack with a certified memory fallback."""

from __future__ import annotations

import math

import numpy as np

from retail_lab.world import canonical

from .flows import OFFERS, PERIODS, UNITS, economics

TITLE = "Dịch vụ thanh toán cho hộ kinh doanh"
UNIT = "nghìn đồng/90 ngày"
KPI = "Lãi từ thanh toán và số dư tăng thêm"
CONTROLS = {
    "budget_per_household": ["Quỹ (nghìn đồng/hộ)", 15.0, 0.0, 150.0, 1.0],
    "unit_k": ["Chi phí QR/15 ngày (nghìn đồng)", 15, 1, 100, 1],
    "internal_scale": ["Hệ số dịch chuyển nội bộ", 1.0, 0.0, 8.0, 0.1],
    "persistence": ["Mức duy trì sau hỗ trợ", 1.0, 0.0, 2.0, 0.1],
    "season": ["Hệ số mùa vụ", 1.0, 0.0, 2.0, 0.1],
    "take_rate": ["Lãi thanh toán (điểm cơ bản)", 15.0, 0.0, 50.0, 1.0],
    "funding_rate": ["Giá trị vốn (%/năm)", 4.0, 0.0, 15.0, 0.25],
}
DEFAULTS = {"dp_cells": 40_000_000}


def settings(cfg: dict) -> dict:
    p = {}
    for k, (_, default, low, high, _) in CONTROLS.items():
        x = cfg.get(k, default)
        if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
            raise ValueError(k)
        p[k] = x
    cells = cfg.get("dp_cells", DEFAULTS["dp_cells"])
    if int(p["unit_k"]) != p["unit_k"] or type(cells) != int or not 0 <= cells <= 60_000_000:
        raise ValueError("P11 integer support unit or DP bound")
    p["unit_k"] = int(p["unit_k"])
    p["dp_cells"] = cells
    return p


def generate(world: dict, cfg: dict) -> dict:
    settings(cfg)
    w = canonical(world)
    if len(w["id"]) != cfg.get("n", len(w["id"])):
        raise ValueError("P11 population mismatch")
    # The common export assigns household i // 2. Its first member represents it.
    x = {
        k: w[k][::2].copy()
        for k in ("region", "segment", "digital", "activity", "recent", "consent")
    }
    x["household"] = w["id"][::2] // 2
    x["turnover"] = (5 * w["income"][::2] + 3 * w["spend"][::2]) / 30
    x["internal"] = 0.12 + 0.5 * x["activity"] + 0.08 * x["segment"]
    return x


def _problem(data: dict, cfg: dict) -> tuple:
    p = settings(cfg)
    n = len(data["household"])
    eligible = np.asarray(data["consent"], dtype=bool) & (np.asarray(data["recent"]) < 2)
    values = economics(data, p)["profit"]
    capacity = math.floor(n * p["budget_per_household"] + 1.0e-9) // p["unit_k"]
    return eligible, values, capacity, p


def _result(
    choice: dict[int, int], values: np.ndarray, unit: int, method: str, *, exact=False, bound=None
) -> dict:
    rows = [
        dict(household=int(i), package=OFFERS[j][0], days=OFFERS[j][1])
        for i, j in sorted(choice.items())
    ]
    objective = math.fsum(values[i, j] for i, j in choice.items())
    spent = int(sum(int(UNITS[j]) for j in choice.values()) * unit)
    if exact:
        bound = objective
    gap = (
        max(0.0, bound - objective) / abs(objective)
        if bound is not None and objective > 0
        else None
    )
    return dict(
        rows=rows,
        status="OPTIMAL" if exact else "FEASIBLE",
        method=method,
        spent=spent,
        objective=objective,
        bound=bound,
        gap=0.0 if exact else gap,
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Uniform 15-day QR offer, limited by the common budget."""
    allowed, values, capacity, p = _problem(data, cfg)
    choice = {int(i): 0 for i in np.flatnonzero(allowed)[:capacity]}
    return _result(choice, values, p["unit_k"], "uniform")


def _by_ratio(values: np.ndarray, allowed: np.ndarray, capacity: int) -> dict:
    indices = np.flatnonzero(allowed)
    scores = (values[indices] / UNITS).ravel()
    order = np.argsort(-scores, kind="stable")
    choice = {}
    for pos in order:
        if scores[pos] <= 0 or not capacity:
            break
        i, j = divmod(int(pos), 6)
        h = int(indices[i])
        if h not in choice and UNITS[j] <= capacity:
            choice[h] = j
            capacity -= int(UNITS[j])
    return choice


def greedy(data: dict, cfg: dict) -> dict:
    allowed, values, capacity, p = _problem(data, cfg)
    return _result(_by_ratio(values, allowed, capacity), values, p["unit_k"], "ratio")


EXTRA = {"greedy": greedy}


def _dual(values: np.ndarray, allowed: np.ndarray, capacity: int) -> tuple[dict, float]:
    """Upper bound from relaxing only the total cost. Keep feasible incumbents."""
    best = _by_ratio(values, allowed, capacity)
    lower = math.fsum(values[i, j] for i, j in best.items())
    ids = np.flatnonzero(allowed)
    v = values[ids]
    lo, hi = 0.0, float(np.max(v / UNITS))
    upper = float("inf")
    for _ in range(25):
        price = 0.5 * (lo + hi)
        adjusted = v - price * UNITS
        j = np.argmax(adjusted, axis=1)
        maxima = adjusted[np.arange(len(v)), j]
        selected = maxima > 0
        upper = min(upper, price * capacity + float(maxima[selected].sum()))
        if UNITS[j[selected]].sum() <= capacity:
            hi = price
            score = float(v[selected, j[selected]].sum())
            if score > lower:
                best = dict(zip(ids[selected].tolist(), j[selected].tolist()))
                lower = score
        else:
            lo = price
    return best, max(lower, upper)


def solve(data: dict, cfg: dict) -> dict:
    """Exact vectorized dynamic program until its chosen-cell memory limit."""
    allowed, values, capacity, p = _problem(data, cfg)
    allowed &= np.max(values, axis=1) > 0
    ids = np.flatnonzero(allowed)
    if not capacity or not len(ids):
        return _result({}, values, p["unit_k"], "empty", exact=True)
    top = np.argmax(values[ids], axis=1)
    if UNITS[top].sum() <= capacity:
        return _result(
            dict(zip(ids.tolist(), top.tolist())), values, p["unit_k"], "unconstrained", exact=True
        )
    if len(ids) * (capacity + 1) > p["dp_cells"]:
        choice, bound = _dual(values, allowed, capacity)
        return _result(choice, values, p["unit_k"], "dual", bound=bound)
    trace = np.full((len(ids), capacity + 1), -1, dtype=np.int8)
    old = np.zeros(capacity + 1)
    for step, i in enumerate(ids):
        current = old.copy()
        for j, c in enumerate(UNITS):
            if c > capacity or values[i, j] <= 0:
                continue
            candidate = old[:-c] + values[i, j]
            improve = candidate > current[c:]
            np.copyto(current[c:], candidate, where=improve)
            trace[step, c:][improve] = j
        old = current
    budget = capacity
    choice = {}
    for step in range(len(ids) - 1, -1, -1):
        j = int(trace[step, budget])
        if j != -1:
            choice[int(ids[step])] = j
            budget -= int(UNITS[j])
    return _result(choice, values, p["unit_k"], "dynamic", exact=True)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    flows = economics(data, settings(cfg), truth)
    rows = decision["rows"]
    ids = np.array([r["household"] for r in rows], dtype=int)
    j = np.array([OFFERS.index((r["package"], r["days"])) for r in rows], dtype=int)
    draw = np.asarray(truth["u"])[2 * ids]
    base = flows["p0"][ids]
    live = draw < base + flows["lift"][ids, j]
    after = draw < base + flows["sustained_lift"][ids, j]
    incremental = int((live & (draw >= base)).sum())
    sustained = int((after & (draw >= base)).sum())
    gross = float(flows["gross_days"][ids, j].sum() / PERIODS)
    net = float(flows["balance_days"][ids, j].sum() / PERIODS)
    return dict(
        kpi=float(flows["profit"][ids, j].sum()),
        households=len(data["household"]),
        committed_k=decision["spent"],
        selected=len(rows),
        active=int(live.sum()),
        new_active=incremental,
        new_active_day90=sustained,
        active_day90=int(after.sum()),
        cost_per_active_k=decision["spent"] / int(live.sum()) if live.any() else None,
        cost_per_new_active_k=decision["spent"] / incremental if incremental else None,
        retained_fraction=sustained / incremental if incremental else None,
        avg_daily_gross_k=gross,
        avg_daily_net_k=net,
        avg_daily_internal_k=gross - net,
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    eligible, v, cap, p = _problem(data, cfg)
    offered = {row["household"]: row for row in decision["rows"]}
    chosen = "Không phân bổ gói nào."
    if offered:
        i = next(iter(offered))
        r = offered[i]
        j = OFFERS.index((r["package"], r["days"]))
        chosen = (
            f"Hộ {i}, gói {r['package']}, {r['days']} ngày. Cam kết "
            f"{UNITS[j] * p['unit_k']} nghìn, lãi dự báo {v[i, j]:.2f} nghìn."
        )
    rejected = "Mọi hộ đều được chọn."
    for i, ok in enumerate(eligible):
        if i not in offered:
            reason = (
                "chưa đủ điều kiện liên hệ"
                if not ok
                else f"lãi tốt nhất {v[i].max():.2f} nghìn, quỹ còn "
                f"{cap * p['unit_k'] - decision['spent']} nghìn sau phân bổ"
            )
            rejected = f"Hộ {i} không được cấp gói, {reason}."
            break
    return dict(selected=chosen, rejected=rejected)
