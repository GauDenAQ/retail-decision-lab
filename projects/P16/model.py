"""Bounded-horizon technology portfolios. Money in million VND, labour in person days."""

import math
import warnings
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

TITLE = "Lập lịch đầu tư sáng kiến số"
KPI = "Lợi ích sau chi phí triển khai"
UNIT = "triệu đồng / 6 quý"
CONTROLS = {
    "budget_pct": ("Ngân sách còn lại mỗi quý (%)", 100, 0, 160, 5),
    "cut_pct": ("Phần cắt thêm từ quý 3 (%)", 0, 0, 100, 5),
    "dev_pct": ("Năng lực phát triển (%)", 100, 0, 200, 5),
    "seconds": ("Thời gian giải tối đa (giây)", 3.0, 0, 30, 0.5),
}
SIZES = {"tiny": 4, "smoke": 10, "small": 18, "standard": 36, "stress": 120}


def generate(world: dict, cfg: dict) -> dict:
    n = len(world["id"])
    rng = world["rng"]
    projects = []
    for i in range(n):
        length = 1 + int(rng.random() < 0.46)
        effort = rng.integers(3, 16, size=length)
        discovery = rng.integers(1, 11, size=length)
        spend = 2 * effort + discovery + rng.integers(2, 26, size=length)
        phases = np.column_stack((spend, effort, discovery)).tolist()
        k = min(i, int(rng.choice([0, 1, 2], p=[0.58, 0.33, 0.09])))
        predecessors = sorted(rng.choice(i, size=k, replace=False).tolist()) if k else []
        projects.append(
            dict(id=i, requires=predecessors, benefit=int(rng.integers(4, 49)), phases=phases)
        )
    caps = []
    for q in range(4):
        available = cfg.get("budget_pct", 100) * (100 - cfg.get("cut_pct", 0) if q >= 2 else 100)
        caps.append(
            [
                max(65, n * 8) * available // 10000,
                max(14, 2 * n) * cfg.get("dev_pct", 100) // 100,
                max(10, n),
            ]
        )
    return dict(projects=projects, caps=caps, horizon=6)


def net(d, p, q):
    return p["benefit"] * (d["horizon"] - q - len(p["phases"])) - sum(x[0] for x in p["phases"])


def pack(d, starts, method, status="FEASIBLE", bound=None):
    chosen = [dict(id=i, start=starts[i]) for i in sorted(starts)]
    objective = sum(net(d, p, starts[p["id"]]) for p in d["projects"] if p["id"] in starts)
    gap = (max(0.0, bound - objective) / max(1.0, abs(objective))) if bound is not None else None
    return dict(
        rows=chosen, method=method, status=status, objective=objective, gap=gap, bound=bound
    )


def greedy(d, expand=False):
    by_id = {p["id"]: p for p in d["projects"]}
    free = np.array(d["caps"], dtype=int)
    starts = {}

    def key(p):
        score = net(d, p, 0)
        return (-score / max(1, sum(a[0] for a in p["phases"])) if not expand else -score, p["id"])

    ordered = sorted(by_id.values(), key=key)
    for _ in range(len(ordered)):
        changed = False
        for p in ordered:
            i = p["id"]
            if i in starts or not all(t in starts for t in p["requires"]):
                continue
            first = max((starts[t] + len(by_id[t]["phases"]) for t in p["requires"]), default=0)
            for q in range(first, len(free) - len(p["phases"]) + 1):
                window = free[q : q + len(p["phases"])]
                if net(d, p, q) > 0 and np.all(window >= p["phases"]):
                    window -= p["phases"]
                    starts[i] = q
                    changed = True
                    break
        if not changed:
            break
    return pack(d, starts, "net_first" if expand else "roi_first")


def baseline(data, cfg):
    return greedy(data)


def value_first(data, cfg):
    return greedy(data, True)


EXTRA = {"value_first": value_first}


def solve(data: dict, cfg: dict) -> dict:
    """Each column chooses a project and a legal start. Prerequisites can be loss-making."""
    seconds = cfg.get("seconds", 3.0)
    if seconds < 0 or not math.isfinite(seconds):
        raise ValueError("Invalid time limit")
    pmap = {p["id"]: p for p in data["projects"]}
    qs = len(data["caps"])
    cols = [(i, q) for i, p in sorted(pmap.items()) for q in range(qs - len(p["phases"]) + 1)]
    if not cols:
        return pack(data, {}, "empty", "OPTIMAL", 0)
    fallback = max((greedy(data), greedy(data, True)), key=lambda s: s["objective"])
    if seconds == 0:
        return dict(fallback, status="TIME_LIMIT_FEASIBLE", termination="zero time budget")
    index = {key: j for j, key in enumerate(cols)}
    entries = []
    upper = []

    def add(weights, cap):
        for pair, value in weights:
            if pair in index and value:
                entries.append((len(upper), index[pair], value))
        upper.append(cap)

    for i, p in sorted(pmap.items()):
        add([((i, q), 1) for q in range(qs)], 1)
        for q in range(qs - len(p["phases"]) + 1):
            for ancestor in p["requires"]:
                eligible = range(q + 1 - len(pmap[ancestor]["phases"]))
                add([((i, q), 1)] + [((ancestor, t), -1) for t in eligible], 0)
    for q, caps in enumerate(data["caps"]):
        for resource, limit in enumerate(caps):
            add(
                [
                    ((i, t), pmap[i]["phases"][q - t][resource])
                    for i, t in cols
                    if 0 <= q - t < len(pmap[i]["phases"])
                ],
                limit,
            )
    r, c, v = zip(*entries)
    matrix = coo_matrix((v, (r, c)), shape=(len(upper), len(cols))).tocsc()
    coefficients = np.array([net(data, pmap[i], q) for i, q in cols], dtype=float)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        result = milp(
            -coefficients,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(matrix, -np.inf, upper),
            options=dict(threads=1, time_limit=seconds, mip_rel_gap=0.0),
        )
    if result.status not in (0, 1):
        raise RuntimeError(result.message)
    if result.x is None:
        return dict(fallback, status="TIME_LIMIT_FEASIBLE", termination="no incumbent")
    bound = (
        -float(result.mip_dual_bound)
        if result.mip_dual_bound is not None and math.isfinite(result.mip_dual_bound)
        else None
    )
    starts = {i: q for (i, q), x in zip(cols, result.x) if x > 0.5}
    chosen = pack(
        data,
        starts,
        "quarterly_milp",
        "OPTIMAL" if result.status == 0 else "TIME_LIMIT_FEASIBLE",
        bound,
    )
    if chosen["objective"] < fallback["objective"]:
        if result.status == 0:
            raise ValueError("Optimality inconsistent with feasible witness")
        return dict(fallback, status="TIME_LIMIT_FEASIBLE", termination="better fallback")
    return chosen


def evaluate(data, decision, truth, cfg):
    starts = {r["id"]: r["start"] for r in decision["rows"]}
    spend = benefit = delay = 0.0
    for p in data["projects"]:
        i = p["id"]
        if i not in starts:
            continue
        b = p["benefit"] * float(truth["demand"][i])
        delay += starts[i] * b
        spend += sum(x[0] for x in p["phases"])
        benefit += b * (data["horizon"] - starts[i] - len(p["phases"]))
    return dict(
        kpi=benefit - spend, spend=spend, benefit=benefit, delay_loss=delay, launched=len(starts)
    )


def explain(data, decision, cfg):
    starts = {r["id"]: r["start"] for r in decision["rows"]}
    selected = "Không khởi động sáng kiến nào."
    rejected = "Tất cả sáng kiến đều có lịch."
    by_id = {p["id"]: p for p in data["projects"]}
    if starts:
        i = min(starts)
        selected = f"Sáng kiến {i} bắt đầu quý {1 + starts[i]}, đóng góp dự báo {net(data, by_id[i], starts[i]):g} triệu đồng."
    for i, p in sorted(by_id.items()):
        if i not in starts:
            missing = [j for j in p["requires"] if j not in starts]
            rejected = (
                f"Sáng kiến {i} thiếu điều kiện trước {missing}."
                if missing
                else f"Sáng kiến {i} chưa được xếp. Nếu bắt đầu ngay, cần {p['phases'][0][0]} triệu đồng quý 1, giá trị ròng riêng {net(data, p, 0)} triệu."
            )
            break
    return dict(selected=selected, rejected=rejected)
