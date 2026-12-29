"""Independent replay of a compressed study A trace. Python stdlib only.
The checker reads the issued decisions and never calls a matching routine.
"""
from pathlib import Path
from collections import Counter, defaultdict
from heapq import heappush, heappop
import argparse
import json
import csv
import gzip
import hashlib

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
NAMES = {"ref", "near", "cost", "single", "forced"}


def check(condition, issue):
    if not condition:
        raise ValueError(issue)


def timeline(records, jobs, rate, clock):
    """Check queue legality using an independent sequence of release/deadline events."""
    events = sorted((release*4, records[k][5], k) for k, (release, _, _) in jobs.items())
    waiting, used = [], Counter()
    j = last = total = late = stock = longest = 0
    for k, start, finish in clock:
        # Replay every idle interval. A job released while the desk was closed
        # can move ahead of yesterday's unstarted head at opening time.
        candidate = last
        while True:
            if not waiting:
                check(j < len(events), "extra work")
                candidate = max(candidate, events[j][0])
            day = candidate//5760
            candidate = max(candidate, day*5760+1920)
            while j < len(events) and events[j][0] <= candidate:
                t, priority, ident = events[j]
                heappush(waiting, (priority, t, ident))
                j += 1
            _, suggested, wrong = jobs[waiting[0][2]]
            size = (1 if suggested else 8) + (4*rate if wrong else 0)
            if used[day]+size <= 720 and candidate+size <= day*5760+4320:
                break
            candidate = (day+1)*5760
        check(start == candidate, "voluntary idle time or premature service")
        check(waiting and heappop(waiting)[2] == k, "early start or wrong queue priority")
        release, suggested, wrong = jobs[k]
        work = (1 if suggested else 8) + (4*rate if wrong else 0)
        d, tod = divmod(start, 5760)
        used[d] += work
        check(used[d] <= 720 and 1920 <= tod <= 4320-work and start >= last
              and finish-start == work, "illegal clock")
        last = finish
        wait = finish-4*records[k][5]
        late += int(wait > 5760)
        longest = max(longest, wait)
        stock += work*(release < 10080 and start >= 40320)
        total += work
    check(len(clock) == j == len(jobs) and not waiting, "queue not empty")
    return dict(ticks=total, late=late, backlog=stock, max_wait=longest)


def replay(log, rows=None):
    records, paid, refunds, credits, splits, tasks = {}, Counter(), Counter(), Counter(), set(), set()
    truth = {int(k): v for k, v in log["labels"].items()}
    last = -1
    for row in log["events"]:
        k, kind, shop, unit, amount, at, seen, channel, ref = row
        check(at <= seen <= at+45 and seen >= last, "time")
        last = seen
        if k in records:
            old = records[k]
            check(old[:6]+old[7:] == row[:6]+row[7:], "repeat changed")
            continue
        records[k] = row
        if kind in ("order", "refund"):
            tasks.add(k)
    check(set(truth) == {k for k in records if records[k][1] != "order"}, "labels")
    for payment, key in truth.items():
        p, o = records[payment], records[key]
        check(o[1] == "order" and o[2:4] == p[2:4], "ledger")
        if p[1] == "refund":
            check(o[4] == -p[4] and 1440 <= p[5]-o[5] <= 14*1440, "refund")
            refunds[p[3]] -= p[4]
        else:
            check(p[4] > 0 and 0 <= p[5]-o[5] <= 15, "payment")
            if p[1] == "part":
                splits.add(key)
            paid[key] += p[4]
            credits[p[3]] += p[4]
    check(credits == log["credits"] and refunds == log["refunds"], "balance")
    check(paid == {k: v[4] for k, v in records.items() if v[1] == "order"}, "final ledger")
    check(set(log["decisions"]) == set(log["clocks"]) == set(log["results"]) == NAMES, "methods")
    if rows is not None:
        check(set(rows) == NAMES, "CSV methods")
    for method, decisions in log["decisions"].items():
        jobs, claimed, errors = {}, set(), []
        stats = log["results"][method]
        for key, pid, reason, ppm, at, repeat in decisions:
            o = records[key]
            check(key not in jobs and at >= o[6] and at % 15 == 0, "decision time")
            check(at >= o[5]+60 or o[1] == "refund", "early close")
            if pid:
                p = records[pid]
                check(pid not in claimed and key not in splits and o[1] == "order" and
                      p[1] == "pay" and p[6] <= at and o[2:5] == p[2:5] and
                      0 <= p[5]-o[5] <= 15 and p[8] in (0, key), "bad pair")
                claimed.add(pid)
                if truth[pid] != key:
                    errors.append([key, pid, truth[pid]])
            jobs[key] = (at, bool(pid), bool(pid and truth[pid] != key))
        check(tasks == jobs.keys() and errors == stats["errors"], "coverage or errors")
        count = [len(paid), len(claimed), len(errors)]
        check(stats["groups"]["all"][:3] == count, "suggestions")
        if rows is not None:
            row = rows[method]
            check([int(row[x]) for x in ("orders", "sent", "wrong", "tasks")] ==
                  count+[len(tasks)], "CSV totals")
        clocks = log["clocks"][method]
        check(set(clocks) == set(stats["measures"]) == {"5", "20", "60"}, "rates")
        base = timeline(records, jobs, 20, clocks["20"])
        for rate, trace in clocks.items():
            if trace == 20:
                check(not errors, "changed correction cost")
            result = base if rate == "20" or trace == 20 else timeline(records, jobs, int(rate), trace)
            check(stats["measures"][rate] == result, "measures")
            if rows is not None:
                check(all(int(row[k+"_"+rate]) == v for k, v in result.items()), "CSV result")
    return len(paid)


def verify(directory, csv_file, full=True):
    by_key = defaultdict(dict)
    with open(csv_file, encoding="utf8") as f:
        for r in csv.DictReader(f):
            group = by_key[r["mode"], int(r["seed"])]
            check(r["method"] not in group, "duplicate CSV entry")
            group[r["method"]] = r
    expected = {(m, 30000+i*1000+k) for i, m in enumerate(("regular", "peak", "lag"))
                for k in range(600)}
    check(by_key.keys() == expected, "seed coverage")
    total, n = 0, 0
    for key, rows in by_key.items():
        path = directory / ("%s-%d.json.gz" % key)
        if not full and not path.exists():
            continue
        data = gzip.decompress(path.read_bytes())
        sha = hashlib.sha256(data).hexdigest()
        check({r["sha256"] for r in rows.values()} == {sha}, "uncompressed trace hash")
        log = json.loads(data)
        check((log["mode"], log["seed"]) == key, "week key")
        total += replay(log, rows)
        n += 1
        if n % 200 == 0:
            print(n, total, flush=True)
    check(n > 0 and (not full or n == 1800), "missing traces")
    print(NOTICE, n, total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("directory", type=Path)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--samples", action="store_true")
    a = parser.parse_args()
    verify(a.directory, a.csv_file, not a.samples)
