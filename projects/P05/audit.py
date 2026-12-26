"""Independent reconstruction of complete journey probabilities."""

import math


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    errors = []
    try:
        cases = {q["id"]: q for q in data["cases"]}
        if len(cases) != len(data["cases"]):
            errors.append("duplicate case")
        budget = data["budget"]
        if (
            type(budget) is not int
            or budget < 0
            or (
                "minutes_per_100" in cfg
                and budget != math.floor(len(cases) * cfg["minutes_per_100"] / 100)
            )
        ):
            errors.append("incorrect time envelope")
        if "expiry_hours" in cfg and data["expiry"] != cfg["expiry_hours"]:
            errors.append("expiry mismatch")
        seen = set()
        used, score = 0, 0.0
        if not isinstance(decision["rows"], list):
            return ["invalid rows"]
        for row in decision["rows"]:
            i, k = row["id"], row["stage"]
            if type(i) is not int or type(k) is not int or i in seen or i not in cases:
                errors.append("invalid or repeated case")
                continue
            seen.add(i)
            q = cases[i]
            if not 0 <= k < 4 or k != q["stage"] or q["prefix"] != list(range(k)):
                errors.append("mandatory step skipped")
                continue
            if not q["consent"] or q["recent"] >= 2:
                errors.append("ineligible customer")
            channel, wait = row["channel"], row["wait"]
            if type(wait) is not int or wait not in (0, 24) or q["age"] + wait > data["expiry"]:
                errors.append("outside support window")
            if channel not in ("chat", "call") or (channel == "chat" and q["digital"] < 0.25):
                errors.append("ineligible channel")
            match = [a for a in q["actions"] if (a["channel"], a["wait"]) == (channel, wait)]
            if len(match) != 1:
                errors.append("unknown option")
                continue
            a = match[0]
            if type(a["minutes"]) is not int or a["minutes"] <= 0:
                errors.append("invalid duration")
            used += a["minutes"]
            if len(q["p"]) != 4 or not all(0 <= v <= 1 for v in [*q["p"], a["after"]]):
                errors.append("probability")
            natural = math.prod(q["p"][k:])
            altered = list(q["p"][k:])
            altered[0] = a["after"]
            score += math.prod(altered) - natural
        if used > budget:
            errors.append("time exceeded")
        if not math.isclose(score, decision["objective"], rel_tol=1e-10, abs_tol=1e-9):
            errors.append("objective mismatch")
        if decision.get("status") not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("invalid status")
    except (KeyError, TypeError, IndexError, ValueError, OverflowError) as exc:
        errors.append(f"invalid schema {exc}")
    return errors
