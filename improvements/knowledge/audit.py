"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

No search, ranking or scheduling functions are imported here.
"""

from collections import Counter
from functools import lru_cache
from heapq import heappop, heappush


def make_checker(shift):
    """Scan the separate authoritative ledger, including all applicable clauses."""
    @lru_cache(None)
    def allowed(i, now, replied):
        query = shift.tickets[i].question
        actual = shift.hidden[i]
        if query.weekend is None or (not replied and
                                     (query.event is None or query.channel is None)):
            return frozenset({("ask", None, None)})
        role = actual.after if now >= 210 else query.group
        matches = []
        for title, start, end, known, channels, access, ref, parts in shift.book:
            if title != actual.title or known > now:
                continue
            if actual.event < start or actual.event >= end or actual.channel not in channels:
                continue
            if access != "*" and role != access:
                continue
            matches.append(("cite", ref, parts[1 if query.weekend else 0]))
        # In this corpus simultaneous matching editions are conflicting.
        if len(matches) != 1:
            return frozenset({("hold", None, None)})
        return frozenset(matches)
    return allowed


def paid_through(x):
    turns, minute = divmod(x, 360)
    return 345 * turns + minute - min(15, max(0, minute - 165))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_roster(jobs, staff):
    """Replay releases and EDF order from saved starts. No hidden durations."""
    starts = sorted(jobs, key=lambda row: (row[0], row[1]))
    arrivals = sorted((r, due, i) for _, _, _, r, due, i in starts)
    available = {w: 0 for w in staff}
    ready = []
    j = 0
    clock = 0
    for start, worker, end, release, due, i in starts:
        first = max(clock, min(available.values()))
        if not ready:
            first = max(first, arrivals[j][0])
        if 165 <= first % 360 < 180:
            first += 180 - first % 360
        require(first == start, "Sai lịch bắt đầu")
        candidates = [w for w, at in available.items() if at <= start]
        require(min(candidates) == worker, "Sai kỹ năng hoặc trùng lịch")
        while j < len(arrivals) and arrivals[j][0] <= start:
            at, limit, k = arrivals[j]
            heappush(ready, (limit, at, k))
            j += 1
        require(heappop(ready) == (due, release, i), "Sai thứ tự ưu tiên")
        available[worker] = end
        clock = start


def score(shift, trace, profile, allowed):
    """Read plain JSON rows, independently validate, then measure every ticket."""
    require(profile in ("base", "review2", "repair2"), "Sai cấu hình")
    book = {item[6]: item for item in shift.book}
    require(len(book) == len(shift.docs) == len(shift.book), "Trùng mã văn bản")
    totals = Counter(dict.fromkeys(
        ("auto", "auto_wrong", "covered", "incidents", "fixed", "shown", "hold",
         "repair_min", "review_min", "deep", "deep_min", "asked", "delegated",
         "avoidable", "lost", "newly_available"), 0))
    waits = {g: [[], []] for g in ("short", "missing", "complete")}
    rosters = [[] for _ in range(4)]
    accounts = [[] for _ in shift.tickets]
    failures = []
    for row in trace:
        require(len(row) == 11 and 0 <= row[0] < len(accounts), "Sai dòng nhật ký")
        accounts[row[0]].append(row)
    for i, history in enumerate(accounts):
        ticket, actual = shift.tickets[i], shift.hidden[i]
        q = ticket.question
        need = q.channel is None or q.event is None or q.weekend is None
        answerable = ("hold", None, None) not in allowed(i, ticket.arrival, False) and not need
        totals["n"] += 1
        totals["answerable"] += answerable
        expected = "lookup"
        at = ticket.arrival
        first = done = None
        replied = delegated = avoidable = wrong = False
        for row in history:
            _, job, release, worker, start, end, action, source, quote, _, seen = row
            require(job == expected and release == at and at <= start < end,
                    "Sai thứ tự, trùng hoặc thừa việc")
            pool = 3 if job == "review" else ticket.skill
            rosters[pool].append((start, worker, end, release, ticket.due, i))
            minutes = paid_through(end) - paid_through(start)
            cost = {"lookup": 1, "review": 8 if profile == "review2" else 4,
                    "deep": 8, "repair": 16 if profile == "repair2" else 8}[job]
            require(minutes == cost * actual.cost and not 165 < end % 360 <= 180,
                    "Sai thời lượng hoặc nghỉ")
            totals["labor"] += minutes
            totals[job + "_min"] += minutes
            totals["carry_min"] += max(0, paid_through(end) - paid_through(max(start, 360)))
            require(len(set(seen)) == len(seen) <= (3 if job == "review" else 0),
                    "Vượt số tiêu đề được kiểm")
            for code in seen:
                _, lo, hi, pub, channels, scope, _, _ = book[code]
                role = q.group if end < 210 else actual.after
                require(pub <= end and lo <= actual.event < hi and
                        (scope == "*" or scope == role) and actual.channel in channels
                        and (replied or not need), "Dùng tiêu đề bị chặn")
            if action != "cite":
                require(source is None and quote is None, "Thừa đoạn trích")
            if need and not replied:
                require(action == "ask", "Thiếu dữ kiện mà không hỏi")
            at = end
            if action in ("review", "deep"):
                require((job, action) in (("lookup", "review"), ("review", "deep")),
                        "Chuyển sai nơi")
                expected = action
                delegated = True
                if action == "deep":
                    totals["deep"] += 1
                if action == "review" and ("hold", None, None) not in allowed(i, end, replied):
                    avoidable = True
                continue
            answer = (action, source, quote)
            valid = answer in allowed(i, end, replied)
            if action == "ask":
                require(valid and not replied and job == "lookup", "Hỏi lại không phù hợp")
                totals["asked"] += 1
                first, replied, at, expected = end, True, end + 20, "lookup"
                continue
            require(action in ("hold", "cite"), "Hành động không rõ")
            if job == "review" and action == "cite":
                require(source in seen, "Trích ngoài ba tiêu đề")
            if action == "cite":
                totals["shown"] += 1
                if job == "lookup":
                    totals["auto"] += 1
                    totals["auto_wrong"] += not valid
                    totals["covered"] += valid and not replied and answerable and not wrong
            if not valid:
                totals["incidents"] += 1
                failures.append((i, end, action, source, quote))
                wrong, expected = True, "repair"
                continue
            if first is None:
                first = end
            require(done is None, "Giải quyết hai lần")
            done, expected = end, None
            totals["hold"] += action == "hold"
            totals["lost"] += answerable and action == "hold"
            totals["newly_available"] += not need and not answerable and action == "cite"
            totals["first_right"] += (answerable and action == "cite" and not wrong)
            totals["fixed"] += wrong
        require(first is not None and done is not None and expected is None,
                "Thiếu yêu cầu hoặc chưa xong")
        totals["delegated"] += delegated
        totals["avoidable"] += avoidable
        totals["carry"] += done > 360
        totals["late"] += done > ticket.due
        totals["last"] = max(totals["last"], done)
        groups = ["missing" if need else "complete"]
        if actual.short:
            groups.append("short")
        for g in groups:
            waits[g][0].append(first - ticket.arrival)
            waits[g][1].append(done - ticket.arrival)
    for group, staff in enumerate(((0, 1), (2, 3), (4, 5), (6,))):
        check_roster(rosters[group], staff)
    require(totals["asked"] == len(waits["missing"][0]), "Mất lượt hỏi thêm")
    return {"totals": dict(totals), "waits": waits, "failures": failures}
