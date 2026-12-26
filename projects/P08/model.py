"""Finite empirical portfolio LP. Each row of L is one equiprobable loss scenario."""

import math
import warnings
from itertools import product

import numpy as np
from scipy import sparse
from scipy.optimize import linprog

TITLE = "Phân bổ vốn theo rủi ro đuôi"
KPI = "Lợi nhuận đã trừ điểm phạt CVaR"
UNIT = "triệu đồng quy đổi / năm"
SIZES = dict(tiny=8, smoke=50, small=220, standard=800, stress=2500)
CONTROLS = {
    "penalty": ["Hệ số phạt CVaR", 0.45, 0, 2, 0.05],
    "correlation": ["Tương quan cú sốc khi chấm", 0.6, 0, 0.99, 0.05],
    "fee": ["Phí điều chuyển (%)", 0.38, 0, 5, 0.01],
    "alpha": ["Phân vị CVaR", 0.95, 0.5, 0.99, 0.01],
}
DEFAULTS = dict(
    fund=10000.0,
    train_corr=0.38,
    loss_limit=0.115,
    cell_max=0.10,
    product_max=0.47,
    region_max=0.37,
    min_short=0.42,
    seconds=10.0,
)


def shocks(r, n, corr, triples):
    # A common macro shock, region and product factors and independent shocks.
    p, t, g = np.asarray(triples).T
    systematic = r.normal(size=(n, 1))
    local = (
        r.normal(size=(n, 4))[:, g] + r.standard_normal((n, 3))[:, p] + r.normal(size=(n, len(g)))
    ) / math.sqrt(3)
    factor = math.sqrt(corr) * systematic + math.sqrt(1 - corr) * local
    severity = 0.009 + 0.007 * p + 0.004 * t + 0.0008 * g
    return np.clip(severity * np.exp(0.63 * factor - 0.63**2 / 2), 0.0001, 0.16)


def generate(world, cfg):
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    if not 0 < c["alpha"] < 1 or min(c[k] for k in DEFAULTS) < 0 or min(c["fee"], c["penalty"]) < 0:
        raise ValueError("invalid financial parameters")
    n = len(world["id"])
    if n < 1 or not 0 <= c["train_corr"] <= 1 or not 0 <= c["correlation"] <= 1:
        raise ValueError("invalid scenario count or correlation")
    keys = list(product(range(3), range(2), range(4)))
    before = np.array([0.038 + 0.017 * p + 0.011 * t + 0.0011 * g for p, t, g in keys])
    return dict(
        keys=keys,
        pre=before,
        loss=shocks(world["rng"], n, c["train_corr"], keys),
        old=np.ones(len(keys)) / len(keys),
        settings=c,
    )


def cvar(loss, alpha):
    x = np.asarray(loss)
    q = np.quantile(x, alpha, method="inverted_cdf")
    return float(q + np.maximum(x - q, 0).mean() / (1 - alpha))


def performance(data, w, loss):
    c = data["settings"]
    turnover = float(np.sum(np.abs(w - np.asarray(data["old"])))) / 2
    fee = c["fee"] * 0.01 * turnover * c["fund"]
    rates = loss @ w
    value = float((np.dot(data["pre"], w) - np.mean(rates)) * c["fund"] - fee)
    risk = cvar(rates, c["alpha"]) * c["fund"]
    return dict(
        kpi=value - c["penalty"] * risk,
        profit=value,
        cvar=risk,
        fee=fee,
        turnover=turnover,
        exceedance=float(np.mean(rates > c["loss_limit"])),
    )


def result(d, w, method, status="FEASIBLE", target=True):
    if w is None:
        return dict(rows=[], objective=None, status=status, gap=None, bound=None, method=method)
    v = performance(d, w, np.asarray(d["loss"]))["kpi"]
    exact = target and status == "OPTIMAL"
    return dict(
        rows=[dict(asset=j, weight=float(x)) for j, x in enumerate(w)],
        objective=v,
        method=method,
        status=status if target else "FEASIBLE",
        bound=v if exact else None,
        gap=0 if exact else None,
    )


def fits(d, w):
    c = d["settings"]
    p, t, r = np.asarray(d["keys"]).T
    return (
        max(w) <= c["cell_max"] + 1e-10
        and sum(w[t == 0]) >= c["min_short"] - 1e-10
        and max(np.asarray(d["loss"]) @ w) <= c["loss_limit"] + 1e-10
        and all(
            max(np.bincount(group, weights=w)) <= c[name] + 1e-10
            for group, name in ((p, "product_max"), (r, "region_max"))
        )
    )


def baseline(data, cfg):
    w = np.asarray(data["old"])
    if not fits(data, w):
        raise ValueError("Fixed allocation violates constraints, do not score it")
    return result(data, w, "fixed")


def _lp(d, lam, target=True):
    c = d["settings"]
    loss = np.asarray(d["loss"])
    n, m = loss.shape
    p, t, r = np.asarray(d["keys"]).T
    w0 = np.asarray(d["old"])
    # Order w | deviations | threshold | excesses
    upper = np.vstack(
        [*(p == j for j in range(3)), *(r == j for j in range(4)), -(t == 0).astype(float), loss]
    )
    rhs = np.r_[
        np.full(3, c["product_max"]),
        np.full(4, c["region_max"]),
        -c["min_short"],
        np.full(n, c["loss_limit"]),
    ]
    I = sparse.eye(m)
    matrix = sparse.bmat(
        [
            [sparse.csr_matrix(upper), None, None, None],
            [I, -I, None, None],
            [-I, -I, None, None],
            [sparse.csr_matrix(loss), None, -np.ones((n, 1)), -sparse.eye(n)],
        ],
        format="csc",
    )
    cost = np.r_[
        loss.mean(axis=0) - np.asarray(d["pre"]),
        np.full(m, 0.005 * c["fee"]),
        lam,
        np.full(n, lam / (n * (1 - c["alpha"]))),
    ]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        sol = linprog(
            cost,
            A_ub=matrix,
            b_ub=np.r_[rhs, w0, -w0, np.zeros(n)],
            A_eq=[np.r_[np.ones(m), np.zeros(m + 1 + n)]],
            b_eq=[1.0],
            bounds=[(0, c["cell_max"])] * m + [(0, None)] * (m + 1 + n),
            method="highs",
            options={"threads": 1, "time_limit": c["seconds"]},
        )
    if sol.status == 1 and fits(d, w0):
        return result(d, w0, "timeout_fixed", "TIME_LIMIT_FEASIBLE")
    if sol.status:
        return result(
            d, None, "lp", {1: "TIME_LIMIT_NO_SOLUTION", 2: "INFEASIBLE"}.get(sol.status, "ERROR")
        )
    return result(d, sol.x[:m], "cvar_lp" if target else "mean_lp", "OPTIMAL", target)


def solve(data, cfg):
    return _lp(data, data["settings"]["penalty"])


def mean_only(data, cfg):
    return _lp(data, 0, False)


EXTRA = {"mean_only": mean_only}


def evaluate(data, decision, truth, cfg):
    w = np.array([r["weight"] for r in decision["rows"]])
    losses = shocks(
        truth["rng"], max(1200, len(data["loss"])), data["settings"]["correlation"], data["keys"]
    )
    return performance(data, w, losses)


def explain(data, decision, cfg):
    rows = sorted(decision["rows"], key=lambda r: -r["weight"])

    def describe(r):
        p, t, g = data["keys"][r["asset"]]
        return f"Dòng {p}, kỳ {['ngắn', 'dài'][t]}, vùng {g}, tỷ trọng {r['weight']:.2%} so với {data['old'][r['asset']]:.2%} trước điều chuyển."

    return dict(selected=describe(rows[0]), rejected="Tỷ trọng thấp nhất. " + describe(rows[-1]))
