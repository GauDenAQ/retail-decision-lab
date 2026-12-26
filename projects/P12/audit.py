"""Replay a saved experiment design using explicit path probabilities only."""

from __future__ import annotations

import math

from scipy.special import ndtri


def _num(v):
    return type(v) in (int, float) and math.isfinite(v)


def plan_value(data: dict, cfg: dict, row: dict) -> tuple[float, int]:
    """Scalar model reconstructed by summing stopping paths. No planner imports."""
    g, pairs, days, looks = (row[k] for k in ("segment", "pairs", "days", "looks"))
    if any(type(x) != int for x in (g, pairs, days, looks)) or g not in (0, 1, 2):
        raise ValueError("invalid row fields")
    if (pairs, days, looks) == (0, 0, 0):
        return 0.0, 0
    if looks not in (1, 2) or pairs <= 0 or pairs > 240 or pairs % (20 * looks):
        raise ValueError("invalid block or look count")
    cap = data["capacity"][g]
    if (
        cap <= 0
        or days > cfg.get("max_days", 28)
        or days <= 0
        or days % looks
        or days // looks != (pairs // looks + cap - 1) // cap
    ):
        raise ValueError("duration or recruitment capacity")
    delta = data["effect"][g]
    slots = data["traffic"][g]
    c = (data["unit_cost"][g] * pairs + data["day_cost"][g] * days) // looks
    n, duration = pairs // looks, days // looks
    threshold = float(-ndtri(cfg.get("alpha", 0.05) / (3 * looks)))
    mu = delta * math.sqrt(n) / (data["sd"][g] * math.sqrt(2))
    up = math.erfc((threshold - mu) / math.sqrt(2)) / 2
    down = math.erfc((threshold + mu) / math.sqrt(2)) / 2
    neutral = max(0.0, 1 - up - down)
    experiment = delta * n - c
    first_win = experiment + delta * (90 - duration) * slots
    if looks == 1:
        return up * first_win + (1 - up) * experiment, c
    second_win = 2 * experiment + delta * (90 - 2 * duration) * slots
    score = (
        up * first_win + down * experiment + neutral * (up * second_win + (1 - up) * 2 * experiment)
    )
    return score, c * 2


def _check(data: dict, d: dict, cfg: dict) -> list[str]:
    for k, lo, hi in (
        ("budget_k", 0, 5000),
        ("alpha", 0.001, 0.2),
        ("max_days", 0, 60),
        ("uncertainty", 0, 0.6),
        ("effect_scale", -1.0, 2.0),
        ("replications", 100, 40000),
    ):
        if k in cfg and (
            not _num(cfg[k])
            or not lo <= cfg[k] <= hi
            or (k in ("budget_k", "max_days", "replications") and int(cfg[k]) != cfg[k])
        ):
            return [f"invalid {k}"]
    for k in ("counts", "traffic", "capacity", "unit_cost", "day_cost", "sd", "effect"):
        if len(data[k]) != 3 or not all(_num(x) for x in data[k]):
            return ["invalid planning data"]
    if any(type(x) != int or x < 0 for x in data["counts"]):
        return ["segment counts"]
    n = sum(data["counts"])
    if n != cfg.get("n", n):
        return ["population mismatch"]
    for g in range(3):
        expected = max(8, round(240 * (data["counts"][g] + 10) / (n + 30))) if n else 0
        if (
            data["traffic"][g] != expected
            or data["capacity"][g] != expected // 7
            or data["unit_cost"][g] != g + 1
            or data["day_cost"][g] != 4 + 2 * g
            or data["sd"][g] != 4 + 3 * g
            or data["effect"][g] != cfg.get("effect_scale", 1.0) * (0.65, 1.7, 1.9)[g]
        ):
            return ["unexpected traffic, variance, effect or cost"]
    if not isinstance(d["rows"], list) or [r["segment"] for r in d["rows"]] != [0, 1, 2]:
        return ["invalid segment coverage"]
    ledger = [plan_value(data, cfg, row) for row in d["rows"]]
    score = math.fsum(value for value, _ in ledger)
    cost = sum(price for _, price in ledger)
    if type(d["committed"]) != int or d["committed"] != cost or cost > cfg.get("budget_k", 950):
        return ["invalid committed budget"]
    if not _num(d["objective"]) or not math.isclose(score, d["objective"], abs_tol=1e-7):
        return ["path value mismatch"]
    if d["status"] == "OPTIMAL":
        if (
            not _num(d["bound"])
            or not _num(d["gap"])
            or d["bound"] != d["objective"]
            or d["gap"] != 0
        ):
            return ["incorrect metadata"]
    elif d["status"] != "FEASIBLE" or d["bound"] is not None or d["gap"] is not None:
        return ["invalid status"]
    return []


def check(data: dict, d: dict, cfg: dict) -> list[str]:
    try:
        return _check(data, d, cfg)
    except (KeyError, ValueError, TypeError, OverflowError, AttributeError, IndexError) as exc:
        return [f"invalid P12 input: {exc}"]
