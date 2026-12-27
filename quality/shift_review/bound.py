"""Upper bound by reverse-deadline slack, integer arithmetic only."""
import numpy as np

from . import identical, require

SCALE = 1000


def offers(board, staff):
    for i in board.pending:
        job = board.jobs[i]
        length = board.minutes[i]
        if staff not in board.can[i] or length > board.room[staff]:
            continue
        timely = board.net(i,staff,0) - board.unscheduled[i]
        late = board.net(i,staff,job["due"]+1) - board.unscheduled[i]
        yield job["due"]-board.ready[staff], i, length, timely, late


def charge(board, staff, prices):
    """V(t,h): best gain with total time t, and deadline h for all early work."""
    capacity = board.room[staff]//5
    if not capacity:
        return 0
    levels = np.arange(capacity+1)
    table = np.zeros((capacity+1, capacity+1), np.int64)
    for deadline, i, duration, early, delayed in sorted(offers(board,staff)):
        require(duration > 0 and duration%5 == 0, "duration grid")
        time = duration//5
        low = delayed*SCALE-prices[i]
        high = early*SCALE-prices[i]
        if high <= 0:
            continue
        update = table.copy()
        # Allocating the new job as late consumes t only.
        if low > 0:
            np.maximum(update[time:], table[:-time]+low, out=update[time:])
        # If on time, put it last among timely jobs and reduce both deadlines.
        if time <= deadline//5:
            residual = np.minimum(levels[time:], deadline//5)-time
            np.maximum(update[time:,time:], table[:-time,residual]+high,
                       out=update[time:,time:])
        table = update
    return int(table[-1,-1])


def verify(board, proof):
    prices = proof["prices"]
    require(type(prices) is list and len(prices) == len(board.jobs), "price count")
    best = [0 for _ in board.jobs]
    edges = 0
    for j in board.people:
        for d,i,t,early,late in offers(board,j):
            best[i] = max(best[i], early if d>=t else late)
            edges += int(d >= t and early > 0) + int(d < board.room[j] and late>0)
    require(all(type(p) is int and 0 <= p <= v*SCALE
                for p,v in zip(prices,best,strict=True)), "price range")
    require(len(board.jobs) * max(best,default=0) * SCALE < 2**63, "certificate arithmetic")
    independent = board.empty + sum(best)
    people = [charge(board, j, prices) for j in board.people]
    bound = min(independent, board.empty+(sum(prices)+sum(people))//SCALE)
    identical(proof, dict(scale=SCALE, empty=board.empty, independent=independent,
                         staff=people, ceiling=bound, prices=prices), "certificate totals")
    return bound, edges
