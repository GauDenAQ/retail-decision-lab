"""Forecast-only replenishment of synthetic machines. Money in thousands of VND."""

from __future__ import annotations

from math import fsum
from numbers import Integral

import numpy as np

TITLE = "Tồn quỹ và tiếp quỹ trên mạng ATM hư cấu"
KPI = "Âm tổng chi phí tiếp quỹ, giữ vốn và thiếu quỹ"
UNIT = "nghìn đồng / kỳ"
SIZES = {"tiny": 2, "smoke": 12, "small": 45, "standard": 180, "stress": 600}
CONTROLS = {
    "visits_pct": ["Suất tiếp quỹ trên 100 máy-ngày", 24, 0, 100, 1],
    "trip_cost": ["Chi phí mỗi lượt (nghìn đồng)", 25, 0, 200, 1],
    "holding": ["Giữ một bó một ngày (nghìn đồng)", 1, 0, 20, 1],
    "penalty": ["Chi phí thiếu một bó (nghìn đồng)", 12, 0, 150, 1],
    "stress_pct": ["Cầu khi chấm so với mức gốc (%)", 100, 0, 300, 5],
}
BUNDLE_K = 5000
INF = 10**16  # Above all finite costs in the documented input domain.


def _int(x, limit=10_000):
    if isinstance(x, bool) or not isinstance(x, Integral) or not 0 <= x <= limit:
        raise ValueError("Expected bounded nonnegative integer")
    return int(x)


def _list(values):
    if not isinstance(values, (list, tuple, np.ndarray)) or np.ndim(values) == 0:
        raise ValueError("Expected a sequence")
    return list(values)


def from_forecast(
    forecast,
    initial,
    capacities,
    visits,
    *,
    trip_cost=25,
    holding=1,
    penalty=12,
    terminal=None,
    ids=None,
):
    """Build a deterministic instance. Row order has no significance."""
    demand = [[_int(x) for x in _list(line)] for line in _list(forecast)]
    n = len(demand)
    horizon = len(demand[0]) if n else 0
    if n > 1024 or (n and not 1 <= horizon <= 31) or any(len(r) != horizon for r in demand):
        raise ValueError("Outside supported size or ragged demand")
    codes = list(range(n)) if ids is None else [_int(x, 2**31 - 1) for x in _list(ids)]
    caps = [_int(x, 128) for x in _list(capacities)]
    start = [_int(x) for x in _list(initial)]
    end = [0] * n if terminal is None else [_int(x) for x in _list(terminal)]
    if any(len(v) != n for v in (codes, caps, start, end)) or len(set(codes)) != n:
        raise ValueError("Misaligned data or repeated id")
    if any(max(x, y) > c for x, y, c in zip(start, end, caps)):
        raise ValueError("Stock above capacity")
    order = sorted(range(n), key=codes.__getitem__)
    fields = dict(ids=codes, forecast=demand, initial=start, capacities=caps, terminal=end)
    return dict(
        **{key: [vals[i] for i in order] for key, vals in fields.items()},
        visits=_int(visits, 10**9),
        trip_cost=_int(trip_cost),
        holding=_int(holding),
        penalty=_int(penalty),
        source="adapter",
    )


def _load(data):
    keys = (
        "forecast",
        "initial",
        "capacities",
        "visits",
        "trip_cost",
        "holding",
        "penalty",
        "terminal",
        "ids",
    )
    if not isinstance(data, dict) or not all(k in data for k in keys):
        raise ValueError("Missing planning fields")
    # A clean copy also fixes the id order for all tie breaks.
    return from_forecast(**{key: data[key] for key in keys})


def _rate(cfg, name):
    val = cfg.get(name, CONTROLS[name][1])
    if isinstance(val, float) and val.is_integer():
        val = int(val)
    return _int(val, CONTROLS[name][3])


def _season(days):
    return np.array([1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74])[days % 7] * np.where(
        days % 14 == 3, 1.45, 1.0
    )


def generate(world, cfg):
    """Synthetic history through day -1. Delayed observations are not visible."""
    n = len(world["id"])
    if (
        n > 1024
        or np.asarray(world["id"]).dtype.kind not in "iu"
        or not np.array_equal(np.sort(world["id"]), np.arange(n))
    ):
        raise ValueError("Invalid synthetic machine ids")
    if "n" in cfg and cfg["n"] != n:
        raise ValueError("Mismatched population")
    tiny = cfg.get("profile") == "tiny"
    horizon = 3 if tiny else 14
    rng = world["rng"]
    # Generate in canonical order. No customer attributes are mapped to machines.
    rates = rng.uniform(0.45, 1.7, size=n) if tiny else rng.uniform(2.2, 7.4, size=n)
    caps = rng.integers(2, 5, n) if tiny else rng.integers(15, 40, n)
    initial = rng.integers(0, caps + 1)
    days = np.arange(-42, 0)
    hist = rng.poisson(rates[:, None] * _season(days))
    lag = rng.choice([0, 1, 3], size=hist.shape, p=[0.8, 0.15, 0.05])
    visible = ((days + lag) < 0) & (rng.random(hist.shape) >= 0.03)
    # Avoid recording unavailable amounts. -1 denotes an unknown observation.
    known = np.where(visible, hist, -1)
    count = visible.sum(axis=1)
    adjusted = np.where(visible, hist, 0) / _season(days)
    base = np.array([fsum(row) for row in adjusted]) / np.maximum(count, 1)
    rate = np.where(count, base, 0.0)
    by_phase = known.reshape(n, 3, 14)
    # Shrink the three repeats toward the calendar-adjusted individual average.
    plan = (
        (np.maximum(by_phase, 0).sum(axis=1) + 2 * rate[:, None] * _season(np.arange(14)))
        / ((by_phase >= 0).sum(axis=1) + 2)
    )[:, :horizon]
    forecast = np.floor(plan + 0.5).astype(int)
    end = np.minimum(caps, np.floor(rate + 0.5).astype(int))
    data = from_forecast(
        forecast,
        initial,
        caps,
        n * horizon * _rate(cfg, "visits_pct") // 100,
        terminal=end,
        **{k: _rate(cfg, k) for k in ("trip_cost", "holding", "penalty")},
    )
    data.update(source="simulation", history=known.tolist(), cutoff=-1, first_day=-42)
    return data


def _book(data, rows):
    """Convert committed appointments to a target calendar before observing demand."""
    n = len(data["ids"])
    horizon = len(data["forecast"][0]) if n else 0
    targets = np.zeros((n, horizon), dtype=np.int64)
    where = {code: i for i, code in enumerate(data["ids"])}
    if not isinstance(rows, list) or len(rows) > data["visits"]:
        raise ValueError("Too many trips or invalid calendar")
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "day", "target"}:
            raise ValueError("Invalid appointment")
        i = where.get(_int(row["id"], 2**31 - 1))
        day = _int(row["day"], horizon - 1)
        if i is None or targets[i, day] != 0:
            raise ValueError("Unknown machine or duplicate visit")
        target = _int(row["target"], data["capacities"][i])
        if target == 0:
            raise ValueError("Zero is a nonvisit")
        targets[i, day] = target
    return targets


def _replay(d, target, demand):
    n, horizon = target.shape
    now = np.array(d["initial"], dtype=np.int64)
    idle = lost = delivered = failures = empty = 0
    for day in range(horizon):
        incoming = np.maximum(target[:, day] - now, 0)
        delivered += int(incoming.sum())
        empty += int(((target[:, day] > 0) & (incoming == 0)).sum())
        now += incoming
        ask = demand[:, day]
        failures += int((now < ask).sum())
        lost += int(np.maximum(ask - now, 0).sum())
        now = np.maximum(now - ask, 0)
        idle += int(now.sum())
    trips = int(np.count_nonzero(target))
    residual = int(np.maximum(np.asarray(d["terminal"]) - now, 0).sum())
    transport = trips * d["trip_cost"]
    carrying = idle * d["holding"]
    failure_cost = lost * d["penalty"]
    terminal_cost = residual * d["penalty"]
    total = int(demand.sum())
    served = total - lost
    if sum(d["initial"]) + delivered != served + int(now.sum()):
        raise ArithmeticError("Inventory conservation failed")
    return dict(
        kpi=-(transport + carrying + failure_cost + terminal_cost),
        trips=trips,
        empty_trips=empty,
        transport_k=transport,
        holding_k=carrying,
        shortage_cost_k=failure_cost,
        terminal_cost_k=terminal_cost,
        terminal_shortfall_bundles=residual,
        demand_bundles=total,
        delivered_bundles=delivered,
        final_bundles=int(now.sum()),
        shortage_bundles=lost,
        shortage_k=BUNDLE_K * lost,
        machine_days_short=failures,
        idle_bundle_days=idle,
        average_idle_k=BUNDLE_K * idle / max(horizon, 1),
        fill_rate=served / total if total else None,
    )


def replay(data, decision, demand):
    """Execute a fixed plan under any supplied nonnegative demand trajectory."""
    d = _load(data)
    targets = _book(d, decision["rows"])
    if not isinstance(demand, (tuple, list, np.ndarray)) or len(demand) != len(data["ids"]):
        raise ValueError("Wrong number of demand rows")
    by_id = dict(zip(data["ids"], demand))
    obs = [[_int(x, 10**8) for x in _list(by_id[key])] for key in d["ids"]]
    if any(len(row) != targets.shape[1] for row in obs):
        raise ValueError("Incomplete demand")
    return _replay(d, targets, np.asarray(obs, dtype=np.int64).reshape(targets.shape))


def _answer(d, rows, exact=False, expected=None):
    rows.sort(key=lambda item: (item["day"], item["id"]))
    y = _book(d, rows)
    score = _replay(d, y, np.asarray(d["forecast"], dtype=np.int64).reshape(y.shape))["kpi"]
    if expected is not None and expected != score:
        raise ArithmeticError("Reconstructed policy differs from computed optimum")
    return dict(
        rows=rows,
        objective=score,
        status="OPTIMAL" if exact else "FEASIBLE",
        bound=score if exact else None,
        gap=0 if exact else None,
    )


def _allocate(cost, limit):
    """Min-plus convolution. Each row prices a particular ATM for each trip count."""
    n, width = cost.shape
    limit = min(limit, n * (width - 1))
    best = np.full(limit + 1, INF, dtype=np.int64)
    best[0] = 0
    trace = np.zeros((n, limit + 1), dtype=np.int16)
    for i, local in enumerate(cost):
        last = min((i + 1) * (width - 1), limit)
        left = np.pad(best[: last + 1], (width - 1, 0), constant_values=INF)
        # Each view row j contains the previous exact costs for j, j-1, ..., j-width+1.
        options = np.lib.stride_tricks.sliding_window_view(left, width)[:, ::-1] + local
        choices = options.argmin(axis=1)
        trace[i, : last + 1] = choices
        best[: last + 1] = np.minimum(options[np.arange(last + 1), choices], INF)
    left = int(best.argmin())
    result = int(best[left])
    counts = np.zeros(n, dtype=int)
    for i in reversed(range(n)):
        counts[i] = trace[i, left]
        left -= int(counts[i])
    return result, counts


def _periodic_profiles(d, max_trips):
    """For each frequency, find the best phase of a cyclic, equally spaced full refill."""
    demand = np.array(d["forecast"], dtype=np.int64)
    n, horizon = demand.shape
    caps = np.asarray(d["capacities"])
    starts = np.asarray(d["initial"])
    end = np.asarray(d["terminal"])
    costs = np.empty((n, max_trips + 1), dtype=np.int64)
    choices = np.empty((n, max_trips + 1, horizon), dtype=bool)
    for k in range(max_trips + 1):
        base = np.zeros(horizon, dtype=bool)
        if k:
            base[np.arange(k) * horizon // k] = True
        # All distinct rotations, including rotations wrapping around the horizon.
        masks = np.unique(
            base[(np.arange(horizon)[:, None] - np.arange(horizon)) % horizon], axis=0
        )
        values = np.full((len(masks), n), k * d["trip_cost"], dtype=np.int64)
        stock = starts
        for day, q in enumerate(demand.T):
            stock = np.where(masks[:, day, None], caps, stock) - q
            values += d["penalty"] * np.maximum(-stock, 0)
            stock = np.maximum(stock, 0)
            values += d["holding"] * stock
        values += d["penalty"] * np.maximum(end - stock, 0)
        phase = values.argmin(axis=0)
        costs[:, k] = values[phase, np.arange(n)]
        costs[caps == 0, k] = INF if k else values[0, caps == 0]
        choices[:, k] = masks[phase]
    return costs, choices


def baseline(data, cfg):
    d = _load(data)
    if not d["ids"]:
        return _answer(d, [])
    k = min(d["visits"], len(d["forecast"][0]))
    costs, choices = _periodic_profiles(d, k)
    total, counts = _allocate(costs, d["visits"])
    rows = [
        dict(id=d["ids"][i], day=int(day), target=d["capacities"][i])
        for i, visits in enumerate(counts)
        for day in np.flatnonzero(choices[i, visits])
    ]
    return _answer(d, rows, expected=-total)


def _intervals(d):
    """Savings relative to no orders, for every potential replenishment interval."""
    demand = np.asarray(d["forecast"], dtype=np.int64)
    n, horizon = demand.shape
    s = np.asarray(d["initial"])
    caps = np.asarray(d["capacities"])
    p, h = d["penalty"], d["holding"]
    start = np.empty((horizon, n), dtype=np.int64)
    unserved = np.empty((horizon + 1, n), dtype=np.int64)
    reference = np.zeros(n, dtype=np.int64)
    for day, q in enumerate(demand.T):
        start[day] = s
        unserved[day] = np.maximum(q - s, 0)
        s = np.maximum(s - q, 0)
        reference += h * s
    unserved[horizon] = np.maximum(np.asarray(d["terminal"]) - s, 0)
    reference += p * unserved.sum(axis=0)
    gain = np.zeros((horizon, horizon + 1, n), dtype=np.int64)
    target = np.zeros_like(gain, dtype=np.int16)
    for day in range(horizon):
        room = caps - start[day]
        acc = np.full(n, -d["trip_cost"], dtype=np.int64)
        for t in range(day, horizon + 1):
            marginal = p - h * (t - day)
            if marginal > 0:
                units = np.minimum(room, unserved[t])
                room -= units
                acc += marginal * units
            # A last interval includes the terminal reserve as an extra pseudo-demand.
            end = min(t + 1, horizon)
            gain[day, end] = acc
            target[day, end] = caps - room
    return reference, gain, target


def _policies(d, max_trips):
    """Exact local trip frontiers by weighted, disjoint time intervals."""
    reference, gain, target = _intervals(d)
    horizon, _, n = gain.shape
    savings = np.full((horizon + 1, max_trips + 1, n), -INF, dtype=np.int64)
    savings[:, 0, :] = 0
    edge = np.zeros_like(savings, dtype=np.int16)
    for t in reversed(range(horizon)):
        for k in range(1, min(max_trips, horizon - t) + 1):
            # A nonpositive interval is dominated by skipping its trip.
            best = savings[t + 1, k].copy()
            for end in range(t + 1, horizon - k + 2):
                profit = gain[t, end]
                tail = savings[end, k - 1]
                score = profit + tail
                better = (profit > 0) & (tail >= 0) & (score > best)
                best[better] = score[better]
                edge[t, k, better] = end
            savings[t, k] = best
    return np.minimum(INF, reference[:, None] - savings[0].T), edge, target


def solve(data, cfg):
    d = _load(data)
    if not d["ids"]:
        return _answer(d, [], exact=True)
    horizon = len(d["forecast"][0])
    costs, edge, target = _policies(d, min(horizon, d["visits"]))
    total, counts = _allocate(costs, d["visits"])
    rows = []
    for i, k in enumerate(counts):
        t = 0
        while k:
            end = int(edge[t, k, i])
            if not end:
                t += 1
                continue
            rows.append(dict(id=d["ids"][i], day=t, target=int(target[t, end, i])))
            t = end
            k -= 1
    return _answer(d, rows, exact=True, expected=-total)


def buffered(data, cfg):
    """Stress comparator: keep the same visits but add two bundles of headroom."""
    d = _load(data)
    calendar = solve(d, {})["rows"]
    caps = dict(zip(d["ids"], d["capacities"]))
    for row in calendar:
        row["target"] = min(row["target"] + 2, caps[row["id"]])
    return _answer(d, calendar)


EXTRA = {"buffered": buffered}


def evaluate(data, decision, truth, cfg):
    """Score only. The random draw does not depend on any action or action count."""
    d = _load(data)
    n = len(d["ids"])
    if not n:
        return replay(data, decision, [])
    h = len(d["forecast"][0])
    forecast = np.asarray(d["forecast"], dtype=float)
    # Generate from historical aggregates, never from a forecast being assessed.
    # Adapters have no history. Use replay() with explicit scenarios for those.
    if data.get("source") != "simulation":
        raise ValueError("Use replay for an external forecast")
    index = np.argsort(data["ids"])
    past = np.asarray(data["history"], dtype=float)[index]
    if past.shape != (n, 42) or not np.isfinite(past).all():
        raise ValueError("Expect a 42-day public history")
    count = (past >= 0).sum(axis=1, keepdims=True)
    average = np.maximum(past, 0).sum(axis=1, keepdims=True) / np.maximum(count, 1)
    last = past[:, -7:]
    recent = np.maximum(last, 0).sum(axis=1, keepdims=True) / np.maximum(
        (last >= 0).sum(axis=1, keepdims=True), 1
    )
    rng = truth["rng"]
    common = rng.lognormal(-0.5 * 0.19**2, 0.19, size=(1, h))
    local = rng.lognormal(-0.5 * 0.14**2, 0.14, size=(n, 1))
    seasonal = _season(np.arange(h)) / _season(np.arange(14)).mean()
    rate = (
        (0.75 * average + 0.25 * recent)
        * seasonal
        * common
        * local
        * _rate(cfg, "stress_pct")
        / 100
    )
    demand = rng.poisson(rate)
    metrics = _replay(d, _book(d, decision["rows"]), demand)
    metrics.update(
        forecast_mae=float(np.abs(demand - forecast).mean()),
        constant_mae=float(np.abs(demand - average).mean()),
    )
    return metrics


def explain(data, decision, cfg):
    rows = decision["rows"]
    d = _load(data)
    if not rows:
        return {
            "selected": f"Lịch trống có chi phí dự báo {-decision['objective']} nghìn đồng.",
            "rejected": (
                "Không có suất tiếp quỹ."
                if not d["visits"]
                else f"Không dùng lượt nào trong {d['visits']} suất. Khi hòa điểm, ưu tiên ít chuyến."
            ),
        }
    first = rows[0]
    counter = replay(d, {"rows": rows[1:]}, d["forecast"])["kpi"]
    i = d["ids"].index(first["id"])
    diff = decision["objective"] - counter
    return {
        "selected": (
            f"Máy {first['id']} ngày {first['day']} đặt mức {first['target']} bó, "
            f"sức chứa {d['capacities'][i]} bó. Đã dùng {len(rows)}/{d['visits']} chuyến."
        ),
        "rejected": (
            f"Bỏ riêng lượt này và giữ nguyên lịch còn lại cho chi phí {-counter} nghìn đồng, "
            f"chênh {diff:+d} nghìn đồng so với lịch đang xét."
        ),
    }
