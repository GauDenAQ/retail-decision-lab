"""Pure policies. Observe a count at review and released tasks at dispatch."""

from __future__ import annotations

from math import exp, log
from typing import NamedTuple


class Task(NamedTuple):
    case: int
    ready: int
    skill: int
    minutes: int
    due: int
    waited: int  # waiting accumulated on a previous visit
    attempt: int


# (initial roster / adjustment, dispatch, wait threshold in minutes)
METHODS = {
    "baseline": ("fixed", "edf", None),
    "reference": ("roster", "edf", None),
    "p09": ("roster", "slack", None),
    "fifo": ("fixed", "fifo", None),
    "trigger": ("trigger", "edf", None),
    "adaptive_edf": ("adaptive", "edf", None),
    "static_guard": ("roster", "rescue", 90),
    "unguarded": ("adaptive", "rescue", None),
    "candidate": ("adaptive", "rescue", 90),
}


def initial(staff: list[int], mode: str) -> list[int]:
    """Use the archived P09 optimal plan for its single, fixed staffing forecast."""
    if staff != [3, 0, 1, 2] * 17:
        raise ValueError("Roster is only certified for the standard P09 profile")
    if mode == "fixed":
        counts, starts = [0] * 4, []
        for k in staff:
            starts.append(240 * ((k + counts[k]) % 2))
            counts[k] += 1
        return starts
    if mode not in ("roster", "trigger", "trigger24", "adaptive"):
        raise ValueError("Unknown schedule")
    # P09 HiGHS solution [4,4,4,5] early by skill, first workers in each group.
    return [0] * 17 + [240] * 51


def paths(history: list[list[float]], observed: int) -> tuple[list[float], list[list[float]]]:
    """Tempered Poisson update for a count known strictly before minute 30."""
    if type(observed) is not int or observed < 0:
        raise ValueError("Invalid count")
    hourly = [sum(column) for column in zip(*history, strict=True)]
    if len(hourly) != 10 or len(history) != 3 or not all(0 < v < float("inf") for v in hourly):
        raise ValueError("Invalid forecast")
    # Public P09 history implies 750 expected cases and 29.376 staff-min/case.
    minutes_per_case = sum(hourly) / 750
    logs, profiles = [], []
    for h, prior in enumerate((0.55, 0.20, 0.15, 0.10)):
        work = [sum(hourly[: h + 1]), *hourly[h + 1 :], *([0.0] * h)]
        mean = work[0] / (2 * minutes_per_case)
        logs.append(log(prior) + 0.5 * (observed * log(mean) - mean))
        work[0] = observed * minutes_per_case + work[0] / 2
        profiles.append(work)
    weights = [exp(v - max(logs)) for v in logs]
    return [v / sum(weights) for v in weights], profiles


def cost(work: list[float], moved: int) -> float:
    """Fluid overload proxy. Full shifts, no overtime or new workers."""
    backlog = area = 0.0
    for h, need in enumerate(work):
        active = 17 * (h < 6) + (51 - moved) * (h >= 4) + moved * (1 <= h < 7)
        backlog = max(0.0, backlog + need - 0.92 * 60 * active)
        area += backlog
    return area + 4 * backlog


def revise(mode: str, observed: int, history: list[list[float]]) -> dict:
    if mode in ("trigger", "trigger24"):
        limit = 20 if mode == "trigger" else 24
        return {"seen": observed, "moved": limit if observed >= 23 else 0}
    if mode != "adaptive":
        raise ValueError("No intraday review for this method")
    weights, profiles = paths(history, observed)
    losses = []
    for count in range(0, 25, 4):
        costs = [cost(profile, count) for profile in profiles]
        expected = sum(w * c for w, c in zip(weights, costs))
        losses.append(round(0.9 * expected + 0.1 * max(costs) + 15 * count, 6))
    return {
        "seen": observed,
        "moved": 4 * losses.index(min(losses)),
        "weights": [round(w, 9) for w in weights],
        "loss": losses,
    }


def priority(q: Task, now: int, rule: str, guard: int | None) -> tuple:
    tie = (q.ready, q.case)
    if rule == "fifo":
        return tie
    if rule == "edf":
        return (q.due, *tie)
    if rule == "slack":
        return (q.due - q.minutes, *tie)
    if rule != "rescue":
        raise ValueError("Unknown priority")
    age = now - q.ready + q.waited
    if guard is not None and age >= guard:
        return (0, -age, q.due, *tie)
    if now + q.minutes <= q.due:
        return (1, q.due, q.minutes, *tie)
    return (2, -age, q.due, *tie)


def choose(ready: list[Task], now: int, worker_skill: int, left: int,
           rule: str, guard: int | None) -> Task | None:
    compatible = (q for q in ready if worker_skill in (3, q.skill) and q.minutes <= left)
    return min(compatible, key=lambda q: priority(q, now, rule, guard), default=None)
