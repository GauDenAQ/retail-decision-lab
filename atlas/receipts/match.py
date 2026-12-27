"""Small synthetic one-to-one reconciliation exercise. Suggestions only."""
from dataclasses import dataclass, replace
from functools import lru_cache
import argparse
import json

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


@dataclass(frozen=True)
class Event:
    key: str
    shop: str
    amount: int
    minute: int
    received: int
    ref: str = ""
    currency: str = "VND"
    manual: bool = False


def visible(events, now):
    keep = {}
    for item in events:
        if type(item.received) is not int:
            raise ValueError("Missing receipt time")
        if item.received > now:
            continue
        if (type(item.amount) is not int or type(item.minute) is not int or
                not 0 <= item.minute <= item.received or type(item.manual) is not bool or
                any(type(s) is not str or not s.strip() for s in
                    (item.key, item.shop, item.currency)) or type(item.ref) is not str):
            raise ValueError("Malformed event")
        if item.key in keep:
            other = keep[item.key]
            if replace(item, received=other.received) != other:
                raise ValueError("Conflicting identifier")
            if other.received < item.received:
                continue
        keep[item.key] = item
    if len(keep) > 10:
        raise ValueError("Teaching limit exceeded")
    return tuple(keep[k] for k in sorted(keep))


def edge(order, receipt):
    gap = receipt.minute - order.minute
    if (order.manual or receipt.manual or order.amount <= 0 or gap not in range(16)
            or (order.shop, order.currency, order.amount) !=
               (receipt.shop, receipt.currency, receipt.amount)
            or (receipt.ref and receipt.ref != order.key)):
        return 0
    return 16 - gap + (32 if receipt.ref else 0)


def choose(weights, margin):
    """Return optimum and all edges required to stay within margin."""
    def solve(forbidden):
        @lru_cache(maxsize=None)
        def dp(i, used):
            if i == len(weights):
                return 0, ()
            best = dp(i + 1, used)
            for j, weight in enumerate(weights[i]):
                if weight <= 0 or used & (1 << j) or (i, j) == forbidden:
                    continue
                val, picked = dp(i + 1, used | (1 << j))
                best = max(best, (val + weight, ((i, j),) + picked))
            return best
        score, plan = dp(0, 0)
        dp.cache_clear()
        return score, plan

    total, selected = solve(None)
    gaps = {p: total - solve(p)[0] for p in selected}
    return total, {pair: d for pair, d in gaps.items() if d > margin}


def suggest(orders, payments, now, margin=2):
    if any(type(x) is not int or x < 0 for x in (now, margin)):
        raise ValueError("Use non-negative integer time and margin")
    left, right = visible(orders, now), visible(payments, now)
    refs = [p.ref for p in right if p.ref]
    repeated = {k for k in refs if refs.count(k) > 1}
    disputed = {p.ref for p in right for o in left
                if p.ref == o.key and not edge(o, p)}
    scores = [[edge(o, p) if o.key not in repeated | disputed else 0 for p in right]
              for o in left]
    best, use = choose(scores, margin)
    matches = [(left[i].key, right[j].key, gap) for (i, j), gap in sorted(use.items())]
    used_o = {o for o, _, _ in matches}
    used_p = {p for _, p, _ in matches}
    return dict(optimum=best, suggestions=matches,
                review_orders=[o.key for o in left if o.key not in used_o],
                review_payments=[p.key for p in right if p.key not in used_p])


def example(now, margin):
    orders = (Event("A", "shop", 80000, 1, 1), Event("B", "shop", 80000, 1, 1),
              Event("C", "shop", 125000, 4, 5))
    payments = (Event("P", "shop", 80000, 6, 7), Event("Q", "shop", 80000, 8, 22, "A"),
                Event("R", "shop", 125000, 9, 9, "C"))
    return suggest(orders, payments, now, margin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--minute", type=int, default=15)
    parser.add_argument("--margin", type=int, default=2)
    args = parser.parse_args()
    print(json.dumps(dict(notice=NOTICE, **example(args.minute, args.margin)),
                     ensure_ascii=False, indent=2))
