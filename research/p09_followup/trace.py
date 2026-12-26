"""Cross-check event order without the event heap or its queue selection function."""

from collections import defaultdict


def _rank(task: tuple, policy: str) -> tuple:
    index, _, ready, minutes, _, due = task
    if policy == "fifo":
        primary = ready
    elif policy == "edf":
        primary = due
    elif policy == "slack":
        primary = due - minutes
    else:
        raise ValueError(policy)
    return primary, ready, index


def reference(data: dict, shifts: list[int], policy: str, reveal) -> dict:
    """A minute clock, ordered ready list and separate completion calendar."""
    jobs = {j["id"]: j for j in data["jobs"]}
    if len(jobs) != len(data["jobs"]) or len(shifts) != len(data["staff"]):
        raise ValueError("Invalid trace inputs")
    events, done = defaultdict(list), defaultdict(list)
    for i, j in jobs.items():
        events[j["release"]].append((i, 0, j["release"], j["minutes"], j["skill"], j["due"]))
    order = sorted(range(len(shifts)), key=lambda j: (data["staff"][j] == 3, shifts[j], j))
    free = [shift * 240 for shift in shifts]
    finish = [start + 360 for start in free]
    waiting = []
    actions, repeats, completed = [], [], {}
    for t in range(601):
        for i, attempt in done[t]:
            if not attempt and reveal(i):
                j = jobs[i]
                repeats.append(i)
                next_time = t + data["rework_delay"]
                events[next_time].append((
                    i, 1, next_time, (j["minutes"] + 1) // 2, (j["skill"] + 1) % 3, j["due"]
                ))
            else:
                completed[i] = t
        if events[t]:
            waiting.extend(events[t])
            waiting.sort(key=lambda task: _rank(task, policy))
        for j in order:
            if not waiting:
                break
            if not free[j] <= t < finish[j]:
                continue
            for pos, (i, attempt, ready, minutes, skill, _) in enumerate(waiting):
                if data["staff"][j] not in (3, skill) or t + minutes > finish[j]:
                    continue
                waiting.pop(pos)
                free[j] = t + minutes
                actions.append(dict(id=i, staff=j, attempt=attempt, ready=ready, start=t, end=free[j]))
                done[free[j]].append((i, attempt))
                break
    return dict(
        rows=actions, queue=sorted(set(jobs) - set(completed)),
        rework=sorted(repeats),
        on_time=sum(end <= jobs[i]["due"] for i, end in completed.items()),
    )


def verified(data: dict, shifts: list[int], policy: str, reveal, observed: dict) -> set[int]:
    """Return identifiers meeting the deadline after all mandatory repeat work."""
    expected = reference(data, shifts, policy, reveal)
    if observed != expected:
        raise ValueError("Independent minute replay disagrees with dispatch trace")
    due = {j["id"]: j["due"] for j in data["jobs"]}
    final = {row["id"]: row["end"] for row in observed["rows"]}
    pending = set(observed["queue"])
    ontime = {i for i in final if i not in pending and final[i] <= due[i]}
    if len(ontime) != observed["on_time"]:
        raise ValueError("Deadline count mismatch")
    return ontime
