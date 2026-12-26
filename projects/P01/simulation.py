"""Decision-time offer generator and simulator-only evaluation."""
import math

import numpy as np

from .market import _natural


def build(world: dict, cfg: dict) -> dict:
    """Enumerate only eligible combinations. No ID used as a predictor."""
    from .model import CONTROLS, DEFAULTS
    c = {**DEFAULTS, **{k: v[1] for k, v in CONTROLS.items()}, **cfg}
    slots = _natural(c["slots"], "slots")
    period = _natural(c["months_days"], "months_days")
    products = _natural(c["products"], "products")
    channels = _natural(c["channels"], "channels")
    limit = _natural(c["contact_limit"], "contact_limit")
    if not (1 <= channels <= 3 and 1 <= slots <= period <= 366 and 1 <= products <= 50):
        raise ValueError("Kích thước danh mục, kênh hoặc kỳ không hợp lệ")
    for key in ("cash_per_client", "response_scale", "offer_scale", "cost_scale", "shift_share",
                "call_pct", "sms_pct", "app_pct"):
        if c[key] < 0 or not math.isfinite(c[key]):
            raise ValueError(f"Tham số sai {key}")
    ids = np.asarray(world["id"])
    n = len(ids)
    if ids.dtype.kind not in "iu" or not np.array_equal(np.sort(ids), np.arange(n)):
        raise ValueError("Mã khách phải duy nhất từ 0 đến n−1")
    order = np.argsort(ids)
    names = ("consent", "recent", "digital", "activity", "income", "balance", "spend", "risk")
    if any(np.asarray(world[k]).shape != (n,) or not np.isfinite(world[k]).all() for k in names):
        raise ValueError("Trường khách hàng phải đầy đủ và hữu hạn")
    consent, recent, digital, act, income, balance, spend, risk = (
        np.asarray(world[k])[order] for k in names)
    if (consent.dtype.kind != "b" or recent.dtype.kind not in "iu" or np.any(recent < 0)
            or np.any(income < 0) or np.any(spend < 0) or np.any(balance < 0)
            or any(np.any((a < 0) | (a > 1)) for a in (digital, act, risk))):
        raise ValueError("Giá trị hồ sơ khách hàng không hợp lệ")
    ids = ids[order]
    visible = consent & (recent < limit)
    base_fits = (digital, 1 - act, np.tanh(spend / 12000), np.tanh(balance / 40000),
                 act * digital, np.tanh(income / 22000) * (1 - risk))
    fits = (digital > .30, act < .68, spend >= 4000, balance >= 8000, act > .40, income > 13000)
    channel_ok = (act > .12, np.ones(n, dtype=bool), digital >= .35)
    appeal = (1.2 - .35 * digital, np.full(n, .67), .94 * digital)
    fees = np.array([5., .9, .15])[:channels] * c["cost_scale"]
    margin = np.resize([135., 210., 235., 320., 155., 285.], products)
    gift = np.resize([5., 8., 12., 15., 6., 9.], products) * c["offer_scale"]
    cap = [int(n * c[key] / 100) for key in ("call_pct", "sms_pct", "app_pct")[:channels]]
    days = np.linspace(min(2, period - slots), period - 1, slots, dtype=int)
    pieces = {k: [] for k in ("id", "channel", "product", "day", "base", "response", "value", "cost")}
    for p in range(products):
        group = p % len(fits)
        fit = base_fits[group]
        p0 = (.014 + .13 * act + .11 * fit).clip(.001, .95)
        lift = (.018 + .071 * fit - .027 * act - .018 * recent
                - .005 * (p // len(fits))) * (.82 + .18 * c["offer_scale"])
        for ch in range(channels):
            i = ids[visible & fits[group] & channel_ok[ch]]
            if not len(i):
                continue
            for day in days:
                timing = 1. - .60 * np.abs(day / max(period - 1, 1) - digital[i])
                delta = lift[i] * timing * appeal[ch][i] * c["response_scale"]
                p1 = (p0[i] + delta).clip(0., 1.)
                gain = (p1 - p0[i]) * margin[p]
                drag = np.maximum(gain, 0.) * (c["shift_share"] + risk[i])
                net = gain - fees[ch] - p1 * gift[p] - drag
                row = (i, np.full(len(i), ch, dtype=np.int8), np.full(len(i), p, dtype=np.int8),
                       np.full(len(i), day, dtype=np.int16), p0[i], p1, net,
                       np.full(len(i), fees[ch] + gift[p]))
                for key, value in zip(pieces, row):
                    pieces[key].append(value)
    result = {k: np.concatenate(v) if v else np.array([], dtype=float) for k, v in pieces.items()}
    return dict(result, source="simulation", eligible=np.ones(len(result["id"]), dtype=bool),
                capacities=cap, budget=n * c["cash_per_client"],
                consent=consent, recent=recent, contact_limit=limit, risk=risk, fees=fees,
                margin=margin, gift=gift, shift_share=c["shift_share"], days=days,
                n=n, period=period, excluded_consent=int((~consent).sum()),
                excluded_frequency=int((consent & ~visible).sum()))


def score(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    """Score a locked policy against latent paired counterfactual expectations."""
    idx = np.array([r["offer"] for r in decision["rows"]], dtype=int)
    i, ch, p, cost = (np.asarray(data[k])[idx] for k in ("id", "channel", "product", "cost"))
    basic = dict(contacts=len(idx), committed_k=float(cost.sum()),
                 loads=np.bincount(ch.astype(int), minlength=len(data["capacities"])).tolist())
    if data["source"] != "simulation" or not len(idx):
        return dict(basic, kpi=decision["objective"], extra_sales=0., expected_cost_k=0.)
    base, predicted = (np.asarray(data[k])[idx] for k in ("base", "response"))
    demand, sensitivity, pd = (np.asarray(truth[k])[i] for k in ("demand", "sensitivity", "default"))
    p0 = np.clip(base * demand, 0., 1.)
    p1 = np.clip(p0 + (predicted - base) * sensitivity + .04 * (demand - 1.), 0., 1.)
    gain = (p1 - p0) * np.asarray(data["margin"])[p]
    cannibalization = np.maximum(gain, 0.) * data["shift_share"]
    loss = np.maximum(gain, 0.) * np.minimum(1., np.asarray(data["risk"])[i] * pd)
    outlay = np.asarray(data["fees"])[ch] + p1 * np.asarray(data["gift"])[p]
    return dict(basic, kpi=float((gain - outlay - cannibalization - loss).sum()),
                extra_sales=float((p1 - p0).sum()), expected_cost_k=float(outlay.sum()),
                loss_k=float(loss.sum()), shift_k=float(cannibalization.sum()),
                harmful=int((p1 < p0).sum()))


def reasons(data: dict, decision: dict, cfg: dict) -> dict:
    chosen = decision["rows"]
    msg = "Không có đề xuất được chọn."
    if chosen:
        j = chosen[0]["offer"]
        msg = (f"Hồ sơ {data['id'][j]}, kênh {data['channel'][j]}, sản phẩm {data['product'][j]}, "
               f"ngày {int(data['day'][j])+1}. Giá trị ròng dự báo {data['value'][j]:.2f}, "
               f"dự phòng {data['cost'][j]:.2f} nghìn đồng.")
    reason = "Không có đề xuất bị loại."
    if "consent" in data and not np.all(data["consent"]):
        i = np.flatnonzero(~np.asarray(data["consent"]))[0]
        reason = f"Hồ sơ {i} thiếu đồng ý tiếp thị, đã lọc trước khi chấm điểm."
    elif "recent" in data and np.any(np.asarray(data["recent"]) >= data["contact_limit"]):
        i = np.flatnonzero(np.asarray(data["recent"]) >= data["contact_limit"])[0]
        reason = f"Hồ sơ {i} đã có {data['recent'][i]} liên hệ, ngưỡng {data['contact_limit']}."
    else:
        taken = {r["offer"] for r in chosen}
        selected_ids = {r["id"] for r in chosen}
        for j, i in enumerate(data["id"]):
            if j in taken:
                continue
            reason = (f"Hồ sơ {i}, đề xuất {j} bị loại do đã có lựa chọn khác." if i in selected_ids else
                      f"Hồ sơ {i}, đề xuất {j} không được chọn. Giá trị dự báo {data['value'][j]:.2f}, "
                      f"cần giữ {data['cost'][j]:.2f} nghìn đồng.")
            break
    return {"selected": msg, "rejected": reason}
