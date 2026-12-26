"""Validate persisted choices by rebuilding client cash flows and dates independently."""

import math
from collections import defaultdict
from datetime import date, timedelta


def _calendar(start: date, months: int) -> int:
    y, m = start.year, start.month
    for _ in range(months):
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    first = date(y, m, 1)
    next_month = (first + timedelta(days=31)).replace(day=1)
    deadline = min(first + timedelta(days=start.day - 1), next_month - timedelta(days=1))
    return (deadline - start).days


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    issues = []
    try:
        basis = data["basis"]
        if basis not in (360, 365) or basis != cfg.get("basis", basis):
            return ["invalid interest basis"]
        groups, seen = defaultdict(list), set()
        for q in data["clients"]:
            if q["id"] in seen or q["principal"] <= 0 or q["balance"] < 0:
                issues.append("duplicate or invalid deposit")
            if not q["consent"] or q["recent"] >= 2 or not 1 <= q["day"] <= 30:
                issues.append("ineligible client")
            if (
                not 0 <= q["p0"] <= 1
                or not 0 <= q["shift"] <= 1
                or q["elasticity"] < 0
                or (q["auto"] and q["p0"] != 1)
            ):
                issues.append("invalid assumptions")
            seen.add(q["id"])
            groups[q["group"]].append(q)
        terms = {t["months"]: t for t in data["terms"]}
        total = math.fsum(q["principal"] for q in data["clients"])
        if (
            not math.isfinite(data["budget"])
            or data["budget"] < 0
            or (
                "budget_bp" in cfg
                and not math.isclose(
                    total * cfg["budget_bp"] / 10000.0, data["budget"], abs_tol=1e-10
                )
            )
        ):
            issues.append("budget input")
        if len(terms) != 3 or any(t["cap"] < 0 for t in terms.values()):
            issues.append("term schedule")
        ledger, results = [], []
        chosen, loads = set(), defaultdict(list)
        if not isinstance(decision["rows"], list):
            return ["invalid rows"]
        for row in decision["rows"]:
            group, months, bp = row["group"], row["months"], row["bp"]
            if (
                any(type(x) is not int for x in (group, months, bp))
                or group not in groups
                or months not in terms
                or bp not in data["levels"]
                or group in chosen
            ):
                issues.append("duplicate or invalid choice")
                continue
            chosen.add(group)
            term = terms[months]
            for q in groups[group]:
                a, p = q["principal"], q["p0"]
                delta = (1 - p) * (-math.expm1(-q["elasticity"] * bp * term["fit"]))
                d = _calendar(date.fromisoformat(q["maturity"]), months)
                reserve = a * bp * d / 10000 / basis
                retained = max(a * delta * (1 - q["shift"]), a * delta - q["balance"])
                gross = retained * term["spread_bp"] * d / 10000 / basis
                results.append(gross - (p + delta) * reserve)
                ledger.append(reserve)
                loads[months].append(a)
        if math.fsum(ledger) > data["budget"] + 4 * math.ulp(float(data["budget"])):
            issues.append("overcommitted bonus")
        for month, amounts in loads.items():
            limit = terms[month]["cap"]
            if math.fsum(amounts) > limit + 4 * math.ulp(float(limit)):
                issues.append("term funding limit")
        if not math.isclose(math.fsum(results), decision["objective"], rel_tol=1e-10, abs_tol=1e-7):
            issues.append("objective")
        if decision.get("status") not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            issues.append("invalid status")
        if decision.get("bound") is not None and decision["bound"] + 1e-8 < decision["objective"]:
            issues.append("bound")
    except (TypeError, KeyError, IndexError, ValueError, OverflowError) as exc:
        issues.append(f"invalid schema {exc}")
    return issues
