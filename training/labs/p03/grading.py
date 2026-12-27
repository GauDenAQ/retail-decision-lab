"""Recompute the financial ledger and the best achievable value, without answer files."""

from calendar import monthrange
from datetime import date
from fractions import Fraction
from itertools import product

from .domain import DISCLAIMER, KEEP, checked_case


def failed(message: str) -> dict:
    return dict(disclaimer=DISCLAIMER, score=0, passed=False, feedback=[message])


def term_days(start: str, months: int) -> int:
    first = date.fromisoformat(start)
    years, month = divmod(first.month - 1 + months, 12)
    year = first.year + years
    last = monthrange(year, month + 1)[1]
    return (date(year, month + 1, min(first.day, last)) - first).days


def price(g: dict, term: dict, offer: dict, basis: int) -> dict:
    amount = g["principal_k"]
    days = term_days(g["start"], term["months"])
    factor = Fraction(days, 10_000 * basis)
    change = Fraction(amount * (offer["p1_pct"] - g["p0_pct"]), 100)
    shifted = min(g["other_k"], max(0, change) * Fraction(g["internal_pct"], 100))
    net = change - shifted
    reserve = amount * offer["bonus_bp"] * factor
    interest = reserve * Fraction(offer["p1_pct"], 100)
    gross = net * (term["replacement_bp"] - term["base_bp"]) * factor
    return dict(product_k=change, internal_k=shifted, net_k=net, reserve_k=reserve,
                bonus_cost_k=interest, funding_k=gross, value_k=gross - interest)


def _choices(case: dict, raw: dict) -> dict:
    if type(raw) is not dict or set(raw) != {"disclaimer", "case_id", "decisions"}:
        raise ValueError("Bài nộp phải có đúng disclaimer, case_id và decisions.")
    if raw["case_id"] != case["case_id"] or raw["disclaimer"] != DISCLAIMER:
        raise ValueError("Bài nộp khác đề hoặc sai dòng mô phỏng.")
    menus = {g["group"]: {KEEP, *(a["code"] for a in g["offers"])} for g in case["groups"]}
    if type(raw["decisions"]) is not list:
        raise ValueError("decisions phải là danh sách.")
    choices = {}
    for row in raw["decisions"]:
        if type(row) is not dict or row.keys() != {"group", "choice"}:
            raise ValueError("Mỗi quyết định chỉ có group và choice.")
        name = row["group"]
        if type(name) is not str or name not in menus:
            raise ValueError("Mã nhóm không có trong đề.")
        if name in choices:
            raise ValueError(f"Nhóm {name} bị lặp, chỉ được chọn một lần.")
        choice = row["choice"]
        if choice is None:
            raise ValueError(f"Nhóm {name} chưa điền. Chọn KEEP hoặc một mã gói của nhóm.")
        if type(choice) is not str or choice not in menus[name]:
            raise ValueError(f"Nhóm {name} có mã gói không hợp lệ.")
        choices[name] = choice
    missing = sorted(menus.keys() - choices.keys())
    if missing:
        raise ValueError("Thiếu nhóm " + ", ".join(missing) + ".")
    return choices


def _integer(value, scale):
    scaled = value * scale
    if scaled.denominator != 1:
        raise ArithmeticError("Không thể quy đổi chính xác.")
    return scaled.numerator


def optimum(case: dict) -> Fraction:
    """Enumerate all undominated group combinations. The all-KEEP plan is always feasible."""
    terms = {t["months"]: t for t in case["terms"]}
    scale = 10_000 * 10_000 * case["basis"]
    menus = []
    for g in case["groups"]:
        options = [(0, 0, 0, 0)]
        for item in g["offers"]:
            months = item["months"]
            costs = price(g, terms[months], item, case["basis"])
            # KEEP weakly dominates any offer with nonpositive net value.
            if costs["value_k"] > 0:
                options.append((_integer(costs["value_k"], scale),
                                _integer(costs["reserve_k"], scale), months, g["principal_k"]))
        menus.append(options)
    best = 0
    budget = case["budget_k"] * scale
    for plan in product(*menus):
        amounts = {months: 0 for months in terms}
        value = spent = 0
        for gain, reserve, months, amount in plan:
            if months:
                spent += reserve
                amounts[months] += amount
                if spent > budget or amounts[months] > terms[months]["cap_k"]:
                    break
                value += gain
        else:
            best = max(best, value)
    return Fraction(best, scale)


def points(value, best) -> int:
    if not best:
        return 100 if value == 0 else 0
    return max(0, min(100, int(100 * value // best)))


def grade(case: dict, raw: dict) -> dict:
    """Validate regenerated data before pricing even a single submitted action."""
    try:
        case = checked_case(case)
        choices = _choices(case, raw)
    except ValueError as exc:
        return failed(str(exc))
    terms = {t["months"]: t for t in case["terms"]}
    used = {m: 0 for m in terms}
    totals = dict.fromkeys(("product_k", "internal_k", "net_k", "reserve_k",
                            "bonus_cost_k", "funding_k", "value_k"), Fraction(0))
    feedback = []
    for group in case["groups"]:
        code = choices[group["group"]]
        if code == KEEP:
            continue
        offer = next(q for q in group["offers"] if q["code"] == code)
        m = offer["months"]
        used[m] += group["principal_k"]
        costs = price(group, terms[m], offer, case["basis"])
        for field in totals:
            totals[field] += costs[field]
        if costs["value_k"] <= 0:
            feedback.append(f"Nhóm {group['group']} có giá trị ròng không dương. "
                            "Kiểm tra tiền tự tái tục và phần chuyển nội bộ.")
    violations = []
    if totals["reserve_k"] > case["budget_k"]:
        violations.append("Vượt ngân sách cam kết. Dự phòng trên toàn bộ gốc, không nhân p1.")
    for m, amount in used.items():
        if amount > terms[m]["cap_k"]:
            violations.append(f"Vượt trần gốc kỳ {m} tháng ({amount} > {terms[m]['cap_k']}).")
    best = optimum(case)
    score = 0 if violations else points(totals["value_k"], best)
    passed = not violations and score >= 80
    if not violations:
        if score == 100:
            feedback.append("Đạt giá trị tối ưu của đề.")
        elif passed:
            feedback.append("Đạt yêu cầu. Thử đổi đồng thời hai nhóm để giảm phần còn thiếu.")
        else:
            feedback.append("Chưa đạt 80 điểm. So giá trị ròng từng gói với KEEP và xét lại "
                            "cách chia quỹ giữa các kỳ hạn.")
    metrics = {k: round(float(v), 6) for k, v in totals.items()}
    metrics.update(optimum_k=round(float(best), 6), used_k={str(m): a for m, a in used.items()})
    return dict(disclaimer=DISCLAIMER, score=score, passed=passed,
                feedback=violations + feedback, metrics=metrics)
