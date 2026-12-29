"""Synthetic, closed batches. No customer data or real payment operations."""
from typing import NamedTuple
from collections import defaultdict
from itertools import groupby
from random import Random


DAY = 1440
MODES = ("regular", "peak", "lag")
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


class Event(NamedTuple):
    id: int
    kind: str
    shop: int
    currency: str
    amount: int
    at: int
    seen: int
    channel: str
    ref: int = 0


class Batch(NamedTuple):
    at: int
    orders: list[Event]
    credits: list[Event]


def generate(mode: str, seed: int):
    """One week. Input IDs are independent permutations, never order sequence."""
    if mode not in MODES:
        raise ValueError(mode)
    r = Random(seed)
    ids = iter(r.sample(range(1, 10**7), 6000))
    events, truth = [], {}
    prices = list(range(10000, 210000, 10000))
    weights = [9, 6, 5, 4, 3] + [1]*15

    def send(kind, value, minute, channel, ref=0):
        lag = 45 if mode == "lag" and r.random() < .20 else 0
        event = Event(next(ids), kind, shop, "VND", value, minute,
                      minute+lag, channel, ref)
        events.append(event)
        if mode == "lag" and r.random() < .05:
            events.append(event._replace(seen=minute+45))
        return event.id

    for day in range(7):
        for shop in range(20):
            for _ in range(10):
                if mode == "peak" and r.random() < .5:
                    t = r.randrange(120, 180)
                elif r.random() < .6:
                    t = r.choice((60, 300)) + r.randrange(60)
                else:
                    t = r.randrange(480)
                at = day*DAY + 480 + t
                amount = r.choices(prices, weights)[0]
                key = send("order", amount, at, "pos")
                split = r.random() < .05
                for _ in range(2 if split else 1):
                    # The POS ticket link on a split is always present.
                    missing = r.random() < (.25 if mode == "peak" else .05)
                    pay = send("part" if split else "pay",
                               amount//2 if split else amount, at+r.randrange(16),
                               r.choice(("qr", "card")), 0 if missing and not split else key)
                    truth[pay] = key
                if r.random() < .03:
                    rid = send("refund", -amount, at+DAY*r.randint(1, 14), "desk")
                    truth[rid] = key
    return sorted(events, key=lambda e: (e.seen, e.id)), truth


def distinct(events):
    seen = {}
    for e in events:
        if not e.at <= e.seen <= e.at+45:
            raise ValueError("outside the declared delivery contract")
        old = seen.get(e.id)
        if old is not None:
            if e._replace(seen=old.seen) != old:
                raise ValueError("inconsistent retransmission")
            continue
        seen[e.id] = e
        yield e


def tick(t):
    return (t+14)//15*15


def batches(events, until=None):
    """Close after the last order + 15 + 45. Use until for a partial stream."""
    active = defaultdict(list)
    last = -1
    for now, arrivals in groupby(distinct(events), key=lambda e: tick(e.seen)):
        if until is not None and now > until:
            raise ValueError("observation beyond prefix")
        if now < last:
            raise ValueError("unordered stream")
        if now > last+15:
            yield from sorted(close(active, now-15), key=lambda x: x.at)
        last = now
        for e in arrivals:
            if e.kind == "refund":
                yield Batch(now, [], [e])
            elif e.kind in ("order", "pay", "part"):
                amount = e.amount * (2 if e.kind == "part" else 1)
                active[e.shop, e.currency, amount].append(e)
            else:
                raise ValueError("unknown event kind")
        yield from close(active, now)
    end = float("inf") if until is None else until
    yield from sorted(close(active, end), key=lambda x: x.at)


def close(active, now):
    for key in list(active):
        bucket = active[key]
        orders = sorted((x for x in bucket if x.kind == "order"), key=lambda x: (x.at, x.id))
        if not orders or orders[0].at + 60 > now:
            continue
        while orders:
            n = 1
            while n < len(orders) and orders[n].at <= orders[n-1].at+15:
                n += 1
            end = orders[n-1].at+15
            ready = tick(end+45)
            if ready > now:
                break
            credits = [e for e in bucket if e.kind != "order" and e.at <= end]
            yield Batch(ready, orders[:n], sorted(credits, key=lambda x: (x.at, x.id)))
            orders = orders[n:]
            bucket = [e for e in bucket if e.at > end]
        if bucket:
            active[key] = bucket
        else:
            del active[key]
    if now == float("inf") and active:
        raise ValueError("unassigned record")
