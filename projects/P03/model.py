"""Group-level term and bonus choice under a fully funded cash envelope."""

from __future__ import annotations

import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .funding import candidates, evaluate, make_data, selected_clients

TITLE = "Tái tục tiền gửi đáo hạn"
UNIT = "nghìn đồng / toàn kỳ hạn"
KPI = "Giá trị vốn tăng thêm sau chi phí"
SIZES = {"tiny": 18, "smoke": 80, "small": 1000, "standard": 10000, "stress": 45000}
CONTROLS = {
    "budget_bp": ["Quỹ cam kết (điểm cơ bản trên tổng gốc đủ điều kiện)", 5.0, 0, 30, 0.5],
    "spread_bp": ["Biên vốn kỳ giữa (điểm cơ bản/năm)", 190.0, 0, 450, 10],
    "market_bp": ["Cú sốc lãi suất thị trường (điểm cơ bản)", 0.0, -150, 200, 10],
    "sensitivity": ["Hệ số nhạy với ưu đãi", 1.0, 0, 2, 0.1],
}
DEFAULTS = {
    "basis": 365,
    "short_months": 3,
    "middle_months": 6,
    "long_months": 12,
    "bonus_step_bp": 10,
    "curve_bp": 25.0,
    "shift": 0.21,
    "seconds": 2.0,
    "short_cap": 0.42,
    "middle_cap": 0.60,
    "long_cap": 0.4,
}


def generate(world: dict, cfg: dict) -> dict:
    params = {**DEFAULTS, **{k: row[1] for k, row in CONTROLS.items()}, **cfg}
    if not all(math.isfinite(params[k]) for k in ("spread_bp", "curve_bp", "market_bp")):
        raise ValueError("Interest curve must be finite")
    return make_data(world, params)


def _caps(data: dict) -> dict:
    return {q["months"]: q["cap"] for q in data["terms"]}


def _row(q: dict) -> dict:
    return {key: q[key] for key in ("group", "months", "bp")}


def _pack(data: dict, ordered: list[dict]) -> list[dict]:
    selected, seen = [], set()
    caps = _caps(data)
    for q in ordered:
        g, term = q["group"], q["months"]
        if q["value"] <= 0 or g in seen:
            continue
        reserve = math.fsum([s["reserve"] for s in selected] + [q["reserve"]])
        used = math.fsum(
            [s["principal"] for s in selected if s["months"] == term] + [q["principal"]]
        )
        if reserve <= data["budget"] and used <= caps[term]:
            selected.append(q)
            seen.add(g)
    return selected


def _emit(
    selected: list[dict], method: str, status: str = "FEASIBLE", bound: float | None = None, **extra
) -> dict:
    value = math.fsum(q["value"] for q in selected)
    if status == "OPTIMAL":
        bound = value
    if bound is not None:
        bound = max(value, float(bound))
    gap = None if bound is None else (bound - value) / max(abs(value), 1e-9)
    return dict(
        rows=sorted(map(_row, selected), key=lambda q: q["group"]),
        objective=value,
        status=status,
        method=method,
        bound=bound,
        gap=gap,
        **extra,
    )


def baseline(data: dict, cfg: dict) -> dict:
    """One uniform product, smallest bonus at the middle term. Stop at hard limits."""
    term, bp = data["terms"][1]["months"], data["levels"][0]
    rows = [q for q in data["choices"] if q["months"] == term and q["bp"] == bp]
    return _emit(_pack(data, rows), "uniform")


def large_balance(data: dict, cfg: dict) -> dict:
    rows = sorted(data["choices"], key=lambda q: (-q["principal"], q["group"], -q["value"]))
    return _emit(_pack(data, rows), "large_balance")


def _marginal(data: dict) -> list[dict]:
    rows = sorted(
        data["choices"],
        key=lambda q: (-q["value"] / max(q["reserve"], 1e-12), -q["value"], q["group"]),
    )
    return _pack(data, rows)


def marginal(data: dict, cfg: dict) -> dict:
    return _emit(_marginal(data), "marginal")


EXTRA = {"large_balance": large_balance, "marginal": marginal}


def solve(data: dict, cfg: dict) -> dict:
    """Zero or one priced term per group. Reserve the full principal against each cap."""
    seconds = float(cfg.get("seconds", DEFAULTS["seconds"]))
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Invalid time limit")
    caps = _caps(data)
    offers = [
        q
        for q in data["choices"]
        if q["value"] > 0 and q["reserve"] <= data["budget"] and q["principal"] <= caps[q["months"]]
    ]
    if not offers:
        return _emit([], "empty", "OPTIMAL")
    if not seconds:
        return _emit(_marginal(data), "marginal_timeout", "TIME_LIMIT_FEASIBLE")
    groups = sorted({q["group"] for q in offers})
    matrix = [[int(q["group"] == g) for q in offers] for g in groups]
    limits = [1] * len(groups)
    # Normalize active resource rows to keep currency units well scaled.
    matrix.append([q["reserve"] / data["budget"] for q in offers])
    limits.append(1)
    for months, cap in caps.items():
        if cap > 0:
            matrix.append([q["principal"] / cap if q["months"] == months else 0.0 for q in offers])
            limits.append(1)
    coeffs = np.array([q["value"] for q in offers])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        result = milp(
            -coeffs,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(matrix, -np.inf, limits),
            options={
                "threads": 1,
                "mip_rel_gap": 0.0,
                "time_limit": seconds,
                "mip_feasibility_tolerance": 1e-9,
                "primal_feasibility_tolerance": 1e-9,
            },
        )
    if result.status not in (0, 1):
        raise RuntimeError(f"HiGHS P03 {result.status}: {result.message}")
    if result.x is None:
        return _emit(_marginal(data), "marginal_timeout", "TIME_LIMIT_FEASIBLE")
    chosen = [q for q, x in zip(offers, result.x) if x > 0.5]
    checked = _pack(data, chosen)
    if len(checked) != len(chosen):
        return _emit(
            max((checked, _marginal(data)), key=lambda rows: math.fsum(q["value"] for q in rows)),
            "precision_repair",
        )
    status = "OPTIMAL" if result.status == 0 else "TIME_LIMIT_FEASIBLE"
    bound = (
        -result.mip_dual_bound
        if result.mip_dual_bound is not None and math.isfinite(result.mip_dual_bound)
        else None
    )
    if result.status == 1:
        chosen = max(
            (chosen, _marginal(data)), key=lambda rows: math.fsum(q["value"] for q in rows)
        )
    return _emit(
        chosen, "highs", status, bound, variables=len(offers), highs_status=int(result.status)
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    sample = next(selected_clients(data, decision), None)
    selected = "Giữ nguyên mọi sổ. Không trả thêm lãi."
    if sample is not None:
        q, row, f = sample
        selected = (
            f"Hồ sơ {q['id']} trong nhóm {q['group']}, cộng {row['bp']} điểm cơ bản "
            f"cho {row['months']} tháng ({f['days']} ngày). Sản phẩm giữ thêm {f['product']:.1f}, "
            f"toàn ngân hàng thêm {f['bank']:.1f}, lãi tăng {f['cost']:.2f} nghìn đồng."
        )
    rejected = "Không có phương án để xét."
    chosen = {row["group"]: row for row in decision["rows"]}
    for q in data["choices"]:
        if _row(q) == chosen.get(q["group"]):
            continue
        if q["value"] <= 0:
            reason = f"giá trị ròng {q['value']:.2f} nghìn đồng"
        elif q["group"] in chosen:
            reason = "nhóm đã nhận một phương án khác"
        elif q["principal"] > _caps(data)[q["months"]]:
            reason = "tổng gốc nhóm vượt nhu cầu tại kỳ hạn này"
        else:
            reason = (
                f"cần giữ {q['reserve']:.2f} nghìn đồng trên quỹ {data['budget']:.2f}, "
                f"giá trị dự báo {q['value']:.2f}"
            )
        rejected = f"Nhóm {q['group']}, {q['months']} tháng, +{q['bp']} điểm cơ bản không chọn vì {reason}."
        break
    return {"selected": selected, "rejected": rejected}
