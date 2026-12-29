"""Independent interval accounting and a direct, unsorted replay of the proposed rule."""

from collections import defaultdict

from quality.field.review import check_shifts


def check(data, hidden, label, log, metrics):
    """Verify the entire schedule, then recover per-case SLA for subgroup analysis."""
    cases = [(q["release"], q["due"], q["skill"], q["minutes"], hidden[q["id"]])
             for q in data["jobs"]]
    check_shifts(label, cases, log, metrics)
    ends = [601] * len(cases)
    for now, _, i in log["actions"]:
        duration = cases[i][3]
        ends[i] = now + (duration if ends[i] == 601 else (duration + 1) // 2)
    for i in log["queue"]:
        ends[i] = 601
    completed = tuple(t <= row[1] for t, row in zip(ends, cases, strict=True))
    if sum(completed) != metrics["on_time"]:
        raise ValueError("SLA mismatch")
    if label == "proposed":
        replay(cases, log)
    return completed


def replay(cases, log):
    """Rebuild the winning policy independently, minute by minute, without its code."""
    first = sum(row[0] < 30 for row in cases)
    recent = sum(60 <= row[0] <= 89 for row in cases)
    head = [r["moved"] for r in log["reviews"]]
    if head != [0, 24 * (first > 22 and recent > 19)]:
        raise ValueError("Wrong review")
    # The shared accounting check has already verified shift openings and consent.
    staff = sorted(range(68), key=lambda j: (j % 4 == 0, log["starts"][j], j))
    available = list(log["starts"])
    arrivals, waiting = defaultdict(list), {}
    for i, (start, _, skill, minutes, _) in enumerate(cases):
        arrivals[start].append((i, start, minutes, skill, 0, False))
    it = iter(log["actions"])
    for t in range(600):
        for row in arrivals[t]:
            waiting[row[0]] = row
        if not waiting:
            continue
        for j in staff:
            s = log["starts"][j]
            b = s + (150, 165, 180, 195)[j % 16 // 4]
            stop = b if t < b else s + 360
            if available[j] > t or b <= t < b + 15 or t >= stop:
                continue
            chosen = None
            for i, ready, minutes, skill, prev, repeat in waiting.values():
                if j % 4 not in (0, skill + 1) or t + minutes > stop:
                    continue
                due = cases[i][1]
                age = t - ready + prev
                target = t + 3 * (120 - age)
                if due >= t + minutes:
                    target = min(target, due if due == 600 else due - minutes / 4)
                tie = 5 * minutes - age if due == 600 else 0
                rank = (target, tie, ready, i)
                if chosen is None or rank < chosen:
                    chosen = rank
            if chosen is None:
                continue
            i, ready, minutes, skill, prev, repeat = waiting.pop(chosen[-1])
            if next(it, None) != [t, j, i]:
                raise ValueError("Dispatch mismatch")
            available[j] = t + minutes
            if cases[i][4] and not repeat:
                back = available[j] + 12
                arrivals[back].append((i, back, -(-minutes // 2), (skill+1) % 3,
                                       prev + t - ready, True))
    if next(it, None) is not None:
        raise ValueError("Extra dispatch")
