"""Read persisted records and explicitly sort past shortfall paths by minimum."""

from __future__ import annotations

import math


def _integer(value: object, low: int = -10**8, high: int = 10**8) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError("integer out of range")
    return value


def _list(values: list, length: int) -> list:
    if type(values) is not list or len(values) != length:
        raise ValueError("wrong list length")
    return values


def _config(cfg: dict, key: str, default: int, start: int, stop: int) -> int:
    value = cfg.get(key, default)
    if type(value) not in (int, float) or not start <= value <= stop or value != int(value):
        raise ValueError(key)
    return int(value)


def _money(path: list) -> None:
    for v in _list(path, 7):
        _integer(v)


def _validate(record: dict) -> None:
    _integer(record["scale"], 1)
    _integer(record["recent"], 0, 3)
    if type(record["consent"]) is not bool:
        raise ValueError("consent")
    for amount in _list(record["balance"], 13):
        _integer(amount, 0)
    for path in _list(record["plan"], 13):
        _money(path)
    errors = _list(record["residual"], 12)
    for t, day in enumerate(_list(record["known"], 12)):
        _integer(day, 7 * (t - 11), 10000)
        if day <= 0:
            _money(errors[t])
        elif errors[t] is not None:
            raise ValueError("outcome not yet known")


def _minimum(account: dict, w: int, errors=None) -> int:
    remaining = account["balance"][w]
    lowest = float("inf")
    for d, delta in enumerate(account["plan"][w]):
        remaining += delta if errors is None else delta + errors[d]
        lowest = min(lowest, remaining)
    return int(lowest)


def _score(records: list, policy: str, fixed: int, miss: int, false: int) -> tuple:
    grid = [0, 10, 20, 30, 40, 50, 70, 90] if policy == "quantile" else [None]
    ids = {q: set() for q in grid}
    alerts = dict.fromkeys(grid, 0)
    hits = dict.fromkeys(grid, 0)
    for person in records:
        if not person["consent"] or person["recent"] >= 2:
            continue
        for week in range(8, 13):
            if week < 12 and person["known"][week] > 0:
                continue
            if policy == "fixed":
                trigger = [None] if person["balance"][week] <= fixed else []
            elif policy == "planned":
                trigger = [None] if _minimum(person, week) < 0 else []
            else:
                candidates = sorted(
                    _minimum(person, week, person["residual"][j])
                    for j in range(week) if person["known"][j] <= 7 * (week - 12)
                )
                if not candidates:
                    candidates = [_minimum(person, week)]
                trigger = [
                    q for q in grid if q and candidates[math.ceil(q * len(candidates) / 100) - 1] < 0
                ]
            if week == 12:
                for q in trigger:
                    ids[q].add(person["id"])
            else:
                short = _minimum(person, week, person["residual"][week]) < 0
                for q in trigger:
                    alerts[q] += 1
                    hits[q] += int(short)
    scores = {
        q: 10 * (miss + false) * hits[q] - (10 * false + 2) * alerts[q] for q in grid
    }
    selected = max(grid, key=lambda q: (scores[q], -alerts[q]))
    paths = [
        dict(q=q, score=scores[q] / 10, alerts=alerts[q], true_hits=hits[q]) for q in grid
    ]
    return selected, scores[selected] / 10, ids[selected], paths


def _exact(actual: object, expected: object) -> bool:
    return type(actual) in (float, int) and math.isfinite(actual) and actual == expected


def validate(data: dict, decision: dict, cfg: dict) -> None:
    fixed = _config(cfg, "fixed_k", 500, 0, 20000)
    miss = _config(cfg, "miss_points", 5, 0, 20)
    false = _config(cfg, "false_points", 2, 0, 20)
    _config(cfg, "shock_pct", 0, -100, 300)
    people = data["accounts"]
    n = len(people)
    _list(people, cfg.get("n", n))
    if len({_integer(p["id"], 0, n - 1) for p in people}) != n:
        raise ValueError("duplicate account")
    for person in people:
        _validate(person)
    policy = decision["policy"]
    if policy not in ("fixed", "planned", "quantile"):
        raise ValueError("policy")
    q, score, expected, results = _score(people, policy, fixed, miss, false)
    if type(decision["q"]) is not type(q) or decision["q"] != q:
        raise ValueError("chosen quantile")
    if not _exact(decision["objective"], score):
        raise ValueError("validation score")
    if decision["validation"] != results:
        raise ValueError("validation grid")
    rows = _list(decision["rows"], len(expected))
    chosen = set()
    for row in rows:
        index = _integer(row["id"], 0, n - 1)
        _integer(row["day"], 0, 0)
        if index in chosen:
            raise ValueError("duplicate notice")
        chosen.add(index)
    if chosen != expected:
        raise ValueError("incorrect recipient list")
    if policy == "quantile":
        if decision["status"] != "OPTIMAL" or not _exact(decision["bound"], score):
            raise ValueError("certificate")
        if not _exact(decision["gap"], 0):
            raise ValueError("gap")
    elif (
        decision["status"] != "FEASIBLE" or decision["bound"] is not None
        or decision["gap"] is not None
    ):
        raise ValueError("baseline status")


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        validate(data, decision, cfg)
    except (ValueError, KeyError, TypeError, OverflowError, IndexError) as err:
        return [f"P15 validation failed: {err}"]
    return []
