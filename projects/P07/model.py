"""Capacitated staff assignment with hard skills and explicit backlog."""

from __future__ import annotations

import math
import warnings
from collections import defaultdict

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

TITLE = "Phân công chuyên viên"
KPI = "Giá trị phục vụ sau chi phí đổi người"
UNIT = "nghìn đồng / ca"
SIZES = {"tiny": 5, "smoke": 45, "small": 350, "standard": 1800, "stress": 5000}
CONTROLS = {
    "shift_minutes": ["Phút khả dụng mỗi chuyên viên", 360, 0, 480, 30],
    "switch_cost": ["Phí đổi người (nghìn đồng)", 18.0, 0, 120, 2],
    "jobs_per_staff": ["Số hồ sơ bình quân trên người", 15, 5, 40, 1],
}
DEFAULTS = {"seconds": 2.0, "integer_edges": 140, "specialist_share": 0.62}


def _count(x, key: str, minimum: int = 0) -> int:
    if (
        not isinstance(x, (int, float, np.integer, np.floating))
        or isinstance(x, (bool, np.bool_))
        or not math.isfinite(x)
        or x < minimum
        or int(x) != x
    ):
        raise ValueError(f"Invalid {key}")
    return int(x)


def _code(x) -> str | int:
    if isinstance(x, str) and x:
        return x
    return _count(x, "code")


def from_jobs(jobs: list[dict], staff: list[dict]) -> dict:
    """Adapter. Job value is net of other costs and excludes any reassignment fee."""
    people = []
    for person in staff:
        if not {"region", "minutes", "skills"} <= person.keys() or not isinstance(
            person["skills"], (list, tuple, set, np.ndarray)
        ):
            raise ValueError("Incomplete employee")
        skills = sorted({_code(k) for k in person["skills"]}, key=lambda x: (type(x).__name__, x))
        people.append(
            dict(
                region=_code(person["region"]),
                skills=skills,
                minutes=_count(person["minutes"], "minutes"),
            )
        )
    seen = set()
    normalized = []
    for job in jobs:
        if not {"id", "region", "skill", "minutes", "value"} <= job.keys():
            raise ValueError("Incomplete job")
        i = _count(job["id"], "id")
        if i in seen:
            raise ValueError("Repeated id")
        seen.add(i)
        value, fee = float(job["value"]), float(job.get("switch", 0.0))
        former = job.get("previous")
        if former is not None:
            former = _count(former, "previous")
        if not math.isfinite(value) or not math.isfinite(fee) or fee < 0:
            raise ValueError("Invalid job value or fee")
        normalized.append(
            dict(
                id=i,
                region=_code(job["region"]),
                skill=_code(job["skill"]),
                minutes=_count(job["minutes"], "minutes", 1),
                value=value,
                switch=fee,
                previous=former,
                due=_count(job.get("due", 480), "due"),
            )
        )
    return {"staff": people, "jobs": sorted(normalized, key=lambda x: x["id"]), "source": "adapter"}


def generate(world: dict, cfg: dict) -> dict:
    """One incoming work item per profile. Channel consent is handled upstream."""
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    n = len(world["id"])
    if not np.array_equal(np.sort(world["id"]), np.arange(n)):
        raise ValueError("Duplicate or missing id")
    if not 0 <= c["specialist_share"] <= 1:
        raise ValueError("Invalid specialist share")
    count = max(4, math.ceil(n / _count(c["jobs_per_staff"], "jobs_per_staff", 1))) if n else 0
    rng = world["rng"]
    staff = []
    local = defaultdict(list)
    for j in range(count):
        region = j % 4
        specialty = int(rng.integers(3))
        skills = [specialty] if rng.random() < c["specialist_share"] else [0, 1, 2]
        # Keep a versatile first-line employee in each represented area.
        staff.append(
            dict(region=region, skills=skills if j >= 4 else [0, 1, 2], minutes=c["shift_minutes"])
        )
        local[region].append(j)
    jobs = []
    for k in np.argsort(world["id"]):
        i, region = int(world["id"][k]), int(world["region"][k])
        skill = 2 if world["deposit"][k] > 0 else int(world["limit"][k] > 0)
        minutes = int(rng.choice([15, 20, 30, 40])) + 5 * skill
        value = 20.0 + 48.0 * world["activity"][k] + 12.0 * world["segment"][k] + 20.0 * skill
        previous = int(rng.choice(local[region])) if rng.random() < 0.7 else None
        jobs.append(
            dict(
                id=i,
                region=region,
                skill=skill,
                minutes=minutes,
                value=value,
                previous=previous,
                switch=c["switch_cost"],
                due=int(rng.choice([160, 300, 480])),
            )
        )
    return dict(from_jobs(jobs, staff), source="simulation")


def _pairs(data: dict) -> list[tuple[int, int, float]]:
    pool = defaultdict(list)
    for j, person in enumerate(data["staff"]):
        for skill in person["skills"]:
            pool[person["region"], skill].append(j)
    edges = []
    for i, job in enumerate(data["jobs"]):
        for j in pool[job["region"], job["skill"]]:
            v = job["value"] - (0.0 if job["previous"] in (None, j) else job["switch"])
            if job["minutes"] <= data["staff"][j]["minutes"] and v > 0:
                edges.append((i, j, v))
    return edges


def _emit(
    data: dict,
    assignment: list[tuple[int, int, float]],
    method: str,
    status: str = "FEASIBLE",
    bound: float | None = None,
    **extra,
) -> dict:
    rows = [{"id": data["jobs"][i]["id"], "staff": j} for i, j, _ in sorted(assignment)]
    ids = {row["id"] for row in rows}
    queue = [q["id"] for q in data["jobs"] if q["id"] not in ids]
    value = math.fsum(x[2] for x in assignment)
    if status == "OPTIMAL":
        bound = value
    if bound is not None:
        bound = max(value, float(bound))
    gap = None if bound is None else (bound - value) / max(abs(value), 1e-9)
    return dict(
        rows=rows,
        queue=queue,
        method=method,
        status=status,
        objective=value,
        bound=bound,
        gap=gap,
        **extra,
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Balance job counts. Break ties by net benefit and then employee number."""
    remaining = [a["minutes"] for a in data["staff"]]
    load = [0 for _ in remaining]
    options = defaultdict(list)
    for i, j, v in _pairs(data):
        options[i].append((j, v))
    assigned = []
    for i, job in enumerate(data["jobs"]):
        eligible = [(j, v) for j, v in options[i] if remaining[j] >= job["minutes"]]
        if eligible:
            j, v = min(eligible, key=lambda pair: (load[pair[0]], -pair[1], pair[0]))
            assigned.append((i, j, v))
            load[j] += 1
            remaining[j] -= job["minutes"]
    return _emit(data, assigned, "balanced")


def _pack(data: dict, edges: list, fractional: np.ndarray | None = None) -> list:
    """Order LP selections before remaining feasible edges. Never split a job."""
    minutes = [q["minutes"] for q in data["jobs"]]
    remaining = [a["minutes"] for a in data["staff"]]
    used, chosen = set(), []

    def priority(index: int):
        i, j, v = edges[index]
        weight = fractional[index] if fractional is not None else 0.0
        return -weight, -v / minutes[i], -v, i, j

    for index in sorted(range(len(edges)), key=priority):
        i, j, v = edges[index]
        if i not in used and minutes[i] <= remaining[j]:
            chosen.append((i, j, v))
            used.add(i)
            remaining[j] -= minutes[i]
    return chosen


def greedy(data: dict, cfg: dict) -> dict:
    return _emit(data, _pack(data, _pairs(data)), "value_per_minute")


EXTRA = {"greedy": greedy}


def solve(data: dict, cfg: dict) -> dict:
    """Exact MILP on small graphs. Round a continuous relaxation on larger ones."""
    edges = _pairs(data)
    count = len(edges)
    n, m = len(data["jobs"]), len(data["staff"])
    if not count:
        return _emit(data, [], "empty", "OPTIMAL")
    seconds = float(cfg.get("seconds", DEFAULTS["seconds"]))
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Invalid time limit")
    basic = _pack(data, edges)
    if seconds == 0:
        return _emit(data, basic, "greedy_timeout", "TIME_LIMIT_FEASIBLE")
    integral = count <= cfg.get("integer_edges", DEFAULTS["integer_edges"])
    job, person, gain = zip(*edges)
    weights = np.r_[np.ones(count), [data["jobs"][i]["minutes"] for i in job]]
    matrix = coo_matrix(
        (weights, (np.r_[job, n + np.array(person)], np.tile(np.arange(count), 2))),
        shape=(n + m, count),
    ).tocsc()
    caps = np.r_[np.ones(n), [q["minutes"] for q in data["staff"]]]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        result = milp(
            -np.asarray(gain),
            integrality=int(integral),
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(matrix, -np.inf, caps),
            options={"threads": 1, "mip_rel_gap": 0.0, "time_limit": seconds},
        )
    if result.status not in (0, 1):
        raise RuntimeError(f"HiGHS P07 {result.status}: {result.message}")
    status = "TIME_LIMIT_FEASIBLE" if result.status == 1 else "FEASIBLE"
    if result.x is None:
        return _emit(data, basic, "greedy_timeout", status)
    if integral:
        selected = [edge for edge, x in zip(edges, result.x) if x > 0.5]
        if result.status == 0:
            status = "OPTIMAL"
        bound = (
            -result.mip_dual_bound
            if result.mip_dual_bound is not None and math.isfinite(result.mip_dual_bound)
            else None
        )
    else:
        selected = _pack(data, edges, result.x)
        bound = -result.fun if result.status == 0 else None
    score = lambda edges_: math.fsum(row[2] for row in edges_)
    best = max((selected, basic), key=score)
    return _emit(
        data,
        best,
        "milp" if integral else "lp_rounding",
        status,
        bound,
        edges=count,
        highs_status=int(result.status),
    )


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    """Use a common latent service value and an earliest-due-date replay for every policy."""
    staff = data["staff"]
    by_id = {item["id"]: item for item in data["jobs"]}
    clocks = [0] * len(staff)
    value, cost, changes, overdue = 0.0, 0.0, 0, len(decision["queue"])
    for row in sorted(decision["rows"], key=lambda x: (by_id[x["id"]]["due"], x["id"])):
        i, j = row["id"], row["staff"]
        job = by_id[i]
        moved = job["previous"] not in (None, j)
        changes += int(moved)
        cost += job["switch"] if moved else 0
        clocks[j] += job["minutes"]
        overdue += int(clocks[j] > job["due"])
        factor = truth["demand"][i] if data["source"] == "simulation" else 1.0
        value += job["value"] * factor
    loads = [
        clock / person["minutes"] if person["minutes"] else 0.0
        for clock, person in zip(clocks, staff)
    ]
    return dict(
        kpi=float(value - cost),
        served=len(decision["rows"]),
        queued=len(decision["queue"]),
        switches=changes,
        switch_cost_k=cost,
        late_count=overdue,
        late_pct=100 * overdue / max(1, len(by_id)),
        minutes_used=sum(clocks),
        peak_load_pct=100 * max(loads, default=0.0),
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    by_id = {item["id"]: item for item in data["jobs"]}
    selected = "Chưa giao hồ sơ nào."
    if decision["rows"]:
        row = decision["rows"][0]
        j = row["staff"]
        job = by_id[row["id"]]
        fee = job["switch"] if job["previous"] not in (None, j) else 0.0
        selected = (
            f"Hồ sơ {job['id']} giao cho người {j}, cùng vùng {job['region']}, "
            f"có kỹ năng {job['skill']}, mất {job['minutes']} phút. "
            f"Giá trị sau phí đổi người {job['value'] - fee:.2f} nghìn đồng."
        )
    rejected = "Tất cả hồ sơ đã được giao."
    if decision["queue"]:
        i = decision["queue"][0]
        job = by_id[i]
        remain = [person["minutes"] for person in data["staff"]]
        for row in decision["rows"]:
            remain[row["staff"]] -= by_id[row["id"]]["minutes"]
        best = max(
            (
                remain[j]
                for j, person in enumerate(data["staff"])
                if person["region"] == job["region"] and job["skill"] in person["skills"]
            ),
            default=0,
        )
        rejected = (
            f"Hồ sơ {i} chờ, cần {job['minutes']} phút. "
            f"Người đúng vùng và kỹ năng còn tối đa {best} phút trong phương án này."
        )
    return dict(selected=selected, rejected=rejected)
