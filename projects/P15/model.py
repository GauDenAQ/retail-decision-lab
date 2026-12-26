"""Choose one warning threshold before the scoring week. No live actions."""

from __future__ import annotations

import numpy as np

from .simulation import first_breach, make_accounts

TITLE = "Cảnh báo sớm thiếu hụt số dư tuần tới"
UNIT = "điểm cảnh báo / 7 ngày"
KPI = "Điểm tăng thêm so với không cảnh báo"
SIZES = dict(tiny=3, smoke=24, small=120, standard=600, stress=2400)
CONTROLS = {
    "fixed_k": ["Ngưỡng số dư cố định (nghìn đồng)", 500, 0, 20000, 50],
    "miss_points": ["Phạt bỏ sót (điểm)", 5, 0, 20, 1],
    "false_points": ["Phạt báo nhầm (điểm)", 2, 0, 20, 1],
    "shock_pct": ["Chi ngoài dự kiến mỗi ngày (% chi chuẩn)", 0, -100, 300, 10],
}
GRID = (10, 20, 30, 40, 50, 70, 90)


def settings(cfg: dict) -> dict:
    p = {}
    for name, (_, default, lo, hi, _) in CONTROLS.items():
        value = cfg.get(name, default)
        if type(value) not in (float, int) or not lo <= value <= hi or value != int(value):
            raise ValueError(name)
        p[name] = int(value)
    return p


def generate(world: dict, cfg: dict) -> dict:
    settings(cfg)
    return make_accounts(world)


def _accounts(data: dict, cfg: dict) -> list[dict]:
    if type(data["accounts"]) is not list:
        raise ValueError("Expected account records")
    rows = sorted(data["accounts"], key=lambda row: row["id"])
    if len(rows) != cfg.get("n", len(rows)):
        raise ValueError("account count")
    for i, a in enumerate(rows):
        if type(a["id"]) is not int or a["id"] != i or type(a["consent"]) is not bool:
            raise ValueError("account id or consent")
        if type(a["recent"]) is not int or not 0 <= a["recent"] <= 3:
            raise ValueError("recent signals")
        if type(a["scale"]) is not int or not 0 < a["scale"] <= 10**8:
            raise ValueError("scale")
        if any(type(a[k]) is not list for k in ("balance", "plan", "known", "residual")):
            raise ValueError("Expected weekly records")
        if len(a["known"]) != 12 or len(a["residual"]) != 12:
            raise ValueError("history length")
        if len(a["plan"]) != 13 or len(a["balance"]) != 13:
            raise ValueError("weekly length")
        if any(type(value) is not int for value in a["balance"]):
            raise ValueError("opening balances must be integers")
        for series in a["plan"] + [x for x in a["residual"] if x is not None]:
            if type(series) is not list or len(series) != 7 or any(type(v) is not int for v in series):
                raise ValueError("Expected seven integer amounts")
        for w, day in enumerate(a["known"]):
            if type(day) is not int or not (w - 11) * 7 <= day <= 10000:
                raise ValueError("week cannot be reported before closing")
            if (day > 0) != (a["residual"][w] is None):
                raise ValueError("unknown residual must be absent")
    return rows


def _integer_array(values: list, shape: tuple, low=-10**8) -> np.ndarray:
    if not values:
        return np.empty(shape, dtype=np.int64)
    result = np.asarray(values)
    if result.shape != shape or result.dtype.kind not in "iu":
        raise ValueError("wrong count or noninteger currency")
    if (result < low).any() or (result > 10**8).any():
        raise ValueError("amount out of range")
    return result.astype(np.int64, copy=False)


def signals(accounts: list[dict]) -> dict:
    """Replay each origin. An expired week is not a usable week until reported."""
    n = len(accounts)
    balances = _integer_array([a["balance"] for a in accounts], (n, 13), low=0)
    plan = _integer_array([a["plan"] for a in accounts], (n, 13, 7))
    residual = _integer_array(
        [[r if r is not None else [0] * 7 for r in a["residual"]] for a in accounts],
        (n, 12, 7),
    )
    known = np.asarray([a["known"] for a in accounts], dtype=int).reshape(n, 12)
    allowed = np.asarray([a["consent"] and a["recent"] < 2 for a in accounts], dtype=bool)
    centre = balances[:, 8:, None] + plan[:, 8:].cumsum(axis=2)
    err = residual.cumsum(axis=2)
    central_short = centre.min(axis=2) < 0
    available = np.zeros((n, 5), dtype=int)
    hits = np.zeros((n, 5), dtype=int)
    for column, week in enumerate(range(8, 13)):
        usable = known[:, :week] <= (week - 12) * 7
        paths = centre[:, column, None, :] + err[:, :week]
        available[:, column] = usable.sum(axis=1)
        hits[:, column] = (usable & (paths.min(axis=2) < 0)).sum(axis=1)
    # With no complete history, rely on one deterministic scheduled path.
    hits = np.where(available > 0, hits, central_short.astype(int))
    available = np.maximum(available, 1)
    labels = (centre[:, :4] + err[:, 8:]).min(axis=2) < 0
    labeled = known[:, 8:] <= 0
    return dict(
        hits=hits, total=available, planned=central_short, opening=balances[:, 8:],
        allowed=allowed, labels=labels, labeled=labeled,
    )


def flags(s: dict, p: dict, policy: str, q: int | None) -> np.ndarray:
    if policy == "fixed":
        active = s["opening"] <= p["fixed_k"]
    elif policy == "planned":
        active = s["planned"]
    elif q == 0:
        active = np.zeros_like(s["planned"])
    else:
        # Nearest rank is negative iff at least ceil(q * count / 100) paths breach.
        active = 100 * s["hits"] >= q * s["total"]
    return active & s["allowed"][:, None]


def _fit(data: dict, cfg: dict, policy: str, cache: bool = True) -> dict:
    p = settings(cfg)
    accounts = _accounts(data, cfg)
    options = (0, *GRID) if policy == "quantile" else (None,)
    prepared = signals(accounts) if cache else None
    records = []
    best = None
    for q in options:
        s = prepared if prepared is not None else signals(accounts)
        proposal = flags(s, p, policy, q)
        valid = proposal[:, :4] & s["labeled"]
        count = int(valid.sum())
        tp = int((valid & s["labels"]).sum())
        value = 10 * (p["miss_points"] * tp - p["false_points"] * (count - tp)) - 2 * count
        records.append(dict(q=q, score=value / 10, alerts=count, true_hits=tp))
        key = (value, -count)
        if best is None or key > best[0]:
            best = key, q, proposal[:, 4]
    (value, _), chosen, mask = best
    exact = policy == "quantile"
    return dict(
        policy=policy, q=chosen, objective=value / 10, validation=records,
        rows=[dict(id=int(i), day=0) for i in np.flatnonzero(mask)],
        status="OPTIMAL" if exact else "FEASIBLE",
        gap=0.0 if exact else None, bound=value / 10 if exact else None,
    )


def baseline(data: dict, cfg: dict) -> dict:
    return _fit(data, cfg, "fixed")


def planned(data: dict, cfg: dict) -> dict:
    return _fit(data, cfg, "planned")


EXTRA = {"planned": planned}


def solve(data: dict, cfg: dict) -> dict:
    return _fit(data, cfg, "quantile")


def calibration(pred: np.ndarray, yes: np.ndarray) -> dict:
    """Five fixed probability intervals, inclusive at one."""
    if not len(pred):
        return dict(n=0, brier=None, ece=None)
    groups = np.minimum(4, (5 * pred).astype(int))
    error = 0.0
    for key in range(5):
        here = groups == key
        if here.any():
            error += abs(float((pred[here] - yes[here]).sum()))
    return dict(n=len(pred), brier=float(np.mean((pred - yes) ** 2)), ece=error / len(pred))


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    p = settings(cfg)
    accounts = _accounts(data, cfg)
    s = signals(accounts)
    first = first_breach(accounts, truth, p["shock_pct"])
    alarm = np.zeros(len(first), dtype=bool)
    alarm[[r["id"] for r in decision["rows"]]] = True
    event = first > 0
    tp = alarm & event
    skipped = ~alarm & event
    warned, hit = int(alarm.sum()), int(tp.sum())
    eligible = s["allowed"]
    population = int(eligible.sum())
    historical = s["labeled"] & eligible[:, None]
    base_rate = float(s["labels"][historical].mean()) if historical.any() else 0.5
    risk = s["hits"][eligible, 4] / s["total"][eligible, 4]
    gain = 10 * (hit * p["miss_points"] - (warned - hit) * p["false_points"]) - 2 * warned
    return dict(
        kpi=gain / 10, alerts=warned, eligible=population, shortages=int(event.sum()),
        true_alerts=hit, false_alerts=warned - hit, missed=int(skipped.sum()),
        missed_eligible=int((skipped & eligible).sum()),
        missed_ineligible=int((event & ~eligible).sum()),
        lead_days=float(first[tp].mean()) if hit else None,
        late_notice_day1=int((tp & (first == 1)).sum()),
        precision=hit / warned if warned else None,
        alerts_per_100=100 * warned / population if population else None,
        nuisance_points=warned / 5,
        empirical=calibration(risk, event[eligible]),
        constant=calibration(np.full(population, base_rate), event[eligible]),
    )


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    s = signals(_accounts(data, cfg))
    chosen = {row["id"] for row in decision["rows"]}

    def why(i: int) -> str:
        if not s["allowed"][i]:
            return f"Tài khoản {i} thiếu đồng ý hoặc đã nhận từ hai thông báo gần đây."
        if decision["policy"] == "fixed":
            return f"Tài khoản {i} có {s['opening'][i, 4]} nghìn, ngưỡng {settings(cfg)['fixed_k']}."
        if decision["policy"] == "planned":
            return f"Tài khoản {i} có đường dự kiến âm = {bool(s['planned'][i, 4])}."
        if not decision["q"]:
            return "Quy tắc không cảnh báo có điểm hiệu chỉnh tốt nhất hoặc hòa và ít báo hơn."
        return (
            f"Tài khoản {i} có {s['hits'][i, 4]}/{s['total'][i, 4]} kịch bản âm, "
            f"ngưỡng cảnh báo {decision['q']}%."
        )

    rejected = next((i for i in range(len(s["allowed"])) if i not in chosen), None)
    return dict(
        selected=why(min(chosen)) if chosen else "Không có cảnh báo.",
        rejected=why(rejected) if rejected is not None else "Không có tài khoản bị loại.",
    )
