"""Stand-alone JSON validator. No imports from decision or simulation code."""
from __future__ import annotations

import math
from collections import Counter
from numbers import Integral


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    errors = []
    try:
        seen = set()
        loads = Counter()
        cash, scores = [], []
        cap = data["capacities"]
        budget = data["budget"]
        if (not math.isfinite(budget) or budget < 0 or not len(cap) or
                any(not isinstance(c, Integral) or c < 0 for c in cap)):
            errors.append("invalid capacity/budget")
        if data["source"] == "simulation" and "cash_per_client" in cfg:
            if not math.isclose(data["n"] * cfg["cash_per_client"], budget, rel_tol=1e-12):
                errors.append("budget differs from config")
        size = len(data["value"])
        for name in ("id", "channel", "product", "day", "cost", "response", "eligible"):
            if len(data[name]) != size:
                return ["invalid dimensions"]
        if not isinstance(decision["rows"], list):
            return ["invalid rows"]
        for row in decision["rows"]:
            j, i, ch = row["offer"], row["id"], row["channel"]
            if not all(isinstance(k, Integral) and not isinstance(k, bool) and k >= 0 for k in (i, j, ch)):
                return ["invalid identifiers"]
            if (j >= size or ch >= len(cap) or i != data["id"][j] or ch != data["channel"][j]):
                errors.append("unknown or altered offer")
                continue
            if i in seen:
                errors.append("duplicate customer")
            seen.add(i)
            loads[ch] += 1
            day = data["day"][j]
            if not isinstance(day, Integral) or not 0 <= day < data["period"]:
                errors.append("invalid date")
            if not data["eligible"][j]:
                errors.append("policy exclusion")
            value, cost = data["value"][j], data["cost"][j]
            if cost < 0 or not math.isfinite(cost) or not math.isfinite(value):
                errors.append("invalid money")
            if data["source"] == "simulation":
                if not data["consent"][i] or data["recent"][i] >= data["contact_limit"]:
                    errors.append("consent or frequency")
                p = data["product"][j]
                if not 0 <= p < len(data["margin"]) or day not in data["days"]:
                    errors.append("product or slot")
                    continue
                natural, proba = data["base"][j], data["response"][j]
                if not 0 <= natural <= 1 or not 0 <= proba <= 1:
                    errors.append("invalid probability")
                margin, gift, fee = data["margin"][p], data["gift"][p], data["fees"][ch]
                delta = (proba - natural) * margin
                rebuilt = (proba * (margin - gift) - fee - natural * margin
                           - max(delta, 0) * (data["risk"][i] + data["shift_share"]))
                if not math.isclose(rebuilt, value, abs_tol=1e-9, rel_tol=1e-10):
                    errors.append("net value inconsistent")
                if not math.isclose(cost, fee + gift, rel_tol=1e-12):
                    errors.append("commitment inconsistent")
                value, cost = rebuilt, fee + gift
            cash.append(cost)
            scores.append(value)
        if any(loads[ch] > c for ch, c in enumerate(cap)):
            errors.append("channel capacity")
        if math.fsum(cash) > budget + 2 * math.ulp(float(budget)):
            errors.append("budget")
        if not math.isclose(math.fsum(scores), decision["objective"], rel_tol=1e-10, abs_tol=1e-8):
            errors.append("objective")
        if decision.get("status") not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("invalid status")
        if decision.get("bound") is not None and decision["bound"] + 1e-8 < decision["objective"]:
            errors.append("invalid upper bound")
    except (TypeError, ValueError, IndexError, KeyError, OverflowError) as exc:
        errors.append(f"invalid schema {exc}")
    return errors
