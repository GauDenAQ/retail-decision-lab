"""Minute dispatcher for the workshop. No API accepting external logs."""
from collections import defaultdict

from studies.queueing.policy import METHODS, Task, initial, priority, revise

METHODS_IN_SCOPE = ("baseline", "reference", "adaptive_edf", "candidate")


def roster(starts, skills, calendar):
    people = []
    for j, s in enumerate(starts):
        pause = s + 150 + ((j // 4) % 4) * 15 if calendar == "night" else None
        people.append(dict(id=j, skill=skills[j], start=s, end=s+360, pause=pause,
                           resume=None if pause is None else pause+15))
    return people


def free_minutes(person, t):
    if not person["start"] <= t < person["end"]:
        return 0
    if person["pause"] is not None:
        if t < person["pause"]:
            return person["pause"] - t
        if t < person["resume"]:
            return 0
    return person["end"] - t


def dispatch(data, reveal, calendar, method):
    """Compute an event history in elapsed minutes. Only task completion calls reveal."""
    if method not in METHODS_IN_SCOPE or calendar not in ("studio", "night"):
        raise ValueError("configuration")
    mode, rule, guard = METHODS[method]
    staff = data["staff"]
    if method == "baseline" and staff == ([3, 0, 1, 2]*17)[:34]:
        # Deliberate capacity failure. Preserve the first 34 published assignments.
        starts = initial([3, 0, 1, 2]*17, "fixed")[:34]
    else:
        starts = initial(staff, mode)
    people = roster(starts, staff, calendar)
    jobs = {q["id"]: q for q in data["jobs"]}
    arrivals, completions = defaultdict(list), defaultdict(list)
    for q in data["jobs"]:
        arrivals[q["release"]].append((q["id"], 0))
    busy = set()
    ready, visits, actions = [], {}, []
    waited = defaultdict(int)
    seen = 0
    for t in range(601):
        if t == 30 and mode == "adaptive":
            n = revise("adaptive", seen, data["history"])["moved"]
            starts[17:17+n] = [60]*n
            people = roster(starts, staff, calendar)
        for j, i, step in completions[t]:
            busy.remove(j)
            repeat = not step and reveal(i)
            visits[i, step]["returned"] = repeat
            if repeat:
                arrivals[t+12].append((i, 1))
        for i, step in arrivals[t]:
            q = jobs[i]
            if not step:
                seen += 1
            duration = (q["minutes"]+1)//2 if step else q["minutes"]
            ready.append(Task(i, t, (q["skill"]+step) % 3, duration, q["due"], waited[i], step))
            visits[i, step] = pending(i, step, t)
        if not ready:
            continue
        ready.sort(key=lambda task: priority(task, t, rule, guard))
        idle = (j for j in range(len(staff)) if j not in busy and free_minutes(people[j], t))
        for j in sorted(idle, key=lambda j: (staff[j] == 3, starts[j], j)):
            if not ready:
                break
            available = free_minutes(people[j], t)
            for p, task in enumerate(ready):
                if staff[j] not in (task.skill, 3) or task.minutes > available:
                    continue
                ready.pop(p)
                i, step = task.case, task.attempt
                busy.add(j)
                waited[i] += t-task.ready
                visits[i, step].update(worker=j, start=t, end=t+task.minutes)
                completions[t+task.minutes].append((j, i, step))
                actions.append([t, j, i])
                break
    if busy:
        raise ValueError("incomplete service")
    for t in range(601, 613):
        for i, step in arrivals[t]:
            visits[i, step] = pending(i, step, t)
    return people, [visits[k] for k in sorted(visits)], actions


def pending(i, step, minute):
    return dict(id=i, attempt=step, ready=minute, worker=None, start=None, end=None,
                returned=None)
