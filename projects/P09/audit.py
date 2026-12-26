"""Trace replay. A validation pass has no access to the online dispatcher."""

from __future__ import annotations

import math
from collections import defaultdict


def _quantile(samples: list[int], q: float) -> float | None:
    if not samples:
        return None
    x = (len(samples) - 1) * q
    lo, hi = math.floor(x), math.ceil(x)
    return samples[lo] + (x - lo) * (samples[hi] - samples[lo])


def replay(
    data: dict, shifts: list, rows: list, queue: list, rework: list
) -> tuple[list[str], dict]:
    """Check hard constraints and partition the released cases, including rework."""
    errors = []
    if not all(type(field) is list for field in (shifts, rows, queue, rework)):
        return ["invalid trace schema"], {}
    if len(shifts) != len(data["staff"]) or any(
        type(x) is not int or x not in (0, 1) for x in shifts
    ):
        return ["invalid shift"], {}
    if data["rework_delay"] < 0 or any(k not in range(4) for k in data["staff"]):
        return ["invalid staff or delay"], {}
    jobs = {q["id"]: q for q in data["jobs"]}
    if len(jobs) != len(data["jobs"]):
        errors.append("duplicate case id")
    for group in (queue, rework):
        if any(type(i) is not int or i not in jobs for i in group) or len(set(group)) != len(group):
            return ["unknown or duplicate queue/rework id"], {}
    history = defaultdict(list)
    timeline = defaultdict(list)
    used = 0
    for row in rows:
        i, j, attempt, ready, start, end = (
            row[k] for k in ("id", "staff", "attempt", "ready", "start", "end")
        )
        if (
            not all(type(x) is int for x in (i, j, attempt, ready, start, end))
            or i not in jobs
            or not 0 <= j < len(shifts)
            or attempt not in (0, 1)
        ):
            return ["unknown case, worker or timestamp"], {}
        q = jobs[i]
        skill = (q["skill"] + attempt) % 3
        if data["staff"][j] not in (3, skill):
            errors.append("skill mismatch")
        opening = shifts[j] * 240
        if not (opening <= start < end <= opening + 360 and start >= ready):
            errors.append("work outside shift or before release")
        if end - start != (math.ceil(q["minutes"] / 2) if attempt else q["minutes"]):
            errors.append("invalid duration")
        used += end - start
        history[i].append(row)
        timeline[j].append((start, end))
    for intervals in timeline.values():
        intervals.sort()
        if any(a[1] > b[0] for a, b in zip(intervals, intervals[1:])):
            errors.append("worker overlap")
    repeat, pending = set(rework), set()
    waits = []
    ontime = 0
    late_completed = 0
    for i, job in jobs.items():
        actions = sorted(history[i], key=lambda x: x["attempt"])
        if not actions:
            if i in repeat:
                errors.append("rework before first service")
            waits.append(600 - job["release"])
            pending.add(i)
            continue
        needed = 2 if i in repeat else 1
        if len(actions) > needed or [x["attempt"] for x in actions] != list(range(len(actions))):
            errors.append("missing or repeated service")
            continue
        if actions[0]["ready"] != job["release"]:
            errors.append("original release changed")
        wait = actions[0]["start"] - job["release"]
        if needed == 2:
            new_time = actions[0]["end"] + data["rework_delay"]
            if len(actions) == 2:
                if actions[1]["ready"] != new_time:
                    errors.append("rework release changed")
                wait += actions[1]["start"] - new_time
            else:
                wait += max(0, 600 - new_time)
        waits.append(wait)
        if len(actions) != needed:
            pending.add(i)
        elif actions[-1]["end"] <= job["due"]:
            ontime += 1
        else:
            late_completed += 1
    if pending != set(queue) or ontime + late_completed + len(pending) != len(jobs):
        errors.append("case conservation")
    waits.sort()
    total = len(jobs)
    return errors, dict(
        kpi=ontime,
        on_time=ontime,
        late_completed=late_completed,
        late_pct=100 * (late_completed + len(pending)) / max(1, total),
        released=total,
        completed=ontime + late_completed,
        backlog=len(pending),
        p50_wait_min=_quantile(waits, 0.5),
        p95_wait_min=_quantile(waits, 0.95),
        long_wait_count=sum(w > data["long_wait"] for w in waits),
        repeat_required=len(rework),
        repeat_done=sum(row["attempt"] for row in rows),
        service_min=used,
    )


def _forecast_order(data: dict, shifts: list, strategy: str) -> list[tuple]:
    """Minute-by-minute reference, independent of the event heap. No rework in forecast."""
    upcoming = defaultdict(list)
    for q in data["jobs"]:
        upcoming[q["release"]].append(q)
    staff = data["staff"]
    order = sorted(range(len(staff)), key=lambda j: (staff[j] == 3, shifts[j], j))
    free_at = [240 * s for s in shifts]
    close = [t + 360 for t in free_at]
    waiting, record = [], []

    def priority(q: dict):
        primary = q["release"]
        if strategy == "edf":
            primary = q["due"]
        if strategy == "slack":
            primary = q["due"] - q["minutes"]
        return primary, q["release"], q["id"]

    for minute in range(600):
        if minute in upcoming:
            waiting.extend(upcoming[minute])
            waiting.sort(key=priority)
        elif minute not in free_at:
            continue
        for j in order:
            if not waiting:
                break
            if not free_at[j] <= minute < close[j]:
                continue
            for index, q in enumerate(waiting):
                if staff[j] in (3, q["skill"]) and minute + q["minutes"] <= close[j]:
                    free_at[j] = minute + q["minutes"]
                    record.append((minute, j, q["id"]))
                    waiting.pop(index)
                    break
    return record


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        if decision.get("strategy") not in {"fifo", "edf", "slack"}:
            return ["unknown dispatch policy"]
        errors, metrics = replay(data, decision["shifts"], decision["rows"], decision["queue"], [])
        if decision["objective"] != metrics.get("kpi"):
            errors.append("objective mismatch")
        if not errors:
            observed = [(r["start"], r["staff"], r["id"]) for r in decision["rows"]]
            expected = _forecast_order(data, decision["shifts"], decision["strategy"])
            if observed != expected:
                errors.append("dispatch strategy mismatch")
        if decision.get("status") not in {"FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("unsupported status")
        return errors
    except (TypeError, ValueError, KeyError, IndexError, OverflowError) as exc:
        return [f"invalid trace {exc}"]
