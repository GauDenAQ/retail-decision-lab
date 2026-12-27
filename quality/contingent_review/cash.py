"""Physical replay. The scoring path stays outside the decision layer."""
from math import fsum
import numpy as np

from . import TIMES, digest, require


def visits(data, rows):
    m = len(data["ids"])
    require(type(rows) is list and len(rows) <= 604, "network limit")
    matrix = np.zeros((m, 14), np.int64)
    last = (-1, -1)
    for item in rows:
        require(type(item) is list and len(item) == 3 and all(type(x) is int for x in item),
                "visit tuple")
        i, t, target = item
        require(0 <= i < m and 0 <= t < 14 and 1 <= target <= data["capacities"][i],
                "target, day or machine")
        require((t, i) > last, "duplicate or unsorted visit")
        last = t, i
        matrix[i, t] = target
    return matrix


def execute(data, rows, demand, *, fixed=False):
    """Simulate all machines, computing delivery, missed demand and empty visits separately."""
    target = visits(data, rows)
    capacity = np.array(data["capacities"])
    require(demand.shape == target.shape and demand.dtype.kind in "iu" and
            np.all(demand >= 0), "demand")
    opening = np.zeros_like(target)
    opening[:, 0] = data["initial"]
    paid = np.empty_like(target)
    end = np.empty_like(target)
    for day in range(14):
        if day:
            opening[:, day] = end[:, day-1]
        stock = np.maximum(opening[:, day], target[:, day])
        end[:, day] = np.maximum(stock-demand[:, day], 0)
        paid[:, day] = stock - end[:, day]
    available = paid + end
    loaded = available - opening
    lost = demand - paid
    booked = target > 0
    empty = booked & (loaded == 0)
    require(np.all(available <= capacity[:, None]) and np.all(paid <= demand) and
            np.all((loaded == 0) | booked) and np.all(loaded >= 0), "replay failed")
    require(np.all(opening[:, 0] + loaded.sum(axis=1) == paid.sum(axis=1) + end[:, -1]),
            "machine cash balance")
    daily = {k: v.sum(axis=0).tolist() for k, v in dict(
        visits=booked, empty=empty, opening=opening, loaded=loaded, served=paid, lost=lost,
        closing=end).items()}
    workload = demand.sum(axis=1)
    delivered = paid.sum(axis=1)
    each = sorted(float(n)/d for n, d in zip(delivered.tolist(), workload.tolist()) if d > 0)
    require(each, "no requests")
    tail = (len(each)+9)//10
    total = int(workload.sum())
    done = int(delivered.sum())
    shortage = total-done
    gap = int(np.maximum(0, np.array(data["terminal"])-end[:, -1]).sum())
    trucking = 25*len(rows)
    holding = sum(daily["closing"])
    changes = 0 if fixed else 3*100
    direct = holding + changes + trucking
    operating = direct + 12*shortage
    card = dict(daily=daily, empty_trips=int(empty.sum()), trips=len(rows),
                trips4=sum(daily["visits"][:4]), trips7=sum(daily["visits"][:7]),
                demand_bundles=total, served_bundles=done, shortage_bundles=shortage,
                lost4=sum(daily["lost"][:4]), lost7=sum(daily["lost"][:7]),
                lost7to9=sum(daily["lost"][7:10]), met=50*done >= 49*total, fill_rate=done/total,
                below90=int(np.count_nonzero(10*delivered < 9*workload)),
                worst_decile=fsum(each[:tail])/tail, worst_machine=each[0],
                machines_short3=int(np.count_nonzero((lost > 0).sum(axis=1) >= 3)),
                max_machine_lost=int(lost.sum(axis=1).max()),
                holding_k=holding, transport_k=trucking, revision_k=changes,
                shortage_cost_k=12*shortage, terminal_cost_k=12*gap,
                direct_k=direct, operating_k=operating, full_k=operating+12*gap)
    return card, (available, paid)


def wave(rows, day):
    stop = TIMES[TIMES.index(day)+1]
    return [dict(day=t, id=i, target=q) for i, t, q in rows if day <= t < stop]


def receipt(rows, trace):
    require(type(trace) is list and len(trace) == 4, "four receipts")
    remaining = 604
    for day, item in zip(TIMES[:-1], trace, strict=True):
        block = wave(rows, day)
        require(type(item["day"]) is int and item["day"] == day and
                type(item["remaining"]) is int and item["remaining"] == remaining and
                item["committed"] == digest(block), "appointment receipt")
        remaining -= len(block)
    require(remaining >= 0, "visit quota")


def prefix(traces, agendas):
    require(agendas["base"][:4] == agendas["shift"][:4] and
            agendas["shift"][:10] == agendas["reversal"][:10], "different public prefix")
    require(traces["base"][:1] == traces["shift"][:1] and
            traces["shift"][:3] == traces["reversal"][:3], "decision before information")
