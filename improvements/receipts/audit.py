"""Recompute exposure, worker clocks and accounting from immutable suggestions."""
from collections import Counter, defaultdict
from heapq import heappush, heappop
from .stream import DAY

D = DAY*4  # ticks of 15 seconds
BUDGET = 180*4
RATES = (5, 20, 60)
BINS = (10000, 30000, 60000, 1000001)


def require(value, issue):
    if not value:
        raise ValueError(issue)


def ledger(events, labels):
    records = {}
    for x in events:
        old = records.setdefault(x.id, x)
        require(x.at <= x.seen <= x.at+45 and old.seen <= x.seen and
                x._replace(seen=old.seen) == old, "event integrity")
    tasks = {k for k, x in records.items() if x.kind in ("order", "refund")}
    require(set(records)-{k for k, x in records.items() if x.kind == "order"}
            == set(labels), "label set")
    amounts, credits, refunds = Counter(), Counter(), Counter()
    splits = set()
    for pid, oid in labels.items():
        p, o = records[pid], records[oid]
        require(o.kind == "order" and o.shop == p.shop and o.currency == p.currency,
                "ledger key")
        if p.kind == "refund":
            require(o.amount == -p.amount and p.at > o.at, "refund sign")
            refunds[p.currency] -= p.amount
        else:
            require(p.amount > 0 and p.kind in ("pay", "part"), "credit sign")
            amounts[oid] += p.amount
            credits[p.currency] += p.amount
            if p.kind == "part":
                splits.add(oid)
    require(amounts == {k: x.amount for k, x in records.items() if x.kind == "order"},
            "unbalanced after manual resolution")
    return records, tasks, splits, credits, refunds


def schedule(rows, rate):
    """Available 08–18 with a separate daily labour cap. No skipping the queue head."""
    jobs = sorted((at*4, issued*4+D, key, minutes+int(bad)*rate*4)
                  for at, issued, key, minutes, bad in rows)
    heap, done = [], []
    t = used = i = 0
    while i < len(jobs) or heap:
        if not heap:
            t = max(t, jobs[i][0])
        day = t//D
        t = max(t, day*D+8*240)
        while i < len(jobs) and jobs[i][0] <= t:
            start, due, key, size = jobs[i]
            heappush(heap, (due, start, key, size))
            i += 1
        due, start, key, size = heap[0]
        if used+size > BUDGET or t+size > day*D+18*240:
            t = (day+1)*D
            used = 0
            continue
        heappop(heap)
        done.append((key, t, t+size))
        used += size
        t += size
        if not heap and i < len(jobs) and jobs[i][0]//D > day:
            used = 0
    return done


def audit_clock(rows, rate, done):
    lookup = {key: (at*4, issued*4, work+int(bad)*rate*4)
              for at, issued, key, work, bad in rows}
    last = late = backlog = cost = worst = 0
    used = Counter()
    for key, start, end in done:
        at, issued, work = lookup.pop(key)
        day = start//D
        require(start >= max(last, at) and end-start == work, "time travel or duration")
        require(day*D+1920 <= start < end <= day*D+4320, "outside shift")
        used[day] += work
        require(used[day] <= 720, "over budget")
        last = end
        late += end-issued > D
        worst = max(worst, end-issued)
        backlog += work if at < 7*D <= start else 0
        cost += work
    require(not lookup, "undrained")
    return dict(ticks=cost, late=late, backlog=backlog, max_wait=worst)


def evaluate(book, labels, picks, rate_list=RATES):
    records, tasks, splits, credits, refunds = book
    remaining, claimed = tasks.copy(), set()
    jobs, errors = [], []
    reasons = Counter()
    groups = defaultdict(lambda: [0, 0, 0, 0])
    for key, pid, reason, ppm, at, crowded in picks:
        require(key in remaining, "reused or unknown task")
        remaining.remove(key)
        o = records[key]
        require(at%15 == 0 and o.seen <= at and
                (o.kind == "refund" or at >= o.at+60), "premature")
        bad = False
        if pid:
            p = records[pid]
            require(pid not in claimed and key not in splits and o.kind == "order"
                    and p.kind == "pay" and p.seen <= at and p.currency == o.currency
                    and p.shop == o.shop and p.amount == o.amount
                    and 0 <= p.at-o.at <= 15 and p.ref in (0, key), "invalid suggestion")
            claimed.add(pid)
            bad = labels[pid] != key
            if bad:
                errors.append((key, pid, labels[pid]))
        elif key in splits:
            require(reason == "split", "split not routed")
        jobs.append((at, o.at, key, 1 if pid else 8, bad))
        reasons[reason] += 1
        if o.kind == "order":
            for g in ["all"] + (["missing"] if reason not in ("ref", "split") else []) + (
                    ["repeated"] if crowded else []) + (
                    ["ppm_lt_"+str(next(b for b in BINS if ppm < b))] if reason == "cost" else []):
                v = groups[g]
                v[0] += 1
                v[1] += int(bool(pid))
                v[2] += int(bad)
                v[3] += max(0, ppm)
    require(not remaining, "missing tasks")
    clocks, measures = {}, {}
    for rate in rate_list:
        if not errors and clocks:
            clocks[rate] = next(iter(clocks.values()))
            measures[rate] = next(iter(measures.values()))
        else:
            clocks[rate] = schedule(jobs, rate)
            measures[rate] = audit_clock(jobs, rate, clocks[rate])
    return dict(reasons=dict(reasons), groups=dict(groups), errors=errors,
                measures=measures), clocks
