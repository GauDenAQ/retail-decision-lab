"""P01. Multiple-choice allocation with channel capacities and a cash commitment."""
from __future__ import annotations

import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp, minimize
from scipy.sparse import coo_matrix

from .market import generate, evaluate, explain, from_matrix, from_offers

TITLE = "Phân bổ sản phẩm và kênh tiếp cận"
UNIT = "nghìn đồng / kỳ"
KPI = "Giá trị ròng tăng thêm"
SIZES = {"tiny": 12, "smoke": 80, "small": 1000, "standard": 10000, "stress": 100000}
CONTROLS = {
    "cash_per_client": ["Quỹ trên mỗi hồ sơ (nghìn đồng)", 2.5, 0, 20, .25],
    "call_pct": ["Suất gọi (% hồ sơ)", 6, 0, 50, 1],
    "contact_limit": ["Ngưỡng liên hệ trong kỳ", 2, 0, 4, 1],
    "top_k": ["Giữ k đề xuất mỗi khách (0 = tất cả)", 0, 0, 36, 1],
}
DEFAULTS = {
    "sms_pct": 15, "app_pct": 22, "months_days": 30,
    "products": 6, "channels": 3, "slots": 2, "offer_scale": 1.,
    "response_scale": 1., "cost_scale": 1., "shift_share": .12,
    "milp_edges": 6500, "seconds": 3., "dual_steps": 35,
}


def _options(data: dict, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic order also defines the tie breaker used by competing methods."""
    raw = np.asarray(data["value"], dtype=float)
    cash = np.asarray(data["cost"], dtype=float)
    ids = np.asarray(data["id"])
    ch = np.asarray(data["channel"])
    caps = np.asarray(data["capacities"])
    if (not np.isfinite(data["budget"]) or data["budget"] < 0 or
            caps.dtype.kind not in "iu" or np.any(caps < 0) or
            len(caps) == 0 or np.any(cash < 0) or
            not np.isfinite(cash).all() or not np.isfinite(raw).all()):
        raise ValueError("Chi phí, giá trị, công suất hoặc ngân sách sai")
    if not all(np.asarray(data[k]).shape == (len(raw),) for k in
               ("id", "channel", "product", "day", "eligible", "response", "cost")):
        raise ValueError("Thiếu trường đề xuất")
    if len(raw) == 0:
        return np.array([], dtype=int), np.array([], dtype=int)
    days = np.asarray(data["day"])
    if (days.dtype.kind not in "iu" or np.any(days < 0) or np.any(days >= data["period"])):
        raise ValueError("Ngày ngoài kỳ chiến dịch")
    if (ids.dtype.kind not in "iu" or ch.dtype.kind not in "iu" or
            np.any(ids < 0) or np.any(ch < 0) or np.any(ch >= len(caps))):
        raise ValueError("Mã khách hoặc mã kênh sai")
    ok = np.asarray(data["eligible"], dtype=bool)
    if "consent" in data:
        ok = ok & np.asarray(data["consent"])[ids] & (
            np.asarray(data["recent"])[ids] < data["contact_limit"])
    pos = np.flatnonzero(ok & (raw > 0) & (cash <= data["budget"]) & (caps[ch] > 0))
    order = np.lexsort((pos, np.asarray(data["day"])[pos], np.asarray(data["product"])[pos],
                        ch[pos], -raw[pos], ids[pos]))
    pos = pos[order]
    k = cfg.get("top_k", 0)
    if not np.isfinite(k) or k < 0 or int(k) != k:
        raise ValueError("top_k phải là số nguyên không âm")
    if not k or not len(pos):
        return pos, pos
    idx = np.arange(len(pos))
    rank = idx - np.maximum.accumulate(np.where(np.r_[True, np.diff(ids[pos]) != 0], idx, 0))
    return pos, pos[rank < k]


def _report(data: dict, selected: np.ndarray, method: str, status: str = "FEASIBLE",
            bound: float | None = None, **details) -> dict:
    ids = np.asarray(data["id"])[selected]
    channels = np.asarray(data["channel"])[selected]
    value = math.fsum(np.asarray(data["value"])[selected])
    if status == "OPTIMAL":
        bound = value
    if bound is not None:
        bound = max(float(bound), value)
    return dict(status=status, method=method, objective=value, bound=bound,
                gap=(None if bound is None else (bound - value) / max(abs(value), 1e-9)),
                rows=[{"id": int(i), "channel": int(c), "offer": int(j)}
                      for i, c, j in zip(ids, channels, selected)],
                **details)


def _pack(data: dict, pos: np.ndarray, score: np.ndarray) -> np.ndarray:
    """Greedy repair never loosens a hard resource, even when scores are negative."""
    order = pos[np.argsort(-score, kind="stable")]
    remaining = list(map(int, data["capacities"]))
    budget = float(data["budget"])
    ids, channels, costs = (np.asarray(data[k])[order].tolist() for k in ("id", "channel", "cost"))
    used = set()
    take = []
    for row, i, channel, cost in zip(order, ids, channels, costs):
        if i in used or not remaining[channel] or budget < cost:
            continue
        take.append(row)
        remaining[channel] -= 1
        budget -= cost
        used.add(i)
    # Remove any final overcommitment caused by repeated floating-point subtraction.
    total = math.fsum(np.asarray(data["cost"])[np.asarray(take, dtype=int)])
    while total > data["budget"] + 2 * math.ulp(float(data["budget"])):
        total -= data["cost"][take.pop()]
    return np.asarray(take, dtype=int)


def _rank(data: dict, cfg: dict, key: str) -> dict:
    eligible, _ = _options(data, cfg)
    selected = _pack(data, eligible, np.asarray(data[key])[eligible])
    return _report(data, selected, "rank_" + key)


def baseline(data: dict, cfg: dict) -> dict:
    """Order profitable offers by response probability."""
    return _rank(data, cfg, "response")


def greedy(data: dict, cfg: dict) -> dict:
    """Order profitable offers by standalone incremental value."""
    return _rank(data, cfg, "value")


def _dual(data: dict, pos: np.ndarray, all_pos: np.ndarray,
          steps: int) -> tuple[np.ndarray, float, list[float], int]:
    """Price the scarce resources. Any nonnegative prices give a valid upper bound."""
    caps = np.asarray(data["capacities"], dtype=float)
    ch = np.asarray(data["channel"])[pos]
    v = np.asarray(data["value"])[pos]
    cash = np.asarray(data["cost"])[pos]
    ids = np.asarray(data["id"])[pos]
    starts = np.flatnonzero(np.r_[True, np.diff(ids) != 0])
    group = np.cumsum(np.r_[True, np.diff(ids) != 0]) - 1
    ordinals = np.arange(len(pos))
    # Keep one maximizer for a valid subgradient, including when ties occur.
    def dual(p: np.ndarray):
        reduced = v - p[ch] - p[-1] * cash
        maxima = np.maximum.reduceat(reduced, starts)
        best = np.minimum.reduceat(np.where(reduced == maxima[group], ordinals, len(pos)), starts)
        active = best[maxima > 0]
        gradient = np.r_[caps - np.bincount(ch[active], minlength=len(caps)),
                         data["budget"] - cash[active].sum()]
        total = np.dot(p[:-1], caps) + p[-1] * data["budget"] + np.maximum(maxima, 0.).sum()
        return total, gradient

    prices = np.zeros(len(caps) + 1)
    iterations = 0
    if steps > 0:
        r = minimize(dual, prices, method="L-BFGS-B", jac=True, bounds=[(0., None)] * len(prices),
                     options={"maxiter": steps, "maxls": 12, "ftol": 1e-9})
        if np.isfinite(r.x).all():
            prices, iterations = r.x, int(r.nit)
    # Fill all positive-value opportunities in descending reduced-value order.
    # Include the unpriced solution as an incumbent against bad approximate prices.
    choices = (_pack(data, pos, v - prices[ch] - prices[-1] * cash),
               _pack(data, pos, v))
    value = np.asarray(data["value"])
    best = max(choices, key=lambda rows: math.fsum(value[rows]))
    # Bound on the original set including all candidates removed by top-k.
    gross = (value[all_pos] - prices[np.asarray(data["channel"])[all_pos]]
             - prices[-1] * np.asarray(data["cost"])[all_pos])
    buckets = np.flatnonzero(np.r_[True, np.diff(np.asarray(data["id"])[all_pos]) != 0])
    bound = (np.dot(prices[:-1], caps) + data["budget"] * prices[-1] +
             np.maximum(np.maximum.reduceat(gross, buckets), 0.).sum())
    return best, float(bound), prices.tolist(), iterations


def solve(data: dict, cfg: dict) -> dict:
    """MILP for small tables. Price-and-repair for larger tables. Never label pruning exact."""
    eligible, pos = _options(data, cfg)
    stats = {"eligible_positive": len(eligible), "variables": len(pos)}
    if len(pos) == 0:
        return _report(data, pos, "empty", "OPTIMAL", **stats)
    limit = float(cfg.get("seconds", DEFAULTS["seconds"]))
    if not math.isfinite(limit) or limit < 0:
        raise ValueError("Thời hạn MILP không hợp lệ")
    steps = int(cfg.get("dual_steps", DEFAULTS["dual_steps"]))
    reduced = len(eligible) > len(pos)
    if limit == 0:
        rows = _pack(data, pos, np.asarray(data["value"])[pos])
        return _report(data, rows, "greedy_timeout", "TIME_LIMIT_FEASIBLE", **stats)
    if len(pos) > cfg.get("milp_edges", DEFAULTS["milp_edges"]):
        result, bound, prices, iterations = _dual(data, pos, eligible, steps)
        return _report(data, result, "dual_repair", bound=bound, prices=prices,
                       iterations=iterations, **stats)
    ids = np.asarray(data["id"])[pos]
    customer = np.cumsum(np.r_[True, np.diff(ids) != 0]) - 1
    n = int(customer[-1] + 1)
    m = len(data["capacities"])
    edges = len(pos)
    rows = np.r_[customer, n + np.asarray(data["channel"], dtype=int)[pos], np.full(edges, n + m)]
    cols = np.tile(np.arange(edges), 3)
    weights = np.r_[np.ones(2 * edges), np.asarray(data["cost"])[pos]]
    mat = coo_matrix((weights, (rows, cols)), shape=(n + m + 1, edges)).tocsc()
    ub = np.r_[np.ones(n), data["capacities"], data["budget"]]
    v = np.asarray(data["value"])[pos]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        res = milp(-v, integrality=1, bounds=Bounds(0, 1),
                   constraints=LinearConstraint(mat, -np.inf, ub),
                   options={"mip_rel_gap": 0., "time_limit": limit, "threads": 1,
                            "mip_feasibility_tolerance": 1e-9, "primal_feasibility_tolerance": 1e-9})
    if res.status not in (0, 1):
        # An all-zero choice is feasible. An infeasible or unbounded result is anomalous.
        raise RuntimeError(f"HiGHS P01 {res.status}: {res.message}")
    rows = _pack(data, pos, v) if res.x is None else pos[res.x > .5]
    upper = -res.mip_dual_bound if res.mip_dual_bound is not None and np.isfinite(res.mip_dual_bound) else None
    state = "OPTIMAL" if res.status == 0 else "TIME_LIMIT_FEASIBLE"
    if math.fsum(np.asarray(data["cost"])[rows]) > data["budget"] + 2 * math.ulp(float(data["budget"])):
        # A tolerance accepted by the solver must not loosen the cash limit.
        return _report(data, _pack(data, pos, v), "greedy_precision_repair",
                       highs_status=int(res.status), **stats)
    if reduced:
        _, upper, _, _ = _dual(data, pos, eligible, 0)
        if state == "OPTIMAL":
            state = "FEASIBLE"
    return _report(data, rows, "highs" if res.x is not None else "greedy_timeout",
                   state, upper, highs_status=int(res.status), **stats)


EXTRA = {"greedy": greedy}
