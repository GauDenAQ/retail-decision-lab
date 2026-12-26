"""Reader-side check using plain JSON and scalar arithmetic. No solver imports."""

from __future__ import annotations

import math


def _number(x: object) -> bool:
    return type(x) in (float, int) and math.isfinite(x)


def _policy(cfg: dict) -> dict:
    valid = {
        "elasticity": (1.0, 0.0, 3.0),
        "usage": (1.0, 0.0, 2.0),
        "waiver_scale": (1.0, 0.0, 3.0),
        "fee_scale": (1.0, 0.25, 3.0),
        "overhead": (0.85, 0.0, 5.0),
        "max_tiers": (3, 2, 3),
    }
    params = {}
    for name, (default, lo, hi) in valid.items():
        value = cfg.get(name, default)
        if not _number(value) or not lo <= value <= hi:
            raise ValueError(f"parameter {name}")
        params[name] = value
    if params["max_tiers"] not in (2, 3):
        raise ValueError("max_tiers")
    return params


def _validate_market(data: dict, cfg: dict) -> None:
    n = len(data["id"])
    if n != cfg.get("n", n):
        raise ValueError("population size")
    if any(type(i) != int for i in data["id"]) or sorted(data["id"]) != list(range(n)):
        raise ValueError("duplicate or invalid id")
    for key in ("income", "balance", "spend", "segment", "activity", "digital"):
        if len(data[key]) != n or any(not _number(x) or x < 0 for x in data[key]):
            raise ValueError(f"invalid {key}")
    if any(type(x) != int or x > 2 for x in data["segment"]):
        raise ValueError("segment")
    if any(x > 1 for col in ("activity", "digital") for x in data[col]):
        raise ValueError("bounded feature")


def _validate_rows(rows: list, p: dict) -> None:
    if not isinstance(rows, list) or not 2 <= len(rows) <= p["max_tiers"]:
        raise ValueError("invalid number of packages")
    for j, row in enumerate(rows):
        if set(row) != {"tier", "fee", "waiver", "benefit"}:
            raise ValueError("unexpected package fields")
        if type(row["tier"]) != int or row["tier"] != j + 1:
            raise ValueError("invalid or duplicate tier")
        if type(row["benefit"]) != int or row["benefit"] not in (1, 2):
            raise ValueError("invalid benefit")
        for key, pool, factor in (
            ("fee", ((15, 25, 39), (49, 65, 79), (95, 119, 149)), p["fee_scale"]),
            ("waiver", ((15000, 30000), (45000, 70000), (85000, 120000)), p["waiver_scale"]),
        ):
            if not _number(row[key]) or row[key] not in (v * factor for v in pool[j]):
                raise ValueError(f"invalid {key} for tier {j + 1}")


def recompute(data: dict, rows: list, cfg: dict, truth: dict | None = None) -> float:
    """Reconstruct each month's cash flows and the mutually exclusive probabilities."""
    p = _policy(cfg)
    months = (1.0, 1.0, 1.12, 1.24, 1.13, 0.94, 0.88, 0.91, 0.96, 0.9, 0.94, 0.98)
    total = []
    for i, customer in enumerate(data["id"]):
        demand = sensitivity = 1.0
        if truth is not None:
            demand = float(truth["demand"][customer])
            sensitivity = float(truth["sensitivity"][customer])
        seg, a, d = (data[col][i] for col in ("segment", "activity", "digital"))
        spend = data["spend"][i]
        stay, loose = math.exp(0.2 + a - d / 5), math.exp(0.05 + d / 2)
        units = stay + loose + 1
        amount = stay * (60 + 0.018 * spend) + loose * (12 + 0.0144 * spend)
        reference = amount / units
        for plan in rows:
            # The integration adapter may quote only the second or third tier.
            j = plan["tier"] - 1
            fee = plan["fee"] if data["balance"][i] < plan["waiver"] else 0.0
            premium = plan["benefit"] == 2
            per_use = (10, 25, 48)[j] * (1.5 if premium else 1.0)
            propensity = (0.08 + 0.42 * a + 0.28 * d) * p["usage"] * demand
            annual, used = 0.0, 0.0
            for season in months:
                take = min(1.0, season * propensity)
                used += take
                more = (0.05 + 0.025 * j + 0.025 * premium) * spend * season * take
                annual += 0.0015 * spend * season + 0.009 * more + fee - 2 - j - take * per_use
            affinity = 0.48 * d + 0.30 * a + 0.30 * math.log(1 + data["income"][i] / 16000)
            benefit = (0.36 + 0.29 * j + 0.34 * premium) * used / 6
            fee_effect = (0.063 - 0.017 * seg - 0.004 * d) * p["elasticity"] * sensitivity * fee
            weight = demand * math.exp(affinity - 0.68 * abs(seg - j) + benefit - fee_effect)
            units += weight
            amount += weight * annual
        total.append(amount / units - reference - 12 * len(rows) * p["overhead"])
    return math.fsum(total)


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        _validate_market(data, cfg)
        p = _policy(cfg)
        rows = decision["rows"]
        _validate_rows(rows, p)
        actual = recompute(data, rows, cfg)
        reported = decision["objective"]
        if not _number(reported) or not math.isclose(reported, actual, rel_tol=1e-10, abs_tol=1e-7):
            return ["forecast mismatch"]
        if decision["status"] == "OPTIMAL":
            if (
                not _number(decision["bound"])
                or not _number(decision["gap"])
                or decision["gap"] != 0
                or decision["bound"] != reported
                or decision["examined"] != (144 if p["max_tiers"] == 2 else 1872)
            ):
                return ["inconsistent optimality metadata"]
        elif (
            decision["status"] != "FEASIBLE"
            or decision["bound"] is not None
            or decision["gap"] is not None
        ):
            return ["invalid heuristic metadata"]
    except (KeyError, IndexError, TypeError, ValueError, OverflowError, AttributeError) as exc:
        return [f"malformed P02 data or decision: {exc}"]
    return []
