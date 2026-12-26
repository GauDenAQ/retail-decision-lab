"""History-only roster optimization and online dispatch comparisons."""

from __future__ import annotations

import hashlib
import json
import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from retail_lab.world import canonical

from .audit import replay
from .queueing import simulate

TITLE = "Hàng đợi và bố trí ca thẩm định"
UNIT = "hồ sơ / ngày"
KPI = "Hồ sơ hoàn tất đúng hạn"
SIZES = {"tiny": 5, "smoke": 45, "small": 220, "standard": 750, "stress": 2200}
CONTROLS = {
    "staff_per_100": ["Nhân sự mỗi 100 hồ sơ", 9, 0, 20, 1],
    "rework_pct": ["Tỷ lệ quay lại (%)", 16, 0, 100, 2],
    "peak_shift": ["Dịch giờ cao điểm (giờ)", 0, -2, 2, 1],
    "due_minutes": ["Hạn xử lý cơ sở (phút)", 120, 30, 300, 15],
}
DEFAULTS = {"rework_delay": 12, "seconds": 1.0, "long_wait": 120}


def generate(world: dict, cfg: dict) -> dict:
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    for name in ("peak_shift", "rework_delay", "long_wait", "due_minutes", "staff_per_100"):
        if not math.isfinite(c[name]) or int(c[name]) != c[name]:
            raise ValueError(f"Invalid integer {name}")
    if (
        not 0 <= c["rework_pct"] <= 100
        or not 0 <= c["staff_per_100"] <= 100
        or c["due_minutes"] <= 0
        or c["rework_delay"] < 0
        or c["long_wait"] < 0
    ):
        raise ValueError("Invalid shift scenario")
    w = canonical(world)
    n = len(w["id"])
    people = math.ceil(n * c["staff_per_100"] / 100)
    staff = [(3, 0, 1, 2)[i % 4] for i in range(people)]
    # Fixed historical rates; no use of today's actual future arrivals.
    density = np.array([0.03, 0.05, 0.07, 0.11, 0.10, 0.08, 0.17, 0.19, 0.14, 0.06])
    skill_share = np.array([0.48, 0.32, 0.20])
    mean_minutes = np.array([20.0, 30.0, 40.0])
    volume = skill_share * mean_minutes
    expected = volume + np.roll(volume, 1) * c["rework_pct"] / 200.0
    history = n * np.outer(expected, density)
    rng = w["rng"]
    hours = rng.choice(10, size=n, p=density)
    actual = np.clip(hours + c["peak_shift"], 0, 9)
    release = actual * 60 + rng.integers(0, 60, n)
    types = rng.choice(3, n, p=skill_share)
    minutes = mean_minutes[types] + rng.choice([-10, -5, 0, 5, 10], size=n)
    urgency = rng.choice([0.5, 0.75, 1.0, 1.5], size=n, p=[0.12, 0.22, 0.46, 0.2])
    jobs = [
        dict(
            id=i,
            release=int(release[i]),
            minutes=int(minutes[i]),
            skill=int(types[i]),
            due=min(600, int(release[i] + c["due_minutes"] * urgency[i])),
        )
        for i in range(n)
    ]
    return dict(
        jobs=jobs,
        staff=staff,
        history=history.tolist(),
        rework_pct=c["rework_pct"],
        rework_delay=int(c["rework_delay"]),
        long_wait=int(c["long_wait"]),
    )


def fixed_shifts(staff: list[int]) -> list[int]:
    """Round-robin within each skill, alternating the first shift across groups."""
    seen = [0] * 4
    plan = []
    for k in staff:
        plan.append((k + seen[k]) % 2)
        seen[k] += 1
    return plan


def optimize_shifts(
    staff: list[int], history: list[list[float]], seconds: float
) -> tuple[list[int], str, float | None]:
    """Use only staff and historical minutes, never the stream of new cases."""
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Invalid solver time limit")
    if any(type(k) is not int or k not in range(4) for k in staff):
        raise ValueError("Invalid staff skill")
    profile = np.asarray(history, dtype=float)
    if not np.isfinite(profile).all() or profile.shape != (3, 10) or np.any(profile < 0):
        raise ValueError("Invalid historical demand")
    if not staff:
        return [], "OPTIMAL", 0.0
    if seconds == 0:
        return fixed_shifts(staff), "TIME_LIMIT_FEASIBLE", None
    totals = np.bincount(staff, minlength=4)
    # Variables x[4] integer counts early, y[3,10] total covered, z[3,10] flex minutes.
    width = 64
    benefits = np.r_[np.zeros(4), -np.ones(30), np.zeros(30)]
    bounds = Bounds(np.zeros(width), np.r_[totals, profile.ravel(), np.full(30, np.inf)])
    rows, upper = [], []
    for h in range(10):
        # Coverage = const * N + factor * x across the early, overlap and late segments.
        const, factor = (0, 1) if h < 4 else ((1, 0) if h < 6 else (1, -1))
        flex = np.zeros(width)
        flex[3] = -60 * factor
        for k in range(3):
            a, z = 4 + k * 10 + h, 34 + k * 10 + h
            line = np.zeros(width)
            line[k], line[a], line[z] = -60 * factor, 1, -1
            rows.append(line)
            upper.append(60 * const * totals[k])
            flex[z] = 1
        rows.append(flex)
        upper.append(60 * const * totals[3])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        result = milp(
            benefits,
            integrality=np.r_[np.ones(4), np.zeros(60)],
            bounds=bounds,
            constraints=LinearConstraint(rows, -np.inf, upper),
            options={"threads": 1, "mip_rel_gap": 0.0, "time_limit": seconds},
        )
    if result.status not in (0, 1):
        raise RuntimeError(f"HiGHS P09 {result.status}: {result.message}")
    if result.x is None:
        return fixed_shifts(staff), "TIME_LIMIT_FEASIBLE", None
    counts = np.rint(result.x[:4]).astype(int)
    schedule = []
    for k in staff:
        early = counts[k] > 0
        schedule.append(0 if early else 1)
        counts[k] -= int(early)
    return schedule, "OPTIMAL" if result.status == 0 else "TIME_LIMIT_FEASIBLE", float(-result.fun)


def _forecast(
    data: dict, shifts: list[int], strategy: str, roster_status="FIXED", covered=None
) -> dict:
    result = simulate(data, shifts, strategy)
    return dict(
        status="TIME_LIMIT_FEASIBLE" if roster_status == "TIME_LIMIT_FEASIBLE" else "FEASIBLE",
        objective=result["on_time"],
        bound=None,
        gap=None,
        strategy=strategy,
        shifts=shifts,
        rows=result["rows"],
        queue=result["queue"],
        roster_status=roster_status,
        covered_forecast_minutes=covered,
    )


def baseline(data: dict, cfg: dict) -> dict:
    return _forecast(data, fixed_shifts(data["staff"]), "fifo")


def edf(data: dict, cfg: dict) -> dict:
    return _forecast(data, fixed_shifts(data["staff"]), "edf")


def roster_edf(data: dict, cfg: dict) -> dict:
    """Ablation. Hold the EDF rule constant and change only the shifts."""
    shifts, status, covered = optimize_shifts(
        data["staff"], data["history"], cfg.get("seconds", DEFAULTS["seconds"])
    )
    return _forecast(data, shifts, "edf", status, covered)


EXTRA = {"edf": edf, "roster_edf": roster_edf}


def solve(data: dict, cfg: dict) -> dict:
    shifts, status, covered = optimize_shifts(
        data["staff"], data["history"], cfg.get("seconds", DEFAULTS["seconds"])
    )
    return _forecast(data, shifts, "slack", status, covered)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    """Re-execute the committed online rule, revealing rework only after completion."""

    def reveal(i: int) -> bool:
        return bool(truth["u"][i] < data["rework_pct"] / 100.0)

    trace = simulate(data, decision["shifts"], decision["strategy"], reveal)
    issues, stats = replay(data, decision["shifts"], trace["rows"], trace["queue"], trace["rework"])
    if issues:
        raise ValueError(f"Invalid outcome trace {issues}")
    stats["trace_sha256"] = hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()
    stats["trace_violations"] = len(issues)
    return stats


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    selected = "Không có hồ sơ được xử lý trong lượt dự báo."
    if decision["rows"]:
        row = decision["rows"][0]
        q = next(q for q in data["jobs"] if q["id"] == row["id"])
        selected = (
            f"Hồ sơ {q['id']} tới phút {q['release']}, hạn {q['due']}, kỹ năng {q['skill']}. "
            f"Nhân viên {row['staff']} xử lý từ phút {row['start']} đến {row['end']}."
        )
    if decision["queue"]:
        i = decision["queue"][0]
        q = next(q for q in data["jobs"] if q["id"] == i)
        rejected = (
            f"Hồ sơ {i} ở hàng chờ cuối kỳ dự báo, tới phút {q['release']}, "
            f"cần {q['minutes']} phút liên tục, kỹ năng {q['skill']}."
        )
    else:
        rejected = "Không có hồ sơ tồn trong lượt dự báo."
    return dict(selected=selected, rejected=rejected)
