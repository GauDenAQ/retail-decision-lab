"""Solver-free grading by exact integer ledgers, with a complete menu grid."""
from __future__ import annotations

from itertools import product

from .domain import DISCLAIMER, KEEP, SCENARIOS, checked_case

MONEY = ("fees", "usage", "lost_fees", "saved_service", "service", "rewards", "fixed", "outreach")


def failed(message: str) -> dict:
    return dict(disclaimer=DISCLAIMER, score=0, passed=False, feedback=[message])


def menus(case):
    """Emit KEEP, then ordered two- or three-tier tariffs."""
    yield KEEP, []
    groups = [[v for v in case["packages"] if v["code"][0] == k] for k in "ABC"]
    for a, b, c in product(groups[0], groups[1], [None] + groups[2]):
        chosen = [a, b] if c is None else [a, b, c]
        if all(x["fee_k"] < y["fee_k"] and x["threshold_k"] < y["threshold_k"]
               for x, y in zip(chosen, chosen[1:])):
            yield "+".join(p["code"] for p in chosen), chosen


def charge(g, tariff):
    """Thousands of dong per client per month. No rounding before the comparison."""
    return 0 if sum(g["balance_30d_k"]) >= 3 * tariff["threshold_k"] else tariff["fee_k"]


def choice(g, selected, world):
    """Tie order OLD, SINGLE, OUT, A, B, C. Utility is in hundredths of a thousand."""
    outside = [(100 * g["single_net_k"], "SINGLE"), (0, "OUT")]
    if g["old_net_k"] is not None:
        outside.insert(0, (100 * g["old_net_k"], "OLD"))
    best, before = max(outside, key=lambda x: x[0])
    chosen = None
    if g["eligible"]:
        for k, tariff in enumerate(selected):
            weight = g["weight_pct"] + world["weight_add"]
            utility = 100 * g["value_k"][k] - weight * charge(g, tariff)
            if utility > best:
                best, chosen = utility, k
    return before, chosen


def evaluate(case, selected, scenario):
    """Compute annual differences versus KEEP, accounting for each customer once."""
    s = case["scenarios"][scenario]
    months = case["months"]
    x = {name + "_d": 0 for name in MONEY}
    n = dict(adopted=0, waived=0, from_old=0, from_single=0, from_out=0, contacted=0)
    memo = dict(current_book_d=0, waived_face_d=0, lost_old_fees_d=0)
    choices = {}
    x["fixed_d"] = 1000 * months * sum(v["fixed_k"] for v in selected)
    for g in case["groups"]:
        qty = g["count"]
        if selected and g["eligible"]:
            x["outreach_d"] += 1000 * s["contact_k"] * qty
            n["contacted"] += qty
        before, k = choice(g, selected, s)
        old_fee, old_op = case["outside"][before]
        count = months * qty
        memo["current_book_d"] += count * 1000 * (old_fee - old_op)
        choices[g["group"]] = before if k is None else selected[k]["code"]
        if k is None:
            continue
        tariff = selected[k]
        paid = charge(g, tariff)
        n["adopted"] += qty
        n["waived"] += qty * int(not paid)
        n["from_" + before.lower()] += qty
        memo["waived_face_d"] += count * 1000 * (tariff["fee_k"] - paid)
        if before == "OLD":
            memo["lost_old_fees_d"] += count * 1000 * old_fee
        x["lost_fees_d"] += count * 1000 * old_fee
        x["saved_service_d"] += count * 1000 * old_op
        x["fees_d"] += count * 1000 * paid
        x["service_d"] += count * 1000 * tariff["service_k"]
        x["usage_d"] += count * 10 * g["usage_k"][k] * s["usage_pct"]
        redeem = min(100, g["redeem_pct"] + s["redemption_add"])
        x["rewards_d"] += count * 10 * tariff["reward_k"] * redeem
    # The budget is checked on the same three expenses already in the ledger.
    fund = x["rewards_d"] + x["outreach_d"] + x["fixed_d"]
    result = (x["fees_d"] + x["usage_d"] + x["saved_service_d"]
              - x["lost_fees_d"] - x["service_d"] - fund)
    return dict(**x, **n, **memo, budget_use_d=fund, value_d=result,
                with_menu_d=memo["current_book_d"] + result, choices=choices)


def assess(case, selected):
    scenarios = {k: evaluate(case, selected, k) for k in SCENARIOS}
    return dict(**scenarios, safe=all(x["budget_use_d"] <= case["budget_d"]
                                      for x in scenarios.values()),
                base_value=scenarios["base"]["value_d"],
                robust_value=min(x["value_d"] for x in scenarios.values()))


def grid(case):
    return {code: assess(case, selected) for code, selected in menus(case)}


def points(value, optimum, weight):
    if optimum == 0:
        return weight if value == 0 else 0
    return weight * max(0, value) // optimum


def grade(case, raw):
    try:
        case = checked_case(case)
    except (ValueError, TypeError, RecursionError):
        return failed("Đề bị sửa hoặc không đúng phiên bản. Hãy tạo lại từ seed.")
    if type(raw) is not dict or set(raw) != {"case_id", "disclaimer", "base", "robust"}:
        return failed("Chỉ nhận case_id, disclaimer, base và robust.")
    if raw["case_id"] != case["case_id"] or raw["disclaimer"] != DISCLAIMER:
        return failed("Sai mã đề hoặc thiếu cảnh báo mô phỏng.")
    table = grid(case)
    for field in ("base", "robust"):
        if type(raw[field]) is not str or raw[field] not in table:
            return failed(f"Biểu phí {field} chưa điền hoặc không hợp lệ. Kiểm thứ tự, phí và ngưỡng.")
    picks = {k: table[raw[k]] for k in ("base", "robust")}
    feedback, metrics = [], {}
    violations, score = [], 0
    feasible = [row for row in table.values() if row["safe"]]
    for name, weight in (("base", 40), ("robust", 60)):
        method = picks[name]
        for sc in SCENARIOS:
            spend = method[sc]["budget_use_d"]
            if spend > case["budget_d"]:
                violations.append(f"Biểu {name} vượt quỹ ở {sc} thêm {spend-case['budget_d']} đồng.")
        optimum = max(row[name + "_value"] for row in feasible)
        actual = method[name + "_value"]
        earned = points(actual, optimum, weight) if method["safe"] else 0
        metrics[name] = dict(menu=raw[name], value_d=actual, optimum_d=optimum, points=earned,
                             ledgers={k: method[k] for k in SCENARIOS})
        score += earned
        if actual < optimum:
            feedback.append(f"Biểu {name} còn thiếu {optimum-actual} đồng so với mức tốt nhất."
                            " Kiểm tra miễn phí, khách bỏ gói cũ và chi phí trên cả người không đổi.")
    if violations:
        score = 0
    passed = score >= 80 and not violations
    feedback.append("Đạt cả hai mục tiêu." if score == 100 else "Đạt ngưỡng 80/100." if passed
                    else "Chưa đạt. Giữ nguyên luôn là một phương án khả thi với giá trị 0.")
    return dict(disclaimer=DISCLAIMER, score=score, passed=passed, feedback=violations+feedback,
                metrics=metrics, keep_d=0)
