"""Independent P02 ledger and score. This module never imports a training module."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
WORLDS = ("base", "stress")
TEACHING = (*range(101), 2**31 - 1)
ORDER = ("OLD", "SINGLE", "OUT", "A", "B", "C")
OUTSIDE = {"OLD": (30, 6), "SINGLE": (9, 3), "OUT": (0, 0)}
# Instead of deriving the grid with either production iterator, hand-enumerate
# allowable neighbours in the nine-item v1 tariff sheet.
PREVIOUS = {"B1": ("A1", "A2"), "B2": ("A1", "A2", "A3"), "B3": ("A1", "A2", "A3")}
NEXT = {"B1": ("C1", "C2", "C3"), "B2": ("C1", "C2", "C3"), "B3": ("C2", "C3")}
CODES = ("KEEP", *sorted(
    "+".join((a, b, c)) if c else a + "+" + b
    for b in PREVIOUS for a in PREVIOUS[b] for c in (None, *NEXT[b])
))


def check(ok, where):
    if not ok:
        raise ValueError(where)


def fingerprint(item):
    payload = json.dumps(item, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(payload.encode("ascii")).hexdigest()


def check_case(c):
    """Check the reviewed teaching contract, not arbitrary third-party case files."""
    check(c["schema"] == "rdl.p02.v1" and c["disclaimer"] == NOTICE, "Phiên bản đề")
    check(type(c["seed"]) is int and c["seed"] in TEACHING, "Hạt ngoài bộ bài")
    check(c["months"] == 12 and c["records_days"] == 30, "Kỳ")
    check(c["budget_d"] == 78_000_000, "Trần")
    check({k: tuple(v) for k, v in c["outside"].items()} == OUTSIDE, "Đối chứng")
    check(c["scenarios"] == {
        "base": {"contact_k": 3, "usage_pct": 100, "weight_add": 0, "redemption_add": 0},
        "stress": {"contact_k": 5, "usage_pct": 70, "weight_add": 30, "redemption_add": 30},
    }, "Kịch bản")
    check(sorted(g["group"] for g in c["groups"]) == list("ABCDEFGHIJKL"), "Nhóm")
    for g in c["groups"]:
        check(g["count"] > 0 and type(g["count"]) is int, "Số lượng")
        check(g["eligible"] is (g["group"] != "I"), "Điều kiện tham gia")
        check(all(len(g[k]) == 3 for k in ("balance_30d_k", "value_k", "usage_k")), "Kích thước")
    sheet = sorted((v["code"], v["fee_k"], v["threshold_k"], v["service_k"],
                    v["reward_k"], v["fixed_k"]) for v in c["packages"])
    check(sheet == [
        ("A1", 18, 10000, 4, 8, 100), ("A2", 28, 10000, 4, 8, 100),
        ("A3", 28, 24000, 4, 8, 100), ("B1", 32, 20000, 8, 18, 180),
        ("B2", 46, 32000, 8, 18, 180), ("B3", 54, 32000, 8, 18, 180),
        ("C1", 50, 36000, 12, 30, 310), ("C2", 68, 52000, 12, 30, 310),
        ("C3", 76, 72000, 12, 30, 310),
    ], "Chín gói")
    check(fingerprint({k: v for k, v in c.items() if k != "case_id"}) == c["case_id"],
          "Dấu đề")


def bill(g, v):
    # Equal windows. Use exact balance-days to decide equality at the boundary.
    days = sum(30 * balance for balance in g["balance_30d_k"])
    return v["fee_k"] if Fraction(days, 90) < v["threshold_k"] else 0


def choose(g, offered, settings):
    """Minimize disutility with explicit tie priority, never bank contribution."""
    outside = {"OUT": 0, "SINGLE": -g["single_net_k"]}
    if g["old_net_k"] is not None:
        outside["OLD"] = -g["old_net_k"]
    rank = lambda x: ORDER.index(x if x in OUTSIDE else x[0])
    old = min(outside, key=lambda x: (outside[x], rank(x)))
    scores = {old: outside[old]}
    if g["eligible"]:
        weight = Fraction(g["weight_pct"] + settings["weight_add"], 100)
        for code, v in offered.items():
            scores[code] = weight * bill(g, v) - g["value_k"][rank(code) - 3]
    return old, min(scores, key=lambda x: (scores[x], rank(x)))


def ledger(c, code, world):
    """Independently close old and new books in thousands, convert to dong once."""
    check(code in CODES and world in WORLDS, "Biểu hoặc tình huống")
    offered = {v["code"]: v for v in c["packages"] if v["code"] in code.split("+")}
    s = c["scenarios"][world]
    prior, retained, end = Counter(), Counter(), Counter()
    bookings = {}
    waived = billed = gross = outreach_n = usage = service = rewards = 0
    for g in c["groups"]:
        n = g["count"]
        previous, choice = choose(g, offered, s)
        prior[previous] += n
        end[choice] += n
        bookings[g["group"]] = choice
        if g["eligible"] and offered:
            outreach_n += n
        if choice in OUTSIDE:
            retained[previous] += n
            continue
        v = offered[choice]
        charged = bill(g, v)
        gross += n * v["fee_k"]
        billed += n * charged
        if charged == 0:
            waived += n
        t = "ABC".index(choice[0])
        usage += n * g["usage_k"][t] * Fraction(s["usage_pct"], 100)
        consumed = min(Fraction(g["redeem_pct"] + s["redemption_add"], 100), 1)
        rewards += n * v["reward_k"] * consumed
        service += n * v["service_k"]

    moved = prior - retained
    adopters = sum(end[x] for x in offered)
    check(sum(moved.values()) == adopters and waived <= adopters <= outreach_n, "Dân số")
    contact = outreach_n * s["contact_k"]
    fixed = sum(v["fixed_k"] for v in offered.values())
    receipts = lambda book: sum(book[k] * f for k, (f, _) in OUTSIDE.items())
    running = lambda book: sum(book[k] * o for k, (_, o) in OUTSIDE.items())
    start = 12 * (receipts(prior) - running(prior))
    income = receipts(retained) + billed + usage
    paid = running(retained) + service + fixed + rewards
    finish = 12 * (income - paid) - contact
    fund = 12 * (fixed + rewards) + contact
    flows = {
        "current_book": start, "with_menu": finish, "value": finish - start,
        "budget_use": fund, "fees": 12 * billed, "usage": 12 * usage,
        "waived_face": 12 * (gross - billed), "fixed": 12 * fixed, "outreach": contact,
        "service": 12 * service, "rewards": 12 * rewards,
        "lost_fees": 12 * receipts(moved), "lost_old_fees": 12 * moved["OLD"] * OUTSIDE["OLD"][0],
        "saved_service": 12 * running(moved),
    }
    check(all((1000 * amount).denominator == 1 for amount in flows.values()), "Đồng lẻ")
    money = {name + "_d": int(1000 * amount) for name, amount in flows.items()}
    return dict(money, choices=bookings, adopted=adopters, waived=waived,
                from_old=moved["OLD"], from_single=moved["SINGLE"], from_out=moved["OUT"],
                contacted=outreach_n)


def evaluate(c):
    check_case(c)
    table = {}
    for code in CODES:
        worlds = {w: ledger(c, code, w) for w in WORLDS}
        table[code] = dict(worlds,
                           safe=max(row["budget_use_d"] for row in worlds.values()) <= c["budget_d"],
                           base_value=worlds["base"]["value_d"],
                           robust_value=min(row["value_d"] for row in worlds.values()))
    return table


def optima(table):
    return {target: max(row[target + "_value"] for row in table.values() if row["safe"])
            for target in ("base", "robust")}


def points(actual, best, weight):
    check(best >= 0 and actual <= best, "Cận chính sách khả thi")
    if best == 0:
        return weight if actual == 0 else 0
    return int(Fraction(max(actual, 0), best) * weight)


def score(table, best, base, robust):
    earned = {}
    for field, code, weight in (("base", base, 40), ("robust", robust, 60)):
        actual = table[code][field + "_value"]
        earned[field] = points(actual, best[field], weight) if table[code]["safe"] else 0
    valid = all(table[x]["safe"] for x in (base, robust))
    total = sum(earned.values()) if valid else 0
    return total, total >= 80, earned
