"""Budgeted experiment portfolio with honest simulation of repeated looks."""

from __future__ import annotations

import copy
import math

import numpy as np

from retail_lab.world import canonical

from .design import (
    BATCH,
    CONTROLS,
    HORIZON,
    MAX_BLOCKS,
    NORMAL,
    STRATA,
    Plan,
    allocate,
    candidates,
    settings,
)

TITLE = "Phân bổ ngân sách thử nghiệm sản phẩm"
KPI = "Lãi sau chi phí thử và thời gian chờ"
UNIT = "nghìn đồng/90 ngày"


def generate(world: dict, cfg: dict) -> dict:
    p = settings(cfg)
    w = canonical(world)
    n = len(w["id"])
    if n != cfg.get("n", n):
        raise ValueError("Population mismatch")
    # Population estimates future traffic only. It is not an experimental sample.
    counts = np.bincount(w["segment"], minlength=3)
    traffic = np.rint(240 * (counts + 10) / (n + 30)).astype(int).clip(8, 240)
    if not n:
        traffic[:] = 0
    return dict(
        counts=counts.tolist(),
        traffic=traffic.tolist(),
        capacity=(traffic // 7).tolist(),
        effect=[p["effect_scale"] * x for x in (0.65, 1.7, 1.9)],
        sd=[4.0, 7.0, 10.0],
        unit_cost=[1, 2, 3],
        day_cost=[4, 6, 8],
    )


def _decision(plans: list[Plan], exact: bool = False, visited: int = 0) -> dict:
    score = math.fsum(plan.value for plan in plans)
    return dict(
        rows=[plan.row() for plan in plans],
        committed=sum(plan.cost for plan in plans),
        objective=score,
        status="OPTIMAL" if exact else "FEASIBLE",
        bound=score if exact else None,
        gap=0.0 if exact else None,
        expanded=visited,
    )


def baseline(data: dict, cfg: dict) -> dict:
    return _decision(allocate(data, cfg))


def neyman(data: dict, cfg: dict) -> dict:
    return _decision(allocate(data, cfg, neyman=True))


def interim(data: dict, cfg: dict) -> dict:
    return _decision(allocate(data, cfg, adaptive=True))


EXTRA = {"neyman": neyman, "interim": interim}


def solve(data: dict, cfg: dict) -> dict:
    """Integer cost frontier. Drop dominated states after each stratum."""
    budget = settings(cfg)["budget_k"]
    states = {0: (0.0, [])}
    expanded = 0
    for g in range(STRATA):
        menu = candidates(data, cfg, g)
        trial = {}
        for spent, (value, path) in states.items():
            for item in menu:
                price = spent + item.cost
                if price <= budget:
                    expanded += 1
                    new = value + item.value
                    if price not in trial or trial[price][0] < new:
                        trial[price] = (new, path + [item])
        best = -math.inf
        states = {}
        for price in sorted(trial):
            if trial[price][0] > best:
                states[price] = trial[price]
                best = trial[price][0]
    return _decision(states[max(states)][1], exact=True, visited=expanded)


def simulate(
    data: dict, rows: list[dict], cfg: dict, effect: np.ndarray, innovations: np.ndarray
) -> dict:
    """Common standard normals by stratum and 20-pair block.

    For fixed SD sigma, a batch mean difference from independent treatment
    and control groups has SD sigma*sqrt(2/20). The same prefix is used for
    every policy. No outcomes from a skipped second look affect a decision.
    """
    m = len(innovations)
    release = np.zeros((m, STRATA), dtype=bool)
    stopped = np.zeros_like(release)
    expense = np.zeros(m)
    deployed = np.zeros(m)
    trial_count = np.zeros(m)
    days_elapsed = np.zeros((m, STRATA), dtype=int)
    p = settings(cfg)
    for item in rows:
        g, looks = item["segment"], item["looks"]
        if not looks:
            continue
        pairs = item["pairs"] // looks
        duration = item["days"] // looks
        count = pairs // BATCH
        threshold = NORMAL.inv_cdf(1 - p["alpha"] / (STRATA * looks))
        shift = effect[g] * math.sqrt(pairs / 2) / data["sd"][g]
        active = np.ones(m, dtype=bool)
        for look in range(looks):
            idx = np.flatnonzero(active)
            if not len(idx):
                break
            expense[idx] += data["unit_cost"][g] * pairs + data["day_cost"][g] * duration
            trial_count[idx] += pairs * effect[g]
            days_elapsed[idx, g] += duration
            noise = innovations[idx, g, look * count : (look + 1) * count].sum(axis=1) / math.sqrt(
                count
            )
            z = shift + noise
            positive = idx[z > threshold]
            release[positive, g] = True
            ending = idx[np.abs(z) > threshold]
            active[ending] = False
            if look == 0 and looks == 2:
                stopped[ending, g] = True
        deployed += release[:, g] * effect[g] * data["traffic"][g] * (HORIZON - days_elapsed[:, g])
    return dict(
        profit=trial_count + deployed - expense,
        cost=expense,
        during=trial_count,
        stopped=stopped,
        release=release,
        days=days_elapsed,
    )


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    p = settings(cfg)
    rng = copy.deepcopy(truth["rng"])
    # Effect error is drawn once per seed, independently of response noise.
    real = np.array(data["effect"]) + abs(p["effect_scale"]) * p["uncertainty"] * np.array(
        data["sd"]
    ) * rng.normal(size=STRATA)
    innovations = rng.normal(size=(p["replications"], STRATA, MAX_BLOCKS))
    null = simulate(data, decision["rows"], p, np.zeros(STRATA), innovations)
    test = simulate(data, decision["rows"], p, real, innovations)
    rate = float(null["release"].any(axis=1).mean())
    wrong = test["release"] != (real > 0)
    optimum = float(HORIZON * (np.maximum(0.0, real) @ np.array(data["traffic"])))
    m = len(innovations)
    z = NORMAL.inv_cdf(0.975)
    center = (rate + z * z / (2 * m)) / (1 + z * z / m)
    width = z * math.sqrt(rate * (1 - rate) / m + z * z / (4 * m * m)) / (1 + z * z / m)
    power = float(test["release"][:, real > 0].mean()) if (real > 0).any() else None
    score = float(test["profit"].mean())
    return dict(
        kpi=score,
        null_fwer=rate,
        null_wilson95=[max(0.0, center - width), min(1.0, center + width)],
        power=power,
        wrong_selection=float(wrong.any(axis=1).mean()),
        wrong_by_segment=wrong.mean(axis=0).tolist(),
        effect_k=real.tolist(),
        early_stop_probability=float(test["stopped"].any(axis=1).mean()),
        expected_days=test["days"].mean(axis=0).tolist(),
        committed_k=decision["committed"],
        max_spent_k=float(test["cost"].max()),
        expected_spent_k=float(test["cost"].mean()),
        during_trial_k=float(test["during"].mean()),
        oracle_regret_k=optimum - score,
        replications=m,
        within_scenario_se_k=float(test["profit"].std(ddof=1) / math.sqrt(m)),
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    p = settings(cfg)
    rows = decision["rows"]
    item = next((r for r in rows if r["looks"]), rows[0])
    g = item["segment"]
    if item["looks"]:
        alpha = p["alpha"] / (STRATA * item["looks"])
        selected = (
            f"Phân khúc {g}, {item['pairs']} cặp, {item['days']} ngày, "
            f"{item['looks']} lượt xem. Mức kiểm mỗi lượt {alpha:.2%}."
        )
    else:
        selected = "Chưa mở thử nghiệm ở phân khúc nào."
    options = candidates(data, p, g)
    current = next(x for x in options if x.row() == item)
    alternatives = [x for x in options if x != current]
    if not alternatives:
        rejected = "Không có lô khác phù hợp giới hạn ngày và quỹ."
    else:
        trial = max(alternatives, key=lambda x: x.value)
        total = decision["committed"] - current.cost + trial.cost
        rejected = (
            f"Đổi riêng phân khúc {g} sang {trial.blocks * BATCH} cặp, {trial.looks} lượt "
            f"làm lãi dự báo thay đổi {trial.value - current.value:+.2f} nghìn. "
            f"Tổng cam kết {total} trên quỹ {p['budget_k']} nghìn."
        )
    return dict(selected=selected, rejected=rejected)
