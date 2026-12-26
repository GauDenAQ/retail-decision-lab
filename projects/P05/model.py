"""Choose a help channel and contact time without bypassing mandatory steps."""

from __future__ import annotations

import math

import numpy as np

from retail_lab.world import canonical

TITLE = "Hoàn tất hành trình số"
KPI = "Số lượt hoàn tất tăng thêm kỳ vọng"
UNIT = "lượt / 7 ngày"
SIZES = {"tiny": 5, "smoke": 80, "small": 500, "standard": 1600, "stress": 5000}
CONTROLS = {
    "minutes_per_100": ["Phút hỗ trợ trên 100 hồ sơ", 180, 0, 600, 10],
    "help_scale": ["Hiệu lực hỗ trợ", 1.0, 0, 2, 0.1],
    "expiry_hours": ["Cửa sổ giúp đỡ (giờ)", 72, 12, 96, 6],
}
DEFAULTS = {"minute_cost": 1.2, "max_dp_cells": 35000000}
STEPS = ("Thông tin", "Xác minh", "Xác nhận", "Kích hoạt")


def generate(world: dict, cfg: dict) -> dict:
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    if not all(
        math.isfinite(c[k]) and c[k] >= 0
        for k in ("help_scale", "minutes_per_100", "expiry_hours", "minute_cost")
    ):
        raise ValueError("Invalid assistance policy")
    w = canonical(world)
    n, rng = len(w["id"]), w["rng"]
    age = rng.integers(1, 73, n)
    stage = rng.choice(4, size=n, p=[0.18, 0.4, 0.26, 0.16])
    friction = rng.beta(2.1, 2.8, n)
    cases = []
    for i in range(n):
        k, hours = int(stage[i]), int(age[i])
        digital = float(w["digital"][i])
        p = [
            min(0.99, base + 0.12 * digital - 0.08 * friction[i])
            for base in (0.80, 0.66, 0.79, 0.84)
        ]
        p[k] = float(np.clip(p[k] - 0.24 - hours / 250.0 - 0.15 * friction[i], 0.06, 0.9))
        allowed = bool(w["consent"][i] and w["recent"][i] < 2)
        actions = []
        if allowed:
            for channel in ("chat", "call"):
                if channel == "chat" and digital < 0.25:
                    continue
                minutes = ((3, 5, 4, 3) if channel == "chat" else (7, 11, 8, 6))[k]
                affinity = 0.16 + 0.35 * digital if channel == "chat" else 0.62 - 0.19 * digital
                cost = c["minute_cost"] * minutes + (0.3 if channel == "chat" else 2.5)
                for wait in (0, 24):
                    if hours + wait > c["expiry_hours"]:
                        continue
                    timing = (1.0 if hours > 12 or wait else 0.65) * math.exp(-(hours + wait) / 135)
                    effect = (1 - p[k]) * (affinity * timing - 0.13 * friction[i]) * c["help_scale"]
                    after = float(np.clip(p[k] + effect, 0.0, 1.0))
                    actions.append(
                        dict(channel=channel, wait=wait, minutes=minutes, cost=cost, after=after)
                    )
        cases.append(
            dict(
                id=i,
                stage=k,
                prefix=list(range(k)),
                age=hours,
                p=list(map(float, p)),
                consent=bool(w["consent"][i]),
                recent=int(w["recent"][i]),
                digital=digital,
                actions=actions,
            )
        )
    return dict(
        cases=cases, budget=math.floor(n * c["minutes_per_100"] / 100), expiry=c["expiry_hours"]
    )


def _gain(q: dict, a: dict) -> float:
    return (a["after"] - q["p"][q["stage"]]) * math.prod(q["p"][q["stage"] + 1 :])


def _row(q: dict, a: dict) -> dict:
    return dict(id=q["id"], stage=q["stage"], channel=a["channel"], wait=a["wait"])


def _emit(selection: list, method: str, *, exact=False, bound=None) -> dict:
    total = math.fsum(_gain(q, a) for q, a in selection)
    if exact:
        bound = total
    return dict(
        rows=[_row(q, a) for q, a in selection],
        objective=total,
        method=method,
        status="OPTIMAL" if exact else "FEASIBLE",
        bound=bound,
        gap=None if bound is None else (bound - total) / max(1e-9, total),
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Oldest stalled record first. Choose the strongest affordable intervention."""
    left = data["budget"]
    chosen = []
    for q in sorted(data["cases"], key=lambda r: (-r["age"], r["id"])):
        options = [a for a in q["actions"] if a["minutes"] <= left and _gain(q, a) > 0]
        if options:
            a = max(options, key=lambda r: (_gain(q, r), -r["minutes"], -r["wait"]))
            left -= a["minutes"]
            chosen.append((q, a))
    return _emit(chosen, "oldest_first")


def per_minute(data: dict, cfg: dict) -> dict:
    ranked = [
        (_gain(q, a) / a["minutes"], q, a)
        for q in data["cases"]
        for a in q["actions"]
        if _gain(q, a) > 0
    ]
    ranked.sort(key=lambda x: (-x[0], x[1]["id"], x[2]["wait"]))
    chosen, used, left = [], set(), data["budget"]
    for _, q, a in ranked:
        if q["id"] not in used and a["minutes"] <= left:
            chosen.append((q, a))
            left -= a["minutes"]
            used.add(q["id"])
    return _emit(chosen, "per_minute")


EXTRA = {"per_minute": per_minute}


def solve(data: dict, cfg: dict) -> dict:
    """Exact multiple-choice knapsack. Recurrence only reads the previous row."""
    budget = data["budget"]
    if type(budget) is not int or budget < 0:
        raise ValueError("Invalid minute envelope")
    active = [q for q in data["cases"] if any(_gain(q, a) > 0 for a in q["actions"])]
    limit = min(budget, sum(max(a["minutes"] for a in q["actions"]) for q in active))
    if limit == 0:
        return _emit([], "empty", exact=True)
    if len(active) * (limit + 1) > cfg.get("max_dp_cells", DEFAULTS["max_dp_cells"]):
        result = per_minute(data, cfg)
        upper = math.fsum(max(_gain(q, a) for a in q["actions"]) for q in active)
        result.update(
            method="per_minute_memory_limit",
            bound=upper,
            gap=(upper - result["objective"]) / max(result["objective"], 1e-9),
        )
        return result
    previous = np.zeros(limit + 1)
    trace = np.zeros((len(active), limit + 1), dtype=np.uint8)
    for i, q in enumerate(active):
        current = previous.copy()
        for action_index, a in enumerate(q["actions"], 1):
            width, gain = a["minutes"], _gain(q, a)
            if gain <= 0 or width > limit:
                continue
            candidates = previous[:-width] + gain
            mask = candidates > current[width:]
            np.maximum(candidates, current[width:], out=current[width:])
            trace[i, width:][mask] = action_index
        previous = current
    chosen = []
    for i in range(len(active) - 1, -1, -1):
        option = int(trace[i, limit])
        if option:
            q = active[i]
            a = q["actions"][option - 1]
            chosen.append((q, a))
            limit -= a["minutes"]
    return _emit(chosen[::-1], "multiple_choice_dp", exact=True)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    """Replay the full suffix of every journey using the same latent environment."""
    selected = {r["id"]: (r["channel"], r["wait"]) for r in decision["rows"]}
    baseline_count, gain, minutes, cost, harmed = 0.0, 0.0, 0, 0.0, 0
    for q in data["cases"]:
        i, k = q["id"], q["stage"]
        response = float(truth["demand"][i])
        natural = min(1.0, q["p"][k] * response)
        tail = math.prod(q["p"][k + 1 :])
        baseline_count += natural * tail
        if i in selected:
            a = next(a for a in q["actions"] if (a["channel"], a["wait"]) == selected[i])
            effect = (a["after"] - q["p"][k]) * float(truth["sensitivity"][i])
            after = min(1.0, max(0.0, natural + effect - 0.12 * max(0.0, response - 1.0)))
            gain += (after - natural) * tail
            harmed += int(after < natural)
            minutes += a["minutes"]
            cost += a["cost"]
    n = len(data["cases"])
    return dict(
        kpi=gain,
        natural=baseline_count,
        expected_completed=baseline_count + gain,
        harmful=harmed,
        minutes=minutes,
        cost_k=cost,
        supported=len(selected),
        drop_before_pct=100 * (n - baseline_count) / max(n, 1),
        drop_after_pct=100 * (n - baseline_count - gain) / max(n, 1),
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    rows = decision["rows"]
    selected = "Không có phương án hỗ trợ được chọn."
    rejected = "Mọi hồ sơ đều nhận hỗ trợ."
    if rows:
        row = rows[0]
        q = next(q for q in data["cases"] if q["id"] == row["id"])
        a = next(a for a in q["actions"] if _row(q, a) == row)
        selected = (
            f"Hồ sơ {q['id']}, bước {STEPS[q['stage']]}, kênh {a['channel']}, "
            f"đợi {a['wait']} giờ. Dùng {a['minutes']} phút, tăng {_gain(q, a):.3f} lượt kỳ vọng."
        )
    used = {r["id"] for r in rows}
    for q in data["cases"]:
        if q["id"] not in used:
            best = max((_gain(q, a) for a in q["actions"]), default=0.0)
            if not q["actions"]:
                rejected = (
                    f"Hồ sơ {q['id']} không có lựa chọn hợp lệ. Đồng ý {int(q['consent'])}, "
                    f"đã liên hệ {q['recent']} lần, chờ {q['age']} giờ."
                )
            else:
                rejected = (
                    f"Hồ sơ {q['id']} chưa được giao thời gian, mức tăng dự báo cao nhất "
                    f"{best:.3f} lượt trong ngân sách chung {data['budget']} phút."
                )
            break
    return dict(selected=selected, rejected=rejected)
