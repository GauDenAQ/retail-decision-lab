"""Independent replay of P10 probabilities, margins, constraints and optimality."""

import math


def _finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def _check(data: dict, decision: dict, cfg: dict) -> list[str]:
    n = len(data["id"])
    budget = cfg.get("budget_per_profile", 0.65)
    cost = cfg.get("unit_cost", 5)
    decline = cfg.get("min_decline", 0.08)
    history = cfg.get("history_size", 7200)
    if (
        not _finite(cost)
        or not 1 <= cost <= 50
        or int(cost) != cost
        or not _finite(budget)
        or not 0 <= budget <= 10
        or not _finite(decline)
        or not 0 <= decline <= 0.6
    ):
        return ["configuration"]
    for key in (
        "activity",
        "digital",
        "previous",
        "consent",
        "recent",
        "segment",
        "prediction",
        "spend",
    ):
        if len(data[key]) != n:
            return ["population shape"]
    if (
        any(type(i) != int for i in data["id"])
        or data["id"] != list(range(n))
        or cfg.get("n", n) != n
    ):
        return ["customer index"]
    fit = data["fitted"]
    if (
        len(fit["weights"]) != 3
        or len(fit["means"]) != 3
        or len(fit["diagnostics"]) != 3
        or any(not _finite(p) or not 0 <= p <= 1 for p in fit["means"])
    ):
        return ["arm metadata"]
    size = 0
    for split in fit["diagnostics"]:
        size += split["train_n"] + split["valid_n"]
        if not (
            split["train_n"] > 0
            and split["valid_n"] > 0
            and split["last_training_label"]
            < split["first_valid_event"]
            <= split["last_valid_label"]
            <= 0
        ):
            return ["future label or missing arm"]
    if size != history:
        return ["historical population"]
    choices = {}
    for i in range(n):
        a, d, previous, consent, fatigue, seg, spend = (
            data[k][i]
            for k in ("activity", "digital", "previous", "consent", "recent", "segment", "spend")
        )
        if (
            not all(_finite(x) and 0 <= x <= 1 for x in (a, d, previous))
            or type(consent) != bool
            or type(fatigue) != int
            or not 0 <= fatigue <= 3
            or type(seg) != int
            or not 0 <= seg <= 2
            or not _finite(spend)
            or spend < 0
        ):
            return ["invalid profile"]
        x = [
            1.0,
            3 * a - 1.2,
            2 * d - 1,
            4 * (previous - a) - 1,
            fatigue,
            seg - 1,
            (2 * d - 1) * (2 * a - 0.8),
        ]
        prob = []
        if len(data["prediction"][i]) != 3:
            return ["missing treatment"]
        for j, coef in enumerate(fit["weights"]):
            if len(coef) != len(x) or not all(map(_finite, coef)):
                return ["invalid weights"]
            value = math.fsum(t * c for t, c in zip(x, coef))
            estimate = 1 / (1 + math.exp(-value))
            reported = data["prediction"][i][j]
            if not _finite(reported) or not math.isclose(estimate, reported, abs_tol=1e-10):
                return ["prediction does not match fitted model"]
            prob.append(estimate)
        if consent and fatigue <= 1 and a <= 0.65 and previous - a >= decline:
            choices[i] = [(p - prob[0]) * (70 + min(200.0, 0.009 * spend)) - cost for p in prob[1:]]
    fund = math.floor(budget * n + 1e-9)
    seen, values = set(), []
    rows = decision["rows"]
    if not isinstance(rows, list) or not _finite(decision["spent"]):
        return ["invalid decision"]
    if cost * len(rows) != decision["spent"] or cost * len(rows) > fund:
        return ["budget"]
    for row in rows:
        i, arm, day = row["id"], row["arm"], row["day"]
        if type(i) != int or i in seen or i not in choices:
            return ["ineligible or duplicated customer"]
        if (
            type(arm) != int
            or arm not in (1, 2)
            or type(day) != int
            or day != (1 if arm == 1 else 7)
        ):
            return ["unsupported outreach plan"]
        seen.add(i)
        values.append(choices[i][arm - 1])
    score = math.fsum(values)
    if not _finite(decision["objective"]) or not math.isclose(
        score, decision["objective"], abs_tol=1e-7
    ):
        return ["incorrect contribution"]
    if decision["status"] == "OPTIMAL":
        upper = sorted((max(0, *v) for v in choices.values()), reverse=True)
        optimum = math.fsum(upper[: int(fund // cost)])
        if (
            not _finite(decision["bound"])
            or not _finite(decision["gap"])
            or decision["gap"] != 0.0
            or not math.isclose(optimum, score, abs_tol=1e-7)
            or not math.isclose(decision["bound"], score, abs_tol=1e-7)
        ):
            return ["false optimality bound"]
    elif (
        decision["status"] != "FEASIBLE"
        or decision["bound"] is not None
        or decision["gap"] is not None
    ):
        return ["status"]
    return []


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        return _check(data, decision, cfg)
    except (ValueError, TypeError, IndexError, KeyError, OverflowError, AttributeError) as exc:
        return [f"invalid input or decision: {exc}"]
