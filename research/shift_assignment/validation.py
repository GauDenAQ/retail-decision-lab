"""Bounded, visible-only schema for simulator recovery problems."""

from __future__ import annotations


def _ensure(ok, message):
    if not ok:
        raise ValueError(message)


def _num(x, hi, lo=0):
    _ensure(type(x) is int and lo <= x <= hi, "Integer outside the supported domain")


def _keys(x, names):
    _ensure(type(x) is dict and set(x) == set(names.split()), "Missing or extra public fields")


def validate(p):
    """Reject hidden fields, inconsistent prefixes and oversized combinatorial instances."""
    _keys(p, "jobs staff prior locked cut horizon absent extra change_fee queue_fee late_pct")
    for key in ("jobs", "staff", "prior", "locked", "absent"):
        _ensure(type(p[key]) is list, "Expected lists")
    n, m, h = len(p["jobs"]), len(p["staff"]), p["horizon"]
    _num(n, 300)
    _num(m, 24)
    _num(h, 480, 5)
    _num(p["cut"], h)
    _num(p["extra"], 5)
    _ensure(p["extra"] in (0, 5), "Only 0 or 5 extra minutes")
    _num(p["late_pct"], 100)
    _num(p["change_fee"], 10**7)
    _num(p["queue_fee"], 10**7)
    for s in p["staff"]:
        _keys(s, "region skills")
        _num(s["region"], 3)
        skills = s["skills"]
        _ensure(type(skills) is list and 1 <= len(skills) <= 3, "Skills")
        for v in skills:
            _num(v, 2)
        _ensure(skills == sorted(set(skills)), "Repeated or unordered skill")
    for i, q in enumerate(p["jobs"]):
        _keys(q, "id region skill minutes due value previous switch")
        _num(q["id"], i, i)
        _num(q["region"], 3)
        _num(q["skill"], 2)
        _num(q["value"], 10**8)
        _num(q["switch"], 10**7)
        _num(q["minutes"], 60, 10)
        _ensure(q["minutes"] % 5 == 0, "Not a 5-minute estimate")
        _num(q["due"], 720)
        if q["previous"] is not None:
            _num(q["previous"], m - 1)
    _ensure(len(p["absent"]) <= m and len(p["prior"]) == m and len(p["locked"]) <= n,
            "Wrong staff count")
    for j in p["absent"]:
        _num(j, m - 1)
    _ensure(p["absent"] == sorted(set(p["absent"])), "Absences are not canonical")
    idx = 0
    seen = set()
    for j, line in enumerate(p["prior"]):
        _ensure(type(line) is list and len(line) <= n, "Malformed published route")
        clock = total = 0
        for i in line:
            _num(i, n - 1)
            _ensure(i not in seen, "Duplicate appointment")
            seen.add(i)
            s, q = p["staff"][j], p["jobs"][i]
            _ensure(s["region"] == q["region"] and q["skill"] in s["skills"], "Original match")
            total += q["minutes"]
            _ensure(total <= h, "Original workload")
            if clock < p["cut"]:
                _ensure(idx < len(p["locked"]), "Missing started job")
                row = p["locked"][idx]
                _ensure(type(row) is list and len(row) == 4, "Observation schema")
                _num(row[0], i, i)
                _num(row[1], j, j)
                _num(row[2], clock, clock)
                _ensure(clock + q["minutes"] + 5 <= h, "Unsafe start in prefix")
                if row[3] is None:
                    _ensure(clock + q["minutes"] + 5 > p["cut"], "Already completed")
                    clock = p["cut"]
                else:
                    _num(row[3], p["cut"], clock + 1)
                    _ensure(row[3] - clock - q["minutes"] in (-5, 0, 5), "Unsupported duration")
                    clock = row[3]
                idx += 1
    _ensure(idx == len(p["locked"]), "Unobserved job claimed as locked")
