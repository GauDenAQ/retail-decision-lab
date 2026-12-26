"""Incremental policy experiment with a twelve-month cash-flow horizon."""

from __future__ import annotations

import math
import warnings
from collections import Counter

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from retail_lab.world import canonical

TITLE = "Mô phỏng chính sách hạn mức"
UNIT = "nghìn đồng / 12 tháng"
KPI = "Thu ròng tăng thêm sau tổn thất"
CONTROLS = {
    "capital_each": ["Vốn trên một hồ sơ (nghìn đồng)", 55.0, 0, 800, 5],
    "loss_each": ["Quỹ tổn thất trên hồ sơ (nghìn đồng)", 5.0, 0, 60, 0.5],
    "pd_shock": ["Hệ số PD khi chấm", 1.0, 0.5, 5, 0.1],
    "util_shock": ["Hệ số sử dụng khi chấm", 1.0, 0.5, 2, 0.1],
    "region_share": ["Trần tập trung mỗi vùng (%)", 31.0, 10, 100, 1],
}
DEFAULTS = dict(
    max_pd=0.066,
    min_surplus=2200.0,
    review_pct=2.0,
    max_ratio=2.6,
    low=0.20,
    high=0.55,
    capital_rate=0.12,
    margin=0.083,
    cost_equity=0.10,
    processing=9.0,
    review_cost=12.0,
    lgd=0.46,
    conversion=0.31,
    seconds=4.0,
    exact_limit=350,
    pd_bias=1.0,
    funding_shock=0.0,
)


def settings(cfg: dict) -> dict:
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    for k in [*DEFAULTS, *CONTROLS]:
        if not math.isfinite(c[k]) or c[k] < 0:
            raise ValueError(k)
    if (
        max(c[k] for k in ("max_pd", "capital_rate", "lgd", "conversion")) > 1
        or max(c["review_pct"], c["region_share"]) > 100
        or not 0 < c["low"] < c["high"]
    ):
        raise ValueError("invalid policy limits")
    return c


def generate(world: dict, cfg: dict) -> dict:
    w = canonical(world)
    c = settings(cfg)
    n = len(w["id"])
    offers = []
    profiles = []
    for i in range(n):
        old, inc, spend, risk, act = map(
            float, (w[k][i] for k in ("limit", "income", "spend", "risk", "activity"))
        )
        region = int(w["region"][i])
        eligible = old > 0 and inc - spend >= c["min_surplus"] and risk <= c["max_pd"]
        headroom = min(inc * c["max_ratio"] - old, (inc - spend) * 1.5)
        profiles.append(
            dict(
                old=old,
                income=inc,
                spend=spend,
                risk=risk,
                activity=act,
                region=region,
                segment=int(w["segment"][i]),
                eligible=eligible,
            )
        )
        if not eligible:
            continue
        for action in ("low", "high"):
            bump = c[action]
            increment = math.floor(old * bump / 100) * 100
            if increment <= 0 or increment > headroom:
                continue
            # Conditional drawn fraction q and draw probability on incremental exposure.
            u = min(0.96, 0.17 + 0.59 * act + 0.10 * bump)
            q = 0.27 + 0.37 * (spend / inc)
            pd = min(1.0, risk * (1 + 0.9 * bump) * c["pd_bias"])
            lgd = min(1.0, c["lgd"] + 0.07 * bump)
            drawn = increment * u * q
            ead = drawn + (increment - drawn) * c["conversion"]
            cap = ead * c["capital_rate"]
            loss = pd * lgd * ead
            net = drawn * c["margin"] - cap * c["cost_equity"] - c["processing"] - loss
            offers.append(
                dict(
                    id=i,
                    action=action,
                    limit=old + increment,
                    region=region,
                    u=u,
                    q=q,
                    pd=pd,
                    lgd=lgd,
                    drawn=drawn,
                    ead=ead,
                    capital=cap,
                    loss=loss,
                    net=net,
                )
            )
        # Value of identifying stale information. No assumed disbursement.
        info = 6 + 270 * risk + 5 * (1 - act)
        offers.append(
            dict(
                id=i,
                action="review",
                limit=old,
                region=region,
                capital=0.0,
                loss=0.0,
                net=info - c["review_cost"],
                info=info,
            )
        )
    capital = n * c["capital_each"]
    return dict(
        offers=offers,
        profiles=profiles,
        capital_cap=capital,
        loss_cap=n * c["loss_each"],
        region_cap=capital * c["region_share"] / 100,
        reviews=int(n * c["review_pct"] / 100),
    )


def _admit(d):
    for k in ("capital_cap", "region_cap", "loss_cap", "reviews"):
        if not math.isfinite(d[k]) or d[k] < 0:
            raise ValueError(k)
    if d["reviews"] != int(d["reviews"]):
        raise ValueError("reviews")
    seen = set()
    for o in d["offers"]:
        key = (o["id"], o["action"])
        if (
            key in seen
            or o["id"] < 0
            or o["region"] not in range(4)
            or o["action"] not in ("low", "high", "review")
            or not all(math.isfinite(o[k]) for k in ("capital", "loss", "net"))
            or min(o["capital"], o["loss"]) < 0
        ):
            raise ValueError("invalid offer")
        seen.add(key)


def _pack(data, indices):
    used = set()
    cap = loss = 0.0
    regional = Counter()
    reviews = 0
    chosen = []
    for j in indices:
        o = data["offers"][int(j)]
        i, r, k, l = o["id"], o["region"], o["capital"], o["loss"]
        if (
            i in used
            or o["net"] <= 0
            or cap + k > data["capital_cap"]
            or loss + l > data["loss_cap"]
            or regional[r] + k > data["region_cap"]
            or reviews + (o["action"] == "review") > data["reviews"]
        ):
            continue
        cap += k
        loss += l
        regional[r] += k
        reviews += o["action"] == "review"
        used.add(i)
        chosen.append(int(j))
    return sorted(chosen)


def _decision(data, js, method, status="FEASIBLE", bound=None, **extra):
    rows = [dict(id=data["offers"][j]["id"], offer=j) for j in js]
    obj = math.fsum(data["offers"][j]["net"] for j in js)
    return dict(
        rows=rows,
        objective=obj,
        status=status,
        method=method,
        bound=bound,
        gap=max(0.0, (bound - obj) / max(abs(obj), 1e-9)) if bound is not None else None,
        **extra,
    )


def baseline(data, cfg):
    """Tier guideline: low PD gets high band; middle PD low band; high PD review."""
    _admit(data)

    def priority(j):
        o = data["offers"][j]
        pd = o.get("pd", 1)
        tier = (
            0
            if (pd < 0.037 and o["action"] == "high") or (pd >= 0.037 and o["action"] == "low")
            else 1
        )
        return (tier, pd, -o["net"], j)

    candidates = sorted(range(len(data["offers"])), key=priority)
    return _decision(data, _pack(data, candidates), "tier")


def density(data, cfg):
    _admit(data)

    def rank(j):
        o = data["offers"][j]
        return (-o["net"] / max(50, o["capital"]), j)

    return _decision(data, _pack(data, sorted(range(len(data["offers"])), key=rank)), "density")


EXTRA = {"density": density}


def solve(data: dict, cfg: dict) -> dict:
    c = settings(cfg)
    greedy = density(data, cfg)
    tier = baseline(data, cfg)
    fallback = max([tier, greedy], key=lambda x: x["objective"])
    offers = data["offers"]
    size = len(offers)
    if not size:
        return _decision(data, [], "empty", "OPTIMAL", 0.0)
    if c["seconds"] == 0:
        return dict(fallback, status="TIME_LIMIT_FEASIBLE", method="fallback")
    customers = {k: j for j, k in enumerate(sorted({o["id"] for o in offers}))}
    n = len(customers)
    # Customer, capital, expected loss, reviews, four geographic caps.
    rows = []
    cols = []
    weights = []
    for j, o in enumerate(offers):
        for row, v in [
            (customers[o["id"]], 1),
            (n, o["capital"]),
            (n + 1, o["loss"]),
            (n + 2, int(o["action"] == "review")),
            (n + 3 + o["region"], o["capital"]),
        ]:
            if v:
                rows.append(row)
                cols.append(j)
                weights.append(v)
    A = coo_matrix((weights, (rows, cols)), shape=(n + 7, size)).tocsc()
    ub = np.r_[
        np.ones(n),
        data["capital_cap"],
        data["loss_cap"],
        data["reviews"],
        np.full(4, data["region_cap"]),
    ]
    obj = np.array([o["net"] for o in offers])
    exact = n <= c["exact_limit"]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        res = milp(
            -obj,
            integrality=int(exact),
            bounds=Bounds(0.0, 1.0),
            constraints=LinearConstraint(A, -np.inf, ub),
            options=dict(
                threads=1, time_limit=c["seconds"], mip_rel_gap=0.0, mip_feasibility_tolerance=1e-9
            ),
        )
    if res.status not in (0, 1):
        raise RuntimeError(f"HiGHS {res.status}: {res.message}")
    if res.x is None:
        return dict(
            fallback, status="TIME_LIMIT_FEASIBLE", method="fallback", highs_status=res.status
        )
    if res.status == 0:
        bound = float(-res.fun)
    else:
        dual = getattr(res, "mip_dual_bound", None)
        bound = float(-dual) if dual is not None and math.isfinite(dual) else None
    picks = _pack(data, np.lexsort((np.arange(size), -obj, -res.x)))
    best = max(
        [fallback, _decision(data, picks, "integer" if exact else "lp_repair")],
        key=lambda d: d["objective"],
    )
    value = best["objective"]
    status = "TIME_LIMIT_FEASIBLE" if res.status else "FEASIBLE"
    if exact and res.status == 0 and math.isclose(value, bound, abs_tol=1e-7, rel_tol=1e-11):
        status = "OPTIMAL"
    return dict(
        best,
        status=status,
        bound=bound,
        gap=max(0.0, bound - value) / max(1e-9, abs(value)) if bound is not None else None,
        relaxation=not exact,
        highs_status=res.status,
        limit_s=c["seconds"],
    )


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    c = settings(cfg)
    cap = loss = gain = reviews = 0
    by_segment = Counter()
    eligible = Counter(p["segment"] for p in data["profiles"] if p["eligible"])
    for row in decision["rows"]:
        o = data["offers"][row["offer"]]
        i = row["id"]
        profile = data["profiles"][i]
        if o["action"] == "review":
            reviews += 1
            gain += o["info"] * truth["sensitivity"][i] - c["review_cost"]
            continue
        by_segment[profile["segment"]] += 1
        inc = o["limit"] - profile["old"]
        drawn = min(1.0, o["u"] * truth["demand"][i] * c["util_shock"]) * o["q"] * inc
        ead = drawn + (inc - drawn) * c["conversion"]
        k = ead * c["capital_rate"]
        # Bias affects the prediction only. The simulator starts from unperturbed PD.
        pd = min(
            1.0, profile["risk"] * (1 + 0.9 * c[o["action"]]) * truth["default"][i] * c["pd_shock"]
        )
        el = pd * o["lgd"] * ead
        cap += k
        loss += el
        gain += (
            drawn * (c["margin"] - c["funding_shock"]) - c["cost_equity"] * k - c["processing"] - el
        )
    return dict(
        kpi=float(gain),
        reviews=reviews,
        increases=sum(by_segment.values()),
        realized_capital=cap,
        realized_loss=loss,
        excess_loss=max(0.0, loss - data["loss_cap"]),
        excess_capital=max(0.0, cap - data["capital_cap"]),
        rate_by_segment={str(k): by_segment[k] / n for k, n in eligible.items()},
    )


def candidates(data, decision, cfg):
    # Only requested reviews are candidates. A credit allocation never authorizes outreach.
    for row in decision["rows"]:
        o = data["offers"][row["offer"]]
        if o["action"] == "review":
            yield dict(
                id=o["id"],
                value=o["net"],
                cost=settings(cfg)["review_cost"],
                risk=0.0,
                label="Mời rà soát hồ sơ, không tự cấp tín dụng",
                expires=30,
            )


def explain(data, decision, cfg):
    chosen = {r["offer"] for r in decision["rows"]}

    def desc(o):
        return f"Hồ sơ {o['id']} · {dict(low='bậc thấp', high='bậc cao', review='chuyển xem xét')[o['action']]} · vốn {o['capital']:.1f}, EL {o['loss']:.1f}, ròng {o['net']:.1f} nghìn đồng"

    selected = desc(data["offers"][min(chosen)]) if chosen else "Không chọn hành động tăng thêm."
    rejected = "Không còn đề xuất khác."
    ids = {r["id"] for r in decision["rows"]}
    for j, o in enumerate(data["offers"]):
        if j not in chosen and (o["net"] <= 0 or o["id"] in ids):
            rejected = desc(o) + (
                " · không sinh lợi." if o["net"] <= 0 else " · đã chọn phương án khác cùng hồ sơ."
            )
            break
    else:
        if len(chosen) < len(data["offers"]):
            rejected = "Còn phương án chưa chọn. So sánh số dư từng giới hạn ở tệp đầu vào."
    return dict(selected=selected, rejected=rejected)
