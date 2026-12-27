"""Exact reference via depth-first branch and bound, independent of the grader."""

from datetime import date, timedelta

from ..domain import KEEP, submission


def coefficients(g, offer, term):
    first = date.fromisoformat(g["start"])
    year, month_index = divmod(first.year * 12 + first.month + offer["months"] - 1, 12)
    next_year, next_month = divmod(year * 12 + month_index + 1, 12)
    end = date(next_year, next_month + 1, 1) - timedelta(days=1)
    due = date(year, month_index + 1, min(first.day, end.day))
    days = (due - first).days
    principal = g["principal_k"]
    delta100 = principal * (offer["p1_pct"] - g["p0_pct"])
    internal10k = min(10_000 * g["other_k"], max(delta100, 0) * g["internal_pct"])
    net10k = 100 * delta100 - internal10k
    margin = term["replacement_bp"] - term["base_bp"]
    # Both amounts are in units of 1 / (10^8 * basis) thousand VND.
    reserve = principal * offer["bonus_bp"] * days * 10_000
    value = net10k * margin * days - principal * offer["p1_pct"] * 100 * offer["bonus_bp"] * days
    return value, reserve


def solve(case):
    terms = {t["months"]: t for t in case["terms"]}
    remaining = {m: t["cap_k"] for m, t in terms.items()}
    menus = []
    for g in case["groups"]:
        options = [(0, 0, KEEP, 0)]
        for q in g["offers"]:
            m = q["months"]
            gain, reserve = coefficients(g, q, terms[m])
            if gain > 0:
                options.append((gain, reserve, q["code"], m))
        menus.append(sorted(options, key=lambda o: (-o[0], o[1], o[2])))
    upper = [0] * (len(menus) + 1)
    for i in reversed(range(len(menus))):
        upper[i] = upper[i + 1] + menus[i][0][0]
    best, answer, current = -1, {}, {}

    def visit(i, budget, value):
        nonlocal best, answer
        if value + upper[i] <= best:
            return
        if i == len(menus):
            best, answer = value, current.copy()
            return
        g = case["groups"][i]
        amount = g["principal_k"]
        for gain, reserve, code, months in menus[i]:
            if reserve > budget or (months and amount > remaining[months]):
                continue
            current[g["group"]] = code
            if months:
                remaining[months] -= amount
            visit(i + 1, budget - reserve, value + gain)
            if months:
                remaining[months] += amount

    visit(0, case["budget_k"] * 10**8 * case["basis"], 0)
    return submission(case, answer)
