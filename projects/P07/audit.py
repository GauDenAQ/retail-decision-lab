"""Replay saved staff actions independently of model.py."""

import math
from collections import Counter


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    errors = []
    try:
        people = data["staff"]
        jobs = {q["id"]: q for q in data["jobs"]}
        if len(jobs) != len(data["jobs"]):
            errors.append("repeated job")
        queue = decision["queue"]
        if not isinstance(queue, list) or not isinstance(decision["rows"], list):
            return ["invalid assignments"]
        if not all(type(k) is int and k >= 0 for k in queue):
            return ["invalid queue"]
        if Counter(queue + [r["id"] for r in decision["rows"]]) != Counter(jobs.keys()):
            errors.append("duplicate, missing or unknown client")
        minutes = [0] * len(people)
        net = []
        for row in decision["rows"]:
            i, j = row["id"], row["staff"]
            if type(i) is not int or type(j) is not int or not 0 <= j < len(people):
                errors.append("invalid assignment")
                continue
            job, person = jobs[i], people[j]
            if person["region"] != job["region"]:
                errors.append("wrong area")
            if job["skill"] not in person["skills"]:
                errors.append("missing skill")
            if type(job["minutes"]) is not int or job["minutes"] <= 0:
                errors.append("invalid duration")
            minutes[j] += job["minutes"]
            net.append(job["value"])
            if job["previous"] is not None and job["previous"] != j:
                net.append(-job["switch"])
        for used, person in zip(minutes, people):
            if used > person["minutes"]:
                errors.append("staff overload")
            if (
                data["source"] == "simulation"
                and "shift_minutes" in cfg
                and person["minutes"] != cfg["shift_minutes"]
            ):
                errors.append("capacity mismatch")
        if not math.isclose(math.fsum(net), decision["objective"], rel_tol=1e-10, abs_tol=1e-8):
            errors.append("objective mismatch")
        if decision.get("status") not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("invalid status")
        if decision.get("bound") is not None and decision["bound"] + 1e-8 < decision["objective"]:
            errors.append("upper bound")
    except (TypeError, KeyError, ValueError, IndexError, OverflowError) as exc:
        errors.append(f"invalid schema {exc}")
    return errors
