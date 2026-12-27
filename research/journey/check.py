"""Independent audit of policy certificates, observation timing and potential outcomes."""
from math import prod

import numpy as np

from .world import CONDITIONS, NOTICE, draw, hashes

COST = {"chat": [3, 5, 4, 3], "call": [7, 11, 8, 6]}
NAMES = ("none", "fifo", "rate", "rolling", "booked", "candidate", "timing_now", "timing_wait")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def equal(actual, expected, why):
    require(type(actual) is type(expected), why+" type")
    if type(expected) is list:
        require(len(actual) == len(expected), why+" length")
        for value, target in zip(actual, expected):
            equal(value, target, why)
    elif type(expected) is dict:
        require(actual.keys() == expected.keys(), why+" fields")
        for k in expected:
            equal(actual[k], expected[k], why+"."+k)
    elif type(expected) is float:
        require(abs(actual-expected) <= 1.1e-8, why)
    else:
        require(actual == expected, why)


def delta(q, step, t, channel):
    p = q.p[step]
    fraction = q.lift[t][int(channel == "call")]
    floor = p*(.4 + q.digital/4) if t else 0.
    changed = min(1., max(floor, p+(1-p)*fraction))
    return (changed-p)*prod(q.p[step+1:])/(1-floor)


def value(q, stage, t, channel, prebook=False):
    if not prebook:
        return round(delta(q, stage, t, channel)*1e9)
    # Product of earlier pass probabilities, independent of the policy recursion.
    early = [z*(.4+q.digital/4) for z in q.p]
    return round(1e9*.92*sum(prod(early[stage:j])*(1-early[j])*delta(q, j, 1, channel)
                             for j in range(stage, 4)))


def menus(cases, kind, seen=None, used=()):
    groups = {}
    for q in cases:
        if not q.consent or q.recent >= 2 or q.id in used:
            continue
        j = q.stage
        if seen is not None:
            j, ok = seen[q.id]
            if not ok or j == 4:
                continue
        options = []
        for t in ([0, 1] if kind == "joint" else [int(seen is not None)]):
            if q.age + 24*(t or kind == "matched") > 72:
                continue
            for c, lengths in COST.items():
                if c == "chat" and q.digital < .25:
                    continue
                book = kind == "joint" and t == 1
                v = value(q, j, t, c, book)
                width = max(lengths[j:]) if book or kind == "matched" else lengths[j]
                if v > 0:
                    options.append((t, c, width, v))
        if options:
            groups[q.id] = options
    return groups


def certify(groups, chosen, caps):
    """Check the witness at each required prefix budget, with a padded flat DP.
    chosen maps i to (period, channel). No reconstruction or policy imports.
    """
    require(chosen.keys() <= groups.keys(), "unknown scheduled case")
    stride = caps[1]+12  # padding wider than any y decrement
    unreachable = -(10**16)
    left = caps[0]*stride+caps[1]
    dp = np.zeros((caps[0]+1)*stride, dtype=np.int64)
    dp.reshape(-1, stride)[:, caps[1]+1:] = unreachable
    needed = {}
    for i in reversed(groups):
        needed[i] = left
        if i in chosen:
            t, c = chosen[i]
            matches = [m for day, name, m, v in groups[i] if (day, name) == (t, c)]
            require(len(matches) == 1, "ineligible")
            left -= matches[0]*(1 if t else stride)
            require(left >= 0 and left % stride <= caps[1], "minutes over cap")
    for i, options in groups.items():
        new = dp.copy()
        b = needed[i]
        optimum, witness = int(dp[b]), None
        for t, channel, cost, points in options:
            offset = cost if t else cost*stride
            if b >= offset and int(dp[b-offset])+points > optimum:
                optimum, witness = int(dp[b-offset])+points, (t, channel)
            if offset < len(dp):
                np.maximum(new[offset:], dp[:-offset]+points, out=new[offset:])
        require(chosen.get(i) == witness, "DP witness or tie")
        new.reshape(-1, stride)[:, caps[1]+1:] = unreachable
        dp = new


def rank_check(groups, selected, cases, cap, oldest=False):
    if oldest:
        order = sorted(groups, key=lambda i: (-cases[i].age, i))
        choices = [(i, a) for i in order for a in sorted(
            groups[i], key=lambda z: (-z[3], z[2], z[1] == "call"))]
    else:
        choices = sorted(((i, a) for i in groups for a in groups[i]),
                         key=lambda p: (-p[1][3]/p[1][2], p[0], p[1][1] == "call"))
    expected = {}
    for i, (_, channel, width, points) in choices:
        if i not in expected and cap >= width:
            expected[i] = channel
            cap -= width
    require(expected == selected, "priority order")


def decode(rows, n, offer=False):
    require(type(rows) is list and len(rows) <= n, "rows")
    result = {}
    previous = -1
    for row in rows:
        require(type(row) is list and len(row) == (2 if offer else 3), "row shape")
        i, c = row[0], row[-1]
        require(type(i) is int and previous < i < n, "duplicate, unordered or invalid id")
        require(type(c) is str and c in COST, "channel")
        if not offer:
            require(type(row[1]) is int and row[1] in range(4), "invalid step")
        result[i] = c
        previous = i
    return result


def paths(q, h, scenario, now, late):
    """Rebuild all pass thresholds. U is never resampled after observing a stall."""
    p = list(q.p)
    k = q.stage
    p[k] = min(.99, p[k]*h.demand)
    early = min(.96, .4+q.digital/4+(.34 if scenario == "fast" else 0))
    def adjust(base, c, t, already):
        fraction = q.lift[t][c == "call"]*h.sensitivity
        if t and scenario == "late_harm":
            fraction -= .38
        if scenario == "null":
            return base
        return min(1., max(already, base+(1-base)*fraction))
    event_gain = 0.
    if now is not None:
        raw = p[k]
        p[k] = adjust(raw, now, 0, 0.)
        event_gain = (p[k]-raw)*prod(p[k+1:])
    prefix = next((j for j in range(k, 4) if h.u[j] >= p[j]*early), 4)
    if late is not None:
        require(prefix < 4 and h.retained and now is None, "late unavailable")
        raw = p[prefix]
        p[prefix] = adjust(raw, late, 1, raw*early)
        event_gain = (p[prefix]-raw)*prod(p[prefix+1:])/(1-raw*early)
    # Evaluate from the original start, including steps already passed by hour 24.
    finish = next((j for j in range(k, 4) if h.u[j] >= p[j]), 4)
    natural = all(h.u[j] < (min(.99, q.p[j]*h.demand) if j == k else q.p[j])
                  for j in range(k, 4))
    return prefix, finish, natural, event_gain


def check_method(cases, hidden, scenario, caps, name, decision, metrics):
    n = len(cases)
    require(type(decision) is dict and set(decision) ==
            {"now", "reserved", "later", "observed", "final"}, "decision schema")
    now = decode(decision["now"], n)
    book = decode(decision["reserved"], n, True)
    late = decode(decision["later"], n)
    require(not (now.keys() & (late.keys() | book.keys())), "repeated contact")
    stages = {row[0]: row[1] for row in decision["now"]+decision["later"]}
    hours, channel_counts, step_counts = [0, 0], [0, 0], [0]*4
    seen, final, natural = [], [], []
    projection = actual = 0.
    advanced = negative = 0
    for i, (q, h) in enumerate(zip(cases, hidden, strict=True)):
        j, last, base, inc = paths(q, h, scenario, now.get(i), late.get(i))
        seen.append([j, bool(q.consent and h.retained)])
        final.append(last)
        natural.append(base)
        require(q.stage <= j <= last <= 4, "step sequence")
        if i not in stages:
            continue
        t = int(i in late)
        c = late[i] if t else now[i]
        step = j if t else q.stage
        require(stages[i] == step < 4 and q.consent and q.age+24*t <= 72 and q.recent < 2
                and (c == "call" or q.digital >= .25), "skipped step, consent or expiry")
        projection += delta(q, step, t, c)
        actual += inc
        negative += int(inc < 0)
        hours[t] += COST[c][step]
        channel_counts[int(c == "call")] += 1
        step_counts[step] += 1
        advanced += int(step != q.stage)
    equal(decision["observed"], seen, "prefix and permission")
    equal(decision["final"], final, "suffix")
    require(all(a <= b for a, b in zip(hours, caps)), "period limit")
    require(sum(max(COST[c][cases[i].stage:]) for i, c in book.items()) <= caps[1], "booked cap")
    if name not in ("booked", "candidate", "timing_wait"):
        require(not book, "unexpected booking")
    if name == "none":
        require(not now and not late, "control")
    elif name.startswith("timing"):
        require(not (late if name == "timing_now" else now), "timing")
        rank_check(menus(cases, "matched"), now if name == "timing_now" else book, cases, min(caps))
    elif name in ("booked", "candidate"):
        certify(menus(cases, "joint"), {**{i:(0,c) for i,c in now.items()},
                                       **{i:(1,c) for i,c in book.items()}}, caps)
    elif name == "rolling":
        certify(menus(cases, "single"), {i:(0,c) for i,c in now.items()}, (caps[0], 0))
    else:
        rank_check(menus(cases, "single"), now, cases, caps[0], name == "fifo")
    later_groups = menus(cases, "single", seen, now)
    if name in ("booked", "timing_wait"):
        require(late == {i:c for i,c in book.items() if i in later_groups and
                         any(a[1] == c for a in later_groups[i])}, "unfulfilled reservation")
    elif name in ("rolling", "candidate"):
        certify(later_groups, {i:(1,c) for i,c in late.items()}, (0, caps[1]))
    elif name in ("fifo", "rate"):
        rank_check(later_groups, late, cases, caps[1], name == "fifo")
    total, control = final.count(4), sum(natural)
    both = sum(a and b == 4 for a,b in zip(natural, final))
    early = sum(j == 4 for j, retained in seen)
    expected = dict(score=total-control, natural=control, completed=total,
                    rescued=total-both, harmed=control-both, both=both, completed_24h=early,
                    drop_pct=round(100*(n-total)/n, 6), natural_drop_pct=round(100*(n-control)/n, 6),
                    hours_capped=round((24*early+168*(n-early))/n, 6),
                    cost_kvnd=(12*sum(hours)+3*channel_counts[0]+25*channel_counts[1])/10,
                    minutes=hours, contacts=sum(step_counts), by_step=step_counts,
                    by_channel=channel_counts, changed_step=advanced, negative_effect=negative,
                    reservations=len(book),
                    unused_reservations=len(book)-len(set(late.items()) & set(book.items())),
                    already_done=len([i for i in book if seen[i][0] == 4]),
                    withdrawn=len([i for i in book if seen[i][0] < 4 and not seen[i][1]]),
                    switched=len(set(late) & set(book))-len(set(late.items()) & set(book.items())),
                    reserved_minutes=sum(max(COST[c][cases[i].stage:]) for i,c in book.items()),
                    reallocated=len(set(late)-set(book)) if book else 0,
                    forecast_gain=round(projection, 8), conditional_gain=round(actual, 8), violations=0)
    equal(metrics, expected, "KPI")


def audit(record: dict) -> list[str]:
    caught = (TypeError, KeyError, IndexError, ValueError, ArithmeticError, AttributeError)
    errors = []
    try:
        require(type(record) is dict and set(record) == {"methods", "decisions", "seed", "scenario",
                "n", "caps", "disclaimer", "unit", "public_hash", "world_hash", "input_hash"}, "record")
        caps = record["caps"]
        require(type(caps) is list and len(caps) == 2 and
                all(type(a) is int and 0 <= a <= 300 for a in caps), "caps")
        s = record["scenario"]
        require(type(s) is str and s in CONDITIONS and record["disclaimer"] == NOTICE and
                record["unit"] == "lượt hoàn tất tăng thêm / 7 ngày", "metadata")
        cases, hidden = draw(record["seed"], record["n"])
        require(hashes(cases, hidden, s, caps) == tuple(
                record[k] for k in ("public_hash", "world_hash", "input_hash")), "input")
        for table in ("methods", "decisions"):
            require(type(record[table]) is dict and set(record[table]) == set(NAMES), "policies")
        for name in NAMES:
            try:
                check_method(cases, hidden, s, caps, name, record["decisions"][name],
                             record["methods"][name])
            except caught as exc:
                errors.append(f"{name}: {exc}")
    except caught as exc:
        errors.append(f"record: {exc}")
    return errors
