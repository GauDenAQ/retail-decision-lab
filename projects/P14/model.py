"""Choose service sites and indivisible reservations before the operating day."""

from __future__ import annotations

import math
from itertools import combinations

import numpy as np
from scipy.optimize import linear_sum_assignment

TITLE = "Quy hoạch điểm phục vụ trên bản đồ giả lập"
KPI = "Khách có nhu cầu được phục vụ trong bán kính"
UNIT = "khách / ngày"
SIZES = dict(tiny=3, smoke=30, small=80, standard=180, stress=420)
CONTROLS = {
    "open_count": ["Số điểm mở", 3, 0, 8, 1],
    "radius_m": ["Quãng đường tối đa (m)", 3500, 0, 10000, 100],
    "remote_pct": ["Tỷ lệ vùng xa được đặt chỗ (%)", 50, 0, 100, 1],
    "capacity_pct": ["Công suất mỗi điểm theo dân số (%)", 24, 0, 100, 1],
}
# Metres, with no reference to a real coordinate system.
SITES = (
    (1500, 2000), (2500, 3000), (4400, 2500), (3300, 5700),
    (7200, 3400), (8400, 5700), (14400, 3600), (15400, 4800),
)


def _controls(cfg: dict) -> dict:
    p = {}
    for name, (_, default, low, high, _) in CONTROLS.items():
        value = cfg.get(name, default)
        if type(value) not in (int, float) or not low <= value <= high or value != int(value):
            raise ValueError(name)
        p[name] = int(value)
    return p


def generate(world: dict, cfg: dict) -> dict:
    """The remote group is geographically separated, not identified by income."""
    p = _controls(cfg)
    n = len(world["id"])
    order = np.argsort(world["id"])
    if not np.array_equal(world["id"][order], np.arange(n)):
        raise ValueError("Invalid synthetic ids")
    rng = world["rng"]
    zone = np.asarray(world["region"])[order]
    hubs = np.array([[2300, 2600], [3000, 4600], [7300, 4600], [14900, 4200]])
    width = np.where(zone == 3, 900, 1900)
    xy = hubs[zone] + np.rint(rng.uniform(-1, 1, (n, 2)) * width[:, None]).astype(int)
    prob = 0.94 - 0.36 * world["digital"][order] + 0.04 * world["activity"][order]
    people = [
        dict(id=i, x=int(x), y=int(y), remote=bool(zone[i] == 3), prob=round(float(prob[i]), 5))
        for i, (x, y) in enumerate(xy)
    ]
    cap = math.ceil(n * p["capacity_pct"] / 100)
    sites = [dict(id=j, x=x, y=y, capacity=cap) for j, (x, y) in enumerate(SITES)]
    return dict(people=people, sites=sites, capacity_pct=p["capacity_pct"])


def _matrix(data: dict, cfg: dict) -> tuple:
    p = _controls(cfg)
    if data.get("capacity_pct", p["capacity_pct"]) != p["capacity_pct"]:
        raise ValueError("Regenerate sites when capacity_pct changes")
    people, sites = (sorted(data[k], key=lambda r: r["id"]) for k in ("people", "sites"))
    n, m = len(people), len(sites)
    if n != cfg.get("n", n) or m > 12 or n > 1000:
        raise ValueError("Check coverage input size")
    for rows in (people, sites):
        for i, row in enumerate(rows):
            if type(row["id"]) is not int or row["id"] != i:
                raise ValueError("Invalid id")
            if any(type(row[k]) is not int or not 0 <= row[k] <= 100_000 for k in ("x", "y")):
                raise ValueError("Invalid map position in metres")
    for r in people:
        if type(r["remote"]) is not bool or type(r["prob"]) not in (float, int) or not 0 <= r["prob"] <= 1:
            raise ValueError("Invalid profile")
    if any(type(r["capacity"]) is not int or not 0 <= r["capacity"] <= 1_000_000 for r in sites):
        raise ValueError("Invalid site capacity")
    a = np.array([[r["x"], r["y"]] for r in people], dtype=int).reshape(n, 2)
    b = np.array([[r["x"], r["y"]] for r in sites], dtype=int).reshape(m, 2)
    dist = np.abs(a[:, None] - b).sum(axis=2)
    remote = np.array([r["remote"] for r in people], dtype=bool)
    cap = np.array([min(r["capacity"], n) for r in sites], dtype=int)
    quota = (int(remote.sum()) * p["remote_pct"] + 99) // 100
    return p, dist, remote, cap, quota


def _match(
    subset: tuple, dist: np.ndarray, remote: np.ndarray, cap: np.ndarray,
    quota: int, radius: int, penalty: int,
) -> tuple | None:
    """Dummy seats permit n − quota no-shows, at most R − quota of them remote."""
    n = len(remote)
    seats = np.repeat(np.array(subset, dtype=int), cap[list(subset)])
    real = len(seats)
    if real < quota:
        return None
    cost = np.full((n, real + n - quota), float(penalty))
    d = dist[:, seats]
    cost[:, :real] = np.where(d <= radius, d, np.inf)
    cost[remote, real + int(remote.sum()) - quota:] = np.inf
    try:
        _, col = linear_sum_assignment(cost)
    except ValueError as exc:
        if "infeasible" in str(exc).lower():
            return None
        raise
    served = np.flatnonzero(col < real)
    assigned = seats[col[served]]
    total = int(dist[served, assigned].sum())
    return len(served) * penalty - total, served, assigned, total


def _choose(data: dict, cfg: dict, rule: str, prune: bool = True) -> dict:
    p, dist, remote, cap, quota = _matrix(data, cfg)
    n, m = dist.shape
    radius = p["radius_m"]
    penalty = n * radius + 1
    available = (dist <= radius) & (cap > 0)[None, :]
    subsets = list(combinations(range(m), min(m, p["open_count"])))
    if rule == "density":
        subsets.sort(key=lambda s: -int(available[:, list(s)].sum()))
    if rule == "unique":
        subsets.sort(key=lambda s: -int(available[:, list(s)].any(axis=1).sum()))

    best = None
    checked = skipped = 0
    for subset in subsets:
        if prune:
            ids = list(subset)
            covered = available[:, ids].any(axis=1)
            if np.count_nonzero(covered & remote) < quota:
                skipped += 1
                continue
            # Relax competition for seats to bound count; relax capacity for distance.
            count = min(int(covered.sum()), int(cap[ids].sum()))
            if best is not None and count <= len(best[1]):
                if count and ids:
                    near = dist[covered][:, ids].min(axis=1)
                    lower = int(np.partition(near, count - 1)[:count].sum())
                else:
                    lower = 0
                if count * penalty - lower <= best[0]:
                    skipped += 1
                    continue
        checked += 1
        match = _match(subset, dist, remote, cap, quota, radius, penalty)
        if match is None:
            continue
        if best is None or match[0] > best[0]:
            best = (*match, subset)
        if rule != "exact":
            break
    if best is None:
        return dict(
            rows=[], opened=[], status="INFEASIBLE", bound=None, gap=None,
            objective=None, checked=checked, pruned=skipped,
        )
    value, served, assigned, total, opened = best
    exact = rule == "exact"
    return dict(
        status="OPTIMAL" if exact else "FEASIBLE",
        bound=value / penalty if exact else None, gap=0.0 if exact else None,
        objective=value / penalty, checked=checked, pruned=skipped, opened=list(opened),
        metres=total,
        rows=[dict(id=int(i), site=int(j)) for i, j in zip(served, assigned)],
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Densest neighbourhoods first, exact feasible assignment at chosen sites."""
    return _choose(data, cfg, "density")


def unique(data: dict, cfg: dict) -> dict:
    """Count each person once in a candidate union, without a capacity correction."""
    return _choose(data, cfg, "unique")


EXTRA = {"unique": unique}


def solve(data: dict, cfg: dict) -> dict:
    return _choose(data, cfg, "exact")


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    if decision["status"] == "INFEASIBLE":
        raise ValueError("Infeasible placement must not be scored")
    _, distances, remote, cap, quota = _matrix(data, cfg)
    people = sorted(data["people"], key=lambda row: row["id"])
    n = len(people)
    arrivals = np.asarray(truth["u"]) < np.array([p["prob"] for p in people])
    booked = np.zeros(n, dtype=bool)
    lengths = np.zeros(n, dtype=int)
    for row in decision["rows"]:
        i = row["id"]
        booked[i] = True
        lengths[i] = distances[i, row["site"]]
    served = arrivals & booked
    seen = int(served.sum())
    km = float(lengths[served].sum()) / 1000
    outside = int((arrivals & remote).sum())
    return dict(
        kpi=seen, demand=int(arrivals.sum()), unserved=int(arrivals.sum()) - seen,
        reservations=int(booked.sum()), without_slot=int((~booked).sum()),
        available_seats=int(cap[decision["opened"]].sum()),
        no_shows=int((booked & ~arrivals).sum()),
        km=km, mean_km=km / seen if seen else None,
        farthest_km=int(lengths[served].max()) / 1000 if seen else None,
        planned_km=int(lengths.sum()) / 1000,
        remote=int(remote.sum()), quota=quota, remote_booked=int((remote & booked).sum()),
        remote_demand=outside, remote_served=int((served & remote).sum()),
        remote_unserved=int((arrivals & remote & ~booked).sum()),
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    p, dist, remote, cap, quota = _matrix(data, cfg)
    if decision["status"] == "INFEASIBLE":
        return dict(
            selected="Không có phương án hợp lệ.",
            rejected=f"Không bố trí đủ {quota} suất vùng xa với các điểm được phép.",
        )
    rows = decision["rows"]
    booked = {r["id"] for r in rows}
    selected = "Không có khách nào được bố trí."
    if rows:
        i, j = rows[0]["id"], rows[0]["site"]
        selected = (
            f"Khách {i} đặt chỗ tại điểm {j} cách {dist[i, j]} m. "
            f"Vùng xa có {sum(int(remote[i]) for i in booked)} chỗ, yêu cầu {quota}."
        )
    excluded = next((i for i in range(len(remote)) if i not in booked), None)
    if excluded is None:
        return dict(selected=selected, rejected="Mọi khách đều có chỗ.")
    near = [j for j in decision["opened"] if dist[excluded, j] <= p["radius_m"]]
    remaining = sum(int(cap[j]) for j in near) - sum(r["site"] in near for r in rows)
    rejected = (
        f"Khách {excluded} ở gần {len(near)} điểm đang mở trong phạm vi "
        f"{p['radius_m']} m, số chỗ trống ở các điểm này là {remaining}."
    )
    return dict(selected=selected, rejected=rejected)
