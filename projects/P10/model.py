"""Retention policies learned from past randomized interventions."""

from __future__ import annotations

import math
from time import perf_counter

import numpy as np
from scipy.special import expit

from retail_lab.world import canonical

from .learning import calibration, design, potential, randomized_history, train

TITLE = "Giữ chân khách giảm hoạt động"
UNIT = "nghìn đồng/90 ngày"
KPI = "Lãi tăng thêm do duy trì hoạt động"
CONTROLS = {
    "budget_per_profile": ["Quỹ (nghìn đồng/hồ sơ)", 0.65, 0.0, 10.0, 0.05],
    "unit_cost": ["Phí mỗi lần (nghìn đồng)", 5, 1, 50, 1],
    "min_decline": ["Mức giảm tối thiểu", 0.08, 0.0, 0.6, 0.01],
    "effect": ["Độ mạnh tác động", 1.0, 0.0, 2.0, 0.1],
    "shock": ["Thay đổi sau ngày chốt (log-odds)", 0.0, -2.0, 2.0, 0.1],
    "history_size": ["Số hồ sơ thử trước đây", 7200, 360, 30000, 120],
}
DAYS = (0, 1, 7)


def settings(cfg: dict) -> dict:
    out = {}
    for key, (_, default, lo, hi, _) in CONTROLS.items():
        v = cfg.get(key, default)
        if type(v) not in (int, float) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"Invalid P10 {key}")
        if type(default) == int:
            if int(v) != v:
                raise ValueError(key)
            v = int(v)
        out[key] = v
    return out


def generate(world: dict, cfg: dict) -> dict:
    return generate_timed(world, cfg, {})


def generate_timed(world: dict, cfg: dict, timing: dict) -> dict:
    p = settings(cfg)
    w = canonical(world)
    n = len(w["id"])
    if n != cfg.get("n", n):
        raise ValueError("Population mismatch")
    # Trial cohorts are disjoint from one another and the current population.
    # This stream creates only historical outcomes and decision-time features.
    rng = w["rng"]
    previous = np.clip(w["activity"] + rng.normal(0.16, 0.19, n), 0, 1)
    hist = randomized_history(rng, p["history_size"], p["effect"])
    start = perf_counter()
    fit = train(hist)
    timing["train"] = perf_counter() - start
    start = perf_counter()
    x = design(w["activity"], w["digital"], previous - w["activity"], w["recent"], w["segment"])
    prediction = expit(x @ fit["weights"].T)
    timing["inference"] = perf_counter() - start
    return dict(
        id=w["id"],
        consent=w["consent"],
        recent=w["recent"],
        activity=w["activity"],
        previous=previous,
        digital=w["digital"],
        segment=w["segment"],
        spend=w["spend"],
        prediction=prediction,
        fitted=fit,
    )


def _inputs(data: dict, cfg: dict) -> tuple:
    p = settings(cfg)
    n = len(data["id"])
    pred = np.asarray(data["prediction"], dtype=float).reshape(n, 3)
    eligible = (
        np.asarray(data["consent"], dtype=bool)
        & (np.asarray(data["recent"]) < 2)
        & (np.asarray(data["activity"]) <= 0.65)
        & ((np.asarray(data["previous"]) - np.asarray(data["activity"])) >= p["min_decline"])
    )
    gain = 70 + np.minimum(200.0, np.asarray(data["spend"]) * 0.009)
    value = gain[:, None] * (pred[:, 1:] - pred[:, :1]) - p["unit_cost"]
    cap = math.floor(n * p["budget_per_profile"] + 1e-9) // p["unit_cost"]
    return pred, eligible, value, cap


def _plan(data: dict, cfg: dict, policy: str) -> dict:
    pred, eligible, value, cap = _inputs(data, cfg)
    n = len(pred)
    if policy == "risk":
        # Same historical default treatment for everyone, then descending churn risk.
        arm = np.full(n, 1 + int(np.argmax(data["fitted"]["means"][1:])), dtype=int)
    else:
        arm = 1 + np.argmax(value, axis=1)
    score = value[np.arange(n), arm - 1]
    if policy in ("risk", "safe_risk"):
        priority = 1 - pred[:, 0]
    elif policy == "response":
        priority = pred[np.arange(n), arm]
    else:
        priority = score
    if policy in ("safe_risk", "incremental"):
        eligible &= score > 0
    indices = np.flatnonzero(eligible)
    chosen = indices[np.argsort(-priority[indices], kind="stable")[:cap]]
    objective = float(score[chosen].sum())
    rows = [dict(id=int(i), arm=int(arm[i]), day=DAYS[arm[i]]) for i in chosen]
    exact = policy == "incremental"
    return dict(
        rows=rows,
        objective=objective,
        status="OPTIMAL" if exact else "FEASIBLE",
        gap=0.0 if exact else None,
        bound=objective if exact else None,
        spent=len(rows) * settings(cfg)["unit_cost"],
    )


def baseline(data: dict, cfg: dict) -> dict:
    return _plan(data, cfg, "risk")


def safe_risk(data: dict, cfg: dict) -> dict:
    """Strong comparator. Exclude predicted losses, personalize arm, rank by risk."""
    return _plan(data, cfg, "safe_risk")


def response(data: dict, cfg: dict) -> dict:
    return _plan(data, cfg, "response")


def solve(data: dict, cfg: dict) -> dict:
    """One equal-cost item per profile. Select the top positive predicted margins."""
    return _plan(data, cfg, "incremental")


EXTRA = {"response": response, "safe_risk": safe_risk}


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    p = settings(cfg)
    n = len(data["id"])
    pred, eligible, _, _ = _inputs(data, cfg)
    level = np.asarray(data["activity"])
    x = design(
        level,
        np.asarray(data["digital"]),
        np.asarray(data["previous"]) - level,
        np.asarray(data["recent"]),
        np.asarray(data["segment"]),
    )
    # Only the scorer sees the potential outcomes and future regime change.
    actual = potential(x, p["effect"], demand=truth["demand"], shock=p["shock"])
    ids = np.array([row["id"] for row in decision["rows"]], dtype=int)
    arms = np.array([row["arm"] for row in decision["rows"]], dtype=int)
    lift = actual[ids, arms] - actual[ids, 0]
    margin = 70 + np.minimum(200.0, np.asarray(data["spend"])[ids] * 0.009)
    cost = p["unit_cost"] * len(ids)
    u = np.asarray(truth["u"])[ids]
    observed_with = u < actual[ids, arms]
    observed_without = u < actual[ids, 0]
    # A separate virtual, uniformly randomized holdout over eligible identities
    # provides *observed* outcomes for calibration, independent of this policy.
    rng = truth["rng"]
    hold_arm = rng.integers(0, 3, n)
    y = rng.random(n) < actual[np.arange(n), hold_arm]
    active = np.flatnonzero(eligible)
    learned = pred[active, hold_arm[active]]
    constant = np.asarray(data["fitted"]["means"])[hold_arm[active]]
    by_arm = {}
    for a in range(3):
        subset = active[hold_arm[active] == a]
        by_arm[a] = calibration(pred[subset, a], y[subset])
    return dict(
        kpi=float(margin @ lift - cost),
        treated=len(ids),
        cost_k=cost,
        eligible=len(active),
        expected_sustained_gain=float(lift.sum()),
        durable_with=int(observed_with.sum()),
        durable_without=int(observed_without.sum()),
        incremental_realized=int(observed_with.sum()) - int(observed_without.sum()),
        harmful=int(np.sum(lift < 0)),
        unnecessary=int(np.sum(lift <= 0)),
        wasted_cost_k=int(np.sum(lift <= 0)) * p["unit_cost"],
        uplift_rmse=float(
            np.sqrt(
                np.mean(
                    (
                        (pred[eligible, 1:] - pred[eligible, :1])
                        - (actual[eligible, 1:] - actual[eligible, :1])
                    )
                    ** 2
                )
            )
        )
        if eligible.any()
        else None,
        logit=calibration(learned, y[active]),
        constant=calibration(constant, y[active]),
        holdout_by_arm=by_arm,
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    pred, eligible, value, cap = _inputs(data, cfg)
    selected = "Không có liên hệ trong quỹ với điểm dự báo dương."
    if decision["rows"]:
        first = decision["rows"][0]
        i, a = first["id"], first["arm"]
        selected = (
            f"Hồ sơ {i}, hỗ trợ ngày {DAYS[a]}. Khả năng hoạt động bền vững "
            f"{pred[i, 0]:.1%} → {pred[i, a]:.1%}, lãi dự báo {value[i, a - 1]:.2f} nghìn."
        )
    excluded = np.flatnonzero(~eligible)
    if len(excluded):
        i = excluded[0]
        reason = (
            "không đồng ý"
            if not data["consent"][i]
            else "đã liên hệ từ hai lần"
            if data["recent"][i] >= 2
            else "hoạt động trên 0,65"
            if data["activity"][i] > 0.65
            else "mức giảm dưới ngưỡng"
        )
        rejected = f"Hồ sơ {i} bị loại vì {reason}."
    else:
        chosen = {r["id"] for r in decision["rows"]}
        other = next((i for i in range(len(pred)) if i not in chosen), None)
        rejected = (
            "Không còn hồ sơ chưa chọn."
            if other is None
            else f"Hồ sơ {other} có điểm tốt nhất {max(value[other]):.2f} nghìn. "
            f"Chỉ chọn điểm dương và không quá {cap} hồ sơ."
        )
    return dict(selected=selected, rejected=rejected)
