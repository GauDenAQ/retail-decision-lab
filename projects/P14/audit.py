"""Reader-side checks. No matrix construction or assignment routine is imported."""

from __future__ import annotations

import math
from collections import Counter


def _int(value: object, upper: int, label: str) -> int:
    if type(value) is not int or not 0 <= value <= upper:
        raise ValueError(label)
    return value


def _finite(value: object) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Expected a finite value")
    return value


def _config(cfg: dict, key: str, default: int, high: int) -> int:
    val = _finite(cfg.get(key, default))
    if val != int(val) or not 0 <= val <= high:
        raise ValueError(key)
    return int(val)


def _table(rows: list, name: str, limit: int) -> dict:
    if not isinstance(rows, list) or len(rows) > limit:
        raise ValueError(name)
    index = {}
    for row in rows:
        i = _int(row["id"], len(rows) - 1, "invalid id")
        if i in index:
            raise ValueError(f"duplicate {name}")
        index[i] = row
        for pos in ("x", "y"):
            _int(row[pos], 100_000, pos)
    return index


def validate(data: dict, decision: dict, cfg: dict) -> None:
    people = _table(data["people"], "people", 1000)
    sites = _table(data["sites"], "sites", 12)
    n, m = len(people), len(sites)
    if n != cfg.get("n", n):
        raise ValueError("wrong population")
    p = min(m, _config(cfg, "open_count", 3, 8))
    radius = _config(cfg, "radius_m", 3500, 10000)
    pct = _config(cfg, "remote_pct", 50, 100)
    capacity_pct = _config(cfg, "capacity_pct", 24, 100)
    if data.get("capacity_pct", capacity_pct) != capacity_pct:
        raise ValueError("wrong capacity scenario")
    for row in people.values():
        if type(row["remote"]) is not bool or not 0 <= _finite(row["prob"]) <= 1:
            raise ValueError("invalid person")
    for site in sites.values():
        _int(site["capacity"], 1_000_000, "capacity")
    selected = decision["opened"]
    if not isinstance(selected, list) or len(selected) != p:
        raise ValueError("wrong number of sites")
    if len({_int(j, m - 1, "invalid site") for j in selected}) != p:
        raise ValueError("site listed twice")
    if type(decision["rows"]) is not list:
        raise ValueError("assignment list required")
    assigned, loads = set(), Counter()
    metres = 0
    for row in decision["rows"]:
        i = _int(row["id"], n - 1, "unknown customer")
        j = _int(row["site"], m - 1, "unknown site")
        if i in assigned or j not in selected:
            raise ValueError("duplicate or closed")
        assigned.add(i)
        loads[j] += 1
        if loads[j] > sites[j]["capacity"]:
            raise ValueError("capacity exceeded")
        d = sum(abs(sites[j][pos] - people[i][pos]) for pos in ("x", "y"))
        if d > radius:
            raise ValueError("distance exceeded")
        metres += d
    remote = {i for i in people if people[i]["remote"]}
    if 100 * len(assigned & remote) < pct * len(remote):
        raise ValueError("remote quota")
    if _int(decision["metres"], radius * n, "metres") != metres:
        raise ValueError("distance total mismatch")
    expected = len(assigned) - metres / (n * radius + 1)
    if abs(expected - _finite(decision["objective"])) > 1e-9:
        raise ValueError("objective mismatch")
    if decision["status"] == "OPTIMAL":
        if abs(_finite(decision["bound"]) - expected) > 1e-9 or _finite(decision["gap"]) != 0:
            raise ValueError("certificate fields")
    elif decision["status"] != "FEASIBLE":
        raise ValueError("no usable solution")
    elif decision["bound"] is not None or decision["gap"] is not None:
        raise ValueError("unexpected certificate")


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        validate(data, decision, cfg)
    except (ValueError, KeyError, TypeError, OverflowError, IndexError) as err:
        return [f"P14 validation failed: {err}"]
    return []
