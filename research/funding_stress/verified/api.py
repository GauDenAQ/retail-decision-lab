"""Application path for frozen base plans, with independent economic reconstruction."""
import math
import numpy as np
from scipy.special import ndtri
from threadpoolctl import threadpool_limits

from .. import BUFFER, HORIZON, NOTICE, SCENES, SEEDS
from ..dates import p, prepare, require, signature, target
from ..bridge.cost import analyze, BP
from ..menu.batch import measure as _legacy_measure
from ..study import clean
from .contract import check_seed, exact, pinned, published


def bridge(supply, need, buffer):
    """Nonnegative base ledger only. Reject open, signed or nonfinite cash books."""
    require(type(buffer) in (float, int) and 0 <= buffer <= float(np.finfo(float).max)
            and math.isfinite(buffer), "Đệm phải hữu hạn và không âm")
    for a in (supply, need):
        require(type(a) is np.ndarray and a.dtype.kind in "iuf"
                and np.isfinite(a).all() and (a >= 0).all(), "Sổ gốc không hợp lệ")
    require(supply.ndim == 2 and min(supply.shape) > 0 and need.shape == supply.shape[1:],
            "Kích thước sổ")
    require((supply[:, -1] == 0).all() and need[-1] == 0, "Chưa đóng sổ")
    with np.errstate(over="raise", invalid="raise"):
        deficit = np.maximum(need.astype(float) - supply.astype(float), 0.)
        residual = np.maximum(deficit - float(buffer), 0.)
        peak = residual.max(axis=1)
        # Atoms can straddle the last tenth. Use the lower boundary of that tenth.
        k = (9 * len(peak)) // 10
        cut = np.partition(peak, k)[k]
        tail = cut + 10 * np.maximum(peak - cut, 0.).mean()
        result = dict(bridge_k=float(deficit.max(axis=1).mean()),
                      gap_k=float(peak.mean()), tail90_k=float(tail),
                      days_short=float((residual > 1e-6).sum(axis=1).mean()),
                      breach_rate=float((peak > 1e-6).mean()),
                      shortage_k_days=float(residual.sum(axis=1).mean()))
    require(all(math.isfinite(v) for v in result.values()), "Sổ vượt miền số")
    return result


def _rebuild(q, due, future, rows):
    """Rebuild economic value and stock from actual choices, never from a supplied score."""
    curve, rho, starts, lag = SCENES["base"]
    require(lag == 0 and BUFFER == .02, "Khác giao thức cơ sở")
    total = int(q.cents.sum()) / 100
    needs = target(total, starts)
    v = np.sqrt(rho) * future.common[:, None] + np.sqrt(1-rho) * future.individual
    z = np.vstack((v, -v))
    prior = z < ndtri(future.base)
    funded = np.zeros((len(z), HORIZON))
    benefit, idle, bonus, shift = np.zeros((4, len(z)))
    contacts = 0
    days = np.arange(HORIZON)
    for t, months in enumerate(p.TERMS):
        offers = {a["group"]: a["bp"] for a in rows if a["months"] == months}
        if not offers:
            continue
        index = np.flatnonzero(np.isin(q.group, list(offers)))
        contacts += len(index)
        bp = np.array([offers[g] for g in q.group[index]])
        duration = q.days[index, t]
        start = due[index]
        A = q.cents[index] / 100
        I = np.minimum(.21 * q.cents[index], q.balance[index]) / 100
        prob = 1 - (1-future.base[index]) * np.exp(-future.slope[index] * p.FIT[t] * bp)
        accepted = z[:, index] < ndtri(prob)
        require(np.all(accepted | ~prior[:, index]), "Tái tục không đơn điệu")
        added = accepted & ~prior[:, index]
        active = (start[:, None] <= days) & (days < (start+duration)[:, None])
        net = added * (A-I)
        stock = net @ active
        funded += stock
        full = net @ duration
        require(np.allclose(stock.sum(axis=1), full, atol=1e-4, rtol=1e-12),
                "Sai bảo toàn vốn-ngày")
        matched = np.minimum(stock, needs[t]).sum(axis=1)
        benefit += curve[t] * matched / p.DEN
        idle += 25 * (full-matched) / p.DEN
        bonus += accepted @ (A * bp * duration) / p.DEN
        shift += added @ (I * 60 * duration) / p.DEN
    risk = bridge(funded, needs.sum(axis=0), float(total * BUFFER))
    score = float((benefit - idle - bonus - shift - .4 * contacts).mean())
    require(math.isfinite(score), "Điểm không hữu hạn")
    return dict(score_k=score, **risk)


def _checked(case):
    """Internal only. Caller must pass the authenticated snapshot from pinned()."""
    a, m, b = case["main"], case["menu"], case["bridge"]
    # Only bounded, previously published price vectors reach the verification search.
    fresh = _legacy_measure(a, m["plans"])
    exact(m, fresh, "menu")
    ids, q, due, truth = prepare(a["seed"])
    require(signature(ids,q,due) == a["input_sha256"], "Sai hồ sơ gốc")
    f = p.future(truth, ids, q)
    rows = {k: plan["rows"] for k, plan in m["plans"].items()}
    rows.update({k+"20": a["decisions"][k]["rows"] for k in m["plans"]})
    keep = _rebuild(q, due, f, [])
    require(keep["score_k"] == 0 and abs(keep["shortage_k_days"]-b["keep_k_days"]) < 4e-6,
            "Sai mốc giữ nguyên")
    output = {}
    for name, offers in rows.items():
        actual = _rebuild(q, due, f, offers)
        for field, value in actual.items():
            if field != "shortage_k_days":
                require(abs(value-fresh["base"][name][field]) < 1e-7, f"Sai {name}.{field}")
            if field in b["methods"][name]:
                tol = 1e-6 if field == "shortage_k_days" else 1e-7
                require(abs(value-b["methods"][name][field]) < tol, f"Sai sổ {name}.{field}")
        output[name] = {k: actual[k] for k in b["methods"][name]}
        # Apply the published rounding only after checking raw values.
        output[name]["score_k"] = round(actual["score_k"], 8)
    return dict(seed=a["seed"], methods=output, keep_k_days=keep["shortage_k_days"], notice=NOTICE)


def _view(row, bp):
    methods = {}
    for name, result in row["methods"].items():
        adjustment = (row["keep_k_days"] - result["shortage_k_days"]) * bp / p.DEN
        methods[name] = dict(**result, adjustment_vs_keep_k=adjustment,
                             score_vs_keep_k=result["score_k"] + adjustment)
    effects = {}
    for key, suffix in (("fixed", "20"), ("full", "")):
        effects[key] = (methods["dated"+suffix]["score_vs_keep_k"]
                        - methods["bucket"+suffix]["score_vs_keep_k"])
    return clean(dict(row, scenario="base", surcharge_bp=bp, methods=methods,
                      dated_minus_bucket_k=effects, unit="nghìn đồng trên toàn kỳ",
                      scope="Hậu kiểm lịch đã chốt, giữ nguyên có điểm 0. Không tối ưu lại."))


def _reference(main):
    require(type(main) is dict, "Thiếu hồ sơ chính")
    seed = main.get("seed")
    check_seed(seed)
    reference = published(seed)
    exact(main, reference["main"], "main")
    return reference


def measure(row, supplied):
    """Verified alternative to menu.batch.measure for a submitted development plan."""
    with threadpool_limits(limits=1):
        reference = _reference(row)
        exact(supplied, reference["menu"]["plans"], "menu.plans")
        fresh = _legacy_measure(reference["main"], reference["menu"]["plans"])
        exact(fresh, reference["menu"], "menu")
        return fresh


def one(old, new):
    """Verified alternative to bridge.cost.one for the two published input records."""
    with threadpool_limits(limits=1):
        reference = _reference(old)
        exact(new, reference["menu"], "menu")
        return _checked(reference)


def verify_case(case, bp=0):
    """Verify a complete submitted triplet against a fresh read and both calculations."""
    require(type(bp) is int and bp in BP, "Phụ phí ngoài phạm vi đã công bố")
    require(type(case) is dict and type(case.get("main")) is dict, "Thiếu hồ sơ")
    seed = case["main"].get("seed")
    check_seed(seed)
    with threadpool_limits(limits=1):
        reference = published(seed)
        exact(case, reference, "case")
        return _view(_checked(reference), bp)


def check_all():
    """Reprice all four base plans per profile and reconstruct the published paired table."""
    with threadpool_limits(limits=1):
        cases, expected = pinned()
        data = [_checked(cases[s]) for s in SEEDS]
        paired = {label: analyze(data, "dated"+suffix, "bucket"+suffix)
                  for label, suffix in (("fixed","20"),("full",""))}
        def compare(a, b):
            if type(b) is dict:
                require(a.keys() == b.keys(), "Sai chỉ tiêu")
                for k in b:
                    compare(a[k], b[k])
            elif type(b) is list:
                require(len(a) == len(b), "Sai độ dài")
                for x,y in zip(a,b):
                    compare(x,y)
            elif type(b) is float:
                require(abs(a-b) <= 1e-6, "Sai thống kê phụ phí")
            else:
                exact(a, b, "paired")
        compare(paired, expected)
        return clean(dict(notice=NOTICE, scenario="base", cohorts=len(data),
                          unit="nghìn đồng trên toàn kỳ",
                          plans_checked=4*len(data), paired=paired))
