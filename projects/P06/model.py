"""Cashback mechanics. All amounts use integer VND internally, kVND in results."""

from __future__ import annotations

import math
from itertools import product

import numpy as np

from retail_lab.world import canonical

TITLE = "Thiết kế chương trình hoàn tiền thẻ"
UNIT = "nghìn đồng / kỳ"
KPI = "Lợi nhuận tăng thêm sau hoàn tiền"
CONTROLS = {
    "fund_per_card": ["Quỹ mỗi thẻ (nghìn đồng)", 35, 0, 100, 5],
    "margin_bp": ["Biên thuần giao dịch (điểm cơ bản)", 180, 0, 400, 10],
    "conversion_scale": ["Hệ số chuyển chi tiêu", 1.0, 0, 2, 0.1],
    "refund_bp": ["Tỷ lệ hoàn trả hàng (điểm cơ bản)", 250, 0, 10000, 50],
}
DEFAULTS = {
    "pull_permille": 90,
    "threshold_step_k": 1000,
    "rate_step_bp": 25,
    "cap_step_k": 5,
    "flat_bp": 100,
    "flat_cap_k": 35,
}
SIZES = {"tiny": 4, "smoke": 80, "small": 1000, "standard": 7500, "stress": 30000}


def _integer(x, minimum: int, maximum: int = 1_000_000) -> int:
    if isinstance(x, bool) or not math.isfinite(x) or int(x) != x or not minimum <= x <= maximum:
        raise ValueError("Invalid integer amounts or rate")
    return int(x)


def cashback_vnd(gross: int, refund: int, threshold: int, rate_bp: int, cap: int) -> int:
    """Settle a statement after refunds. Negative eligible spend becomes zero."""
    for x in (gross, refund, threshold, cap):
        _integer(x, 0, 10**14)
    _integer(rate_bp, 0, 10000)
    net = max(int(gross) - int(refund), 0)
    return min(int(cap), net * int(rate_bp) // 10000) if net >= threshold else 0


def generate(world: dict, cfg: dict) -> dict:
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    w = canonical(world)
    n = len(w["id"])
    scale = c["conversion_scale"]
    if not math.isfinite(scale) or not 0 <= scale <= 5 or np.any(w["spend"] > 10**8):
        raise ValueError("Invalid spending or elasticity")
    # The existing card and outside wallet add to observed total spending.
    spend = np.rint(w["spend"] * 1000).astype(np.int64)
    base = np.rint(spend * (0.10 + 0.42 * w["activity"])).astype(np.int64)
    interest = np.rint((350 + 950 * w["digital"]) * scale).astype(np.int64)
    thresholds = [j * 1000 * _integer(c["threshold_step_k"], 1) for j in (0, 1, 2, 3, 5, 8)]
    rates = [j * _integer(c["rate_step_bp"], 1, 1250) for j in (1, 2, 4, 6, 8)]
    caps = [j * 1000 * _integer(c["cap_step_k"], 1) for j in (3, 5, 7, 12)]
    flat = dict(
        threshold=0,
        rate_bp=_integer(c["flat_bp"], 1, 10000),
        cap=1000 * _integer(c["flat_cap_k"], 1, 200),
    )
    return dict(
        id=w["id"],
        base=base,
        wallet=spend - base,
        interest=interest,
        refund_bp=_integer(c["refund_bp"], 0, 10000),
        margin_bp=_integer(c["margin_bp"], 0, 10000),
        pull=_integer(c["pull_permille"], 0, 1000),
        thresholds=thresholds,
        rates=rates,
        caps=caps,
        flat=flat,
        budget=n * 1000 * _integer(c["fund_per_card"], 0),
    )


def _settle(data: dict, policy: dict | None, truth: dict | None = None) -> dict:
    """A bounded, discrete response proxy, not an empirically fitted elasticity."""
    base, wallet, interest = (
        np.asarray(data[k], dtype=np.int64) for k in ("base", "wallet", "interest")
    )
    n = len(base)
    if truth is not None:
        demand = np.asarray(truth["demand"])
        base = np.rint(base * demand).astype(np.int64)
        wallet = np.rint(wallet * demand).astype(np.int64)
        interest = np.rint(interest * np.asarray(truth["sensitivity"])).astype(np.int64)
    refund = data["refund_bp"]
    natural = base - base * refund // 10000
    if policy is None:
        return dict(
            net_vnd=0,
            returned_vnd=0,
            reserved_vnd=0,
            base_vnd=int(natural.sum()),
            stimulated_vnd=0,
            pulled_vnd=0,
            at_cap=0,
            paid=0,
        )
    threshold, rate, cap = (policy[key] for key in ("threshold", "rate_bp", "cap"))
    effective = np.minimum(rate, cap * 10000 // np.maximum(base, max(1, threshold)))
    activation = np.minimum(900, interest * effective // (effective + 100))
    reachable = (
        np.minimum(1000, (base + wallet // 2) * 1000 // threshold)
        if threshold
        else np.full(n, 1000, dtype=np.int64)
    )
    potential = wallet * activation // 1000 * reachable // 1000
    # No simulated wallet transfer once the card already earns the maximum bonus.
    ceiling = max(threshold, (cap * 10000 + rate - 1) // rate)
    gross = base + np.minimum(potential, np.maximum(0, ceiling - base))
    settled = gross - gross * refund // 10000
    gap = np.maximum(0, threshold - settled)
    # Pull-forward is a timing effect only, never recorded as new spending.
    pulled = np.where(
        (gap * 1000 <= threshold * data["pull"]) & (potential > 0) & (gap <= wallet), gap, 0
    )
    qualifies = settled + pulled >= threshold
    induced = np.where(qualifies, settled - natural, 0)
    amount = natural + induced + pulled
    reward = np.where(amount >= threshold, np.minimum(cap, amount * rate // 10000), 0)
    earned = induced * data["margin_bp"] // 10000
    return dict(
        net_vnd=int((earned - reward).sum()),
        returned_vnd=int(reward.sum()),
        reserved_vnd=cap * n,
        base_vnd=int(natural.sum()),
        stimulated_vnd=int(induced.sum()),
        pulled_vnd=int(pulled.sum()),
        at_cap=int(np.sum(reward == cap)),
        paid=int(np.sum(reward > 0)),
    )


def _emit(data: dict, policy: dict | None, method: str, exact=False, checked=None) -> dict:
    ledger = _settle(data, policy)
    value = ledger["net_vnd"] / 1000
    return dict(
        rows=[] if policy is None else [policy],
        objective=value,
        method=method,
        status="OPTIMAL" if exact else "FEASIBLE",
        bound=value if exact else None,
        gap=0.0 if exact else None,
        ledger=ledger,
        checked=checked,
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Uniform cashback, trimming the cap to the available per-card reserve."""
    n = len(data["id"])
    if not n or data["budget"] == 0:
        return _emit(data, None, "flat")
    policy = dict(data["flat"], cap=min(data["flat"]["cap"], data["budget"] // n))
    return _emit(data, policy, "flat")


def policies(data: dict) -> list[dict]:
    """Include the feasible benchmark, even when its cap is outside the menu."""
    n = len(data["id"])
    if not n or data["budget"] == 0:
        return []
    flat = data["flat"]
    menu = {
        (t, r, c)
        for t, r, c in product(data["thresholds"], data["rates"], data["caps"])
        if c * n <= data["budget"]
    }
    # Retain every smaller approved flat cap as the budget expands.
    limit = min(flat["cap"], data["budget"] // n)
    menu.update((0, flat["rate_bp"], cap) for cap in range(1000, limit + 1, 1000))
    return [dict(threshold=t, rate_bp=r, cap=c) for t, r, c in sorted(menu)]


def solve(data: dict, cfg: dict) -> dict:
    """Exact over the declared finite menu, including a no-program alternative."""
    return _best(data, policies(data), "grid")


def best_flat(data: dict, cfg: dict) -> dict:
    """Strong comparator. Tune the flat rate and cap; no threshold allowed."""
    return _best(data, [r for r in policies(data) if not r["threshold"]], "flat_grid")


EXTRA = {"best_flat": best_flat}


def _best(data: dict, choices: list[dict], name: str) -> dict:
    best, best_key = None, (0, 0, 0, 0)
    for row in choices:
        ledger = _settle(data, row)
        key = (ledger["net_vnd"], -row["cap"], -row["threshold"], -row["rate_bp"])
        if key > best_key:
            best, best_key = row, key
    return _emit(data, best, name, exact=True, checked=len(choices) + 1)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    row = decision["rows"][0] if decision["rows"] else None
    result = _settle(data, row, truth)
    estimate = decision["ledger"]["returned_vnd"]
    return dict(
        kpi=result["net_vnd"] / 1000,
        actual_cost_k=result["returned_vnd"] / 1000,
        forecast_cost_k=estimate / 1000,
        commitment_k=result["reserved_vnd"] / 1000,
        all_cap_slack_k=(data["budget"] - result["reserved_vnd"]) / 1000,
        overspend_if_only_expected_k=max(0, result["returned_vnd"] - estimate) / 1000,
        over_budget=bool(result["returned_vnd"] > data["budget"]),
        base_k=result["base_vnd"] / 1000,
        stimulated_k=result["stimulated_vnd"] / 1000,
        timing_shift_k=result["pulled_vnd"] / 1000,
        at_cap=result["at_cap"],
        paid=result["paid"],
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    rows = decision["rows"]
    if rows:
        row = rows[0]
        selected = (
            f"Ngưỡng {row['threshold']:,} đồng, hoàn {row['rate_bp'] / 100:g}%, "
            f"trần {row['cap']:,} đồng. Nghĩa vụ tối đa {decision['ledger']['reserved_vnd']:,} đồng."
        )
    else:
        selected = "Không mở chương trình, giá trị tăng thêm bằng 0."
    other = next((c for c in data["caps"] if c * len(data["id"]) > data["budget"]), None)
    if other:
        rejected = f"Trần {other:,} đồng đòi {other * len(data['id']):,} đồng, vượt quỹ {data['budget']:,}."
    else:
        candidate = next((q for q in policies(data) if q not in rows), None)
        rejected = (
            f"Ngưỡng {candidate['threshold']:,}, trần {candidate['cap']:,} đồng, "
            f"hoàn {candidate['rate_bp'] / 100:g}% cho dự báo "
            f"{_settle(data, candidate)['net_vnd']:,} đồng."
            if candidate
            else "Không có lựa chọn thay thế trong lưới."
        )
    return dict(selected=selected, rejected=rejected)
