"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from dataclasses import replace
from heapq import heappop, heappush

from .audit import require
from .schedule import dispatch, finish
from .search import eligible, interpret, show

DIRECT = ("dict3", "dict4", "dict_stop")


def read(docs, query, now, method, job):
    require(method in DIRECT, "Sai phương án tra thẳng")
    if query.event is None or query.channel is None or query.weekend is None:
        return "ask", None, "thiếu dữ kiện", ()
    title, _ = interpret(query.text, job != "lookup" or method == "dict4")
    matches = [doc for doc in eligible(docs, query, now) if doc.title == title]
    seen = tuple(sorted(doc.code for doc in matches)[:3]) if job == "review" else ()
    if len(matches) == 1:
        return "cite", matches[0], "một tiêu đề phù hợp", seen
    if job == "lookup":
        if method == "dict_stop" and title and not matches:
            return "hold", None, "không có bản được dùng", ()
        return "review", None, "cần kiểm", ()
    if job == "review" and not matches:
        return "deep", None, "tra danh mục", ()
    reason = "xung đột" if matches else "không có căn cứ"
    return "hold", None, reason, seen


def observe(shift, i, now, replied):
    q, hidden = shift.tickets[i].question, shift.hidden[i]
    if replied:
        q = replace(q, channel=hidden.channel, event=hidden.event)
    if now >= 210:
        q = replace(q, group=hidden.after)
    return q


def simulate_direct(shift, method, allowed):
    """Same staffing, deadlines, labor and break rules. No ranked retrieval."""
    trace, events = [], []
    free = [{0, 1}, {2, 3}, {4, 5}, {6}]
    queues = [[] for _ in range(4)]
    for i, ticket in enumerate(shift.tickets):
        heappush(events, (ticket.arrival, i, "lookup", False, -1, -1, -1))
    while events:
        now = events[0][0]
        while events and events[0][0] == now:
            _, i, job, replied, release, worker, start = heappop(events)
            if i < 0:
                continue
            t = shift.tickets[i]
            pool = 3 if job == "review" else t.skill
            if worker < 0:
                heappush(queues[pool], (t.due, now, i, job, replied))
                continue
            free[pool].add(worker)
            q = observe(shift, i, now, replied)
            action, doc, why, seen = read(shift.docs, q, now, method, job)
            answer = show(action, doc, q)
            trace.append((i, job, release, worker, start, now, *answer, why, seen))
            if action == "ask" and not replied:
                heappush(events, (now + 20, i, "lookup", True, -1, -1, -1))
            elif action in ("review", "deep"):
                heappush(events, (now, i, action, replied, -1, -1, -1))
            elif answer not in allowed(i, now, replied):
                require(job != "repair", "Không sửa được")
                heappush(events, (now, i, "repair", replied, -1, -1, -1))
        if 165 <= now % 360 < 180 and any(queues):
            resume = now + 180 - now % 360
            if not events or events[0][0] > resume:
                heappush(events, (resume, -1, "", False, -1, -1, -1))
        for i, job, replied, release, worker in dispatch(queues, free, now):
            work = {"lookup": 1, "review": 4, "deep": 8, "repair": 8}[job]
            end = finish(now, work * shift.hidden[i].cost)
            heappush(events, (end, i, job, replied, release, worker, now))
    require(not any(queues), "Chưa xếp hết việc")
    return trace
