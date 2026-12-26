"""Plain scalar settlement, independent of the vectorized policy code."""

from __future__ import annotations

import math


def settlement(data: dict, rule: dict | None) -> dict:
    n = len(data["id"])
    result = dict.fromkeys(
        (
            "net_vnd",
            "returned_vnd",
            "reserved_vnd",
            "base_vnd",
            "stimulated_vnd",
            "pulled_vnd",
            "at_cap",
            "paid",
        ),
        0,
    )
    refund = data["refund_bp"]
    for i in range(n):
        base, wallet, elasticity = (int(data[k][i]) for k in ("base", "wallet", "interest"))
        if min(base, wallet, elasticity) < 0:
            raise ValueError("invalid wallet")
        before = base - (base * refund) // 10000
        result["base_vnd"] += before
        if rule is None:
            continue
        t, c, r = rule["threshold"], rule["cap"], rule["rate_bp"]
        used_rate = min(r, (c * 10000) // max(base, t, 1))
        share = min(900, elasticity * used_rate // (100 + used_rate))
        scale = min(1000, (base + wallet // 2) * 1000 // t) if t else 1000
        amount = wallet * share // 1000 * scale // 1000
        last = max(t, -(-c * 10000 // r))
        gross = max(base, min(base + amount, last))
        paid = gross - (gross * refund) // 10000
        if paid < t and (not amount or (t - paid) * 1000 > data["pull"] * t or t - paid > wallet):
            continue
        advanced = max(0, t - paid)
        reward = min((paid + advanced) * r // 10000, c)
        result["paid"] += int(reward > 0)
        result["at_cap"] += int(reward == c)
        result["returned_vnd"] += reward
        result["stimulated_vnd"] += paid - before
        result["pulled_vnd"] += advanced
        result["net_vnd"] += (paid - before) * data["margin_bp"] // 10000 - reward
    if rule is not None:
        result["reserved_vnd"] = n * rule["cap"]
    return result


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    errors = []
    try:
        n = len(data["id"])
        if len(set(data["id"])) != n or any(
            len(data[k]) != n for k in ("base", "wallet", "interest")
        ):
            return ["invalid client table"]
        rows = decision["rows"]
        if not isinstance(rows, list) or len(rows) > 1:
            return ["choose at most one program"]
        rule = rows[0] if rows else None
        if rows:
            if not isinstance(rule, dict) or any(
                type(rule[k]) is not int for k in ("threshold", "rate_bp", "cap")
            ):
                return ["invalid rule"]
            if not n or data["budget"] <= 0 or rule["rate_bp"] <= 0 or rule["cap"] <= 0:
                return ["invalid liability"]
            flat = dict(data["flat"], cap=min(data["flat"]["cap"], data["budget"] // n))
            allowed_flat = (
                rule["threshold"] == 0
                and rule["rate_bp"] == flat["rate_bp"]
                and rule["cap"] <= flat["cap"]
                and rule["cap"] % 1000 == 0
            )
            if not allowed_flat and (
                rule["threshold"] not in data["thresholds"]
                or rule["rate_bp"] not in data["rates"]
                or rule["cap"] not in data["caps"]
            ):
                errors.append("outside approved grid")
        if data["budget"] < 0 or (
            "fund_per_card" in cfg and data["budget"] != n * cfg["fund_per_card"] * 1000
        ):
            errors.append("wrong fund")
        actual = settlement(data, rule)
        if (
            actual["returned_vnd"] > actual["reserved_vnd"]
            or actual["reserved_vnd"] > data["budget"]
        ):
            errors.append("cashback budget exceeded")
        if actual != decision["ledger"]:
            errors.append("ledger mismatch")
        if not math.isclose(
            actual["net_vnd"] / 1000, decision["objective"], abs_tol=1e-8, rel_tol=0
        ):
            errors.append("objective mismatch")
        if decision["status"] not in {"OPTIMAL", "FEASIBLE"}:
            errors.append("invalid status")
    except (TypeError, KeyError, ValueError, IndexError, ZeroDivisionError, OverflowError) as exc:
        errors.append(f"invalid schema {exc}")
    return errors
