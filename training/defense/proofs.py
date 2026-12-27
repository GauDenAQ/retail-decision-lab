"""Independent arithmetic for the twelve hand-sized, synthetic defense cases.

All monetary inputs use the units of the corresponding question. No optimizer or
project-specific data generator is called. Table rows are identified by label.
"""

from __future__ import annotations

from fractions import Fraction as F
from itertools import accumulate, product
from math import ceil
from statistics import mean


def assistance(rows, _):
    def effect(row):
        age, delay, before, after, pending = row
        if age + delay > 72 or not 0 <= before <= after <= 100 or not 0 < pending <= 100:
            raise ValueError("P05 · thời hạn hoặc xác suất không hợp lệ")
        gain = F(after - before, 100)
        return gain, gain * F(pending, 100)

    raw_a, a = effect(rows["A"])
    _, b = effect(rows["B"])
    return {
        "A có điều kiện": raw_a,
        "A lúc chốt": a,
        "B lúc chốt": b,
        "Điểm hòa": b / raw_a,
        "Lợi thế B": b - a,
    }


def cashback(rows, _):
    def payout(net):
        return min(15_000, net * 50 // 10_000) if net >= 1_000_000 else 0

    balances = [gross - refund for gross, refund in rows.values()]
    return {
        "Gộp sai": payout(sum(balances)),
        "Theo thẻ": sum(map(payout, balances)),
        "Cam kết": len(rows) * 15_000,
        "Thiếu quỹ": len(rows) * 15_000 - 30_000,
        "Trần an toàn": 30_000 // len(rows),
    }


def assignments(rows, _):
    items = [(m, v - (fee if old != 0 else 0)) for m, v, old, fee in rows.values()]
    whole = [
        (sum(mask[i] * m for i, (m, _) in enumerate(items)),
         sum(mask[i] * v for i, (_, v) in enumerate(items)))
        for mask in product((0, 1), repeat=len(items))
    ]

    def best(cap):
        return max(value for time, value in whole if time <= cap)

    left, upper = 37, F(0)
    for duration, net in sorted(items, key=lambda pair: F(pair[1], pair[0]), reverse=True):
        use = min(duration, left)
        upper += max(0, net) * F(use, duration)
        left -= use
    return {
        "Cận chia nhỏ": upper,
        "Việc nguyên": best(37),
        "Gói hai phút": best(39) - 40,
        "Gói ba phút": best(40) - 80,
        "Lãi thêm": best(40) - 80 - best(37),
    }


def portfolios(rows, _):
    x, y = zip(*rows.values(), strict=True)

    def measure(losses, fee):
        tail = mean(sorted(map(F, losses), reverse=True)[:2])
        profit = 10 - mean(map(F, losses)) - fee
        return profit, tail, profit - tail / 2

    def split(second):
        amounts = [F(i + j, 2) for i, j in zip(x, second, strict=True)]
        return measure(amounts, 1)

    hold = measure(x, 0)
    hedge = split(y)
    aligned = split(sorted(y))
    return {
        "Giữ X": hold[2],
        "Lãi chia đôi": hedge[0],
        "Đuôi gốc": hedge[1],
        "Điểm gốc": hedge[2],
        "Đuôi ghép sai": aligned[1],
        "Điểm ghép sai": aligned[2],
    }


def queue(rows, _):
    # For this instance A starts on worker 0, B on worker 1, before A's return.
    first, arrive_a, duration, due_a = rows["A"]
    second, arrive_b, service, due_b = rows["B"]
    ready = arrive_a + duration + 12
    if (first, second) != (0, 1) or arrive_b >= ready or service < 2:
        raise ValueError("P09 · dữ liệu ngoài phạm vi chứng minh của phiếu")
    extra = ceil(F(duration, 2))

    def replay(minutes):
        end = arrive_b + minutes
        earliest = max(ready, end) + extra
        count = int(end <= min(360, due_b)) + int(earliest <= min(360, due_a))
        return earliest, count

    return {
        "A quay lại": ready,
        "Lần sửa": extra,
        "Sớm nhất": replay(service)[0],
        "Đúng hạn": replay(service)[1],
        "Khi rút một phút": replay(service - 1)[1],
    }


def lock(forecasts):
    """Maximize predicted net gain without a parameter for the hidden outcomes."""
    options = [(0, "", 0)]
    for customer, (control, day1, day7) in forecasts.items():
        for action, value in enumerate((day1, day7), start=1):
            # Margin is 100 thousand. A percentage point is worth 1 thousand.
            options.append((value - control - 6, customer, action))
    return min(options, key=lambda row: (-row[0], row[1], row[2]))


def retention(rows, future):
    m = {k: row[:3] for k, row in rows.items()}
    n = {k: row[3:] for k, row in rows.items()}
    plan_m, plan_n = lock(m), lock(n)

    def value(choice):
        _, client, action = choice
        return future[client][action] - future[client][0] - 6 if client else 0

    def brier_extra(model):
        return mean(
            F(prediction - p, 100) ** 2
            for client, cells in model.items()
            for prediction, p in zip(cells, future[client], strict=True)
        )

    return {
        "Dự báo M": plan_m[0],
        "Dự báo N": plan_n[0],
        "Brier tăng M": brier_extra(m),
        "Brier tăng N": brier_extra(n),
        "Lãi chấm M": value(plan_m),
        "Lãi chấm N": value(plan_n),
        "Chênh lãi": value(plan_n) - value(plan_m),
    }


def merchants(rows, _):
    deals = [(u, before - 15 * u) for u, before in rows.values()]

    def best(budget):
        def payoff(mask):
            used = sum(m * u for m, (u, _) in zip(mask, deals))
            if used > budget:
                return 0
            return sum(m * v for m, (_, v) in zip(mask, deals))
        return max(map(payoff, product((0, 1), repeat=len(deals))))

    def upper(price):
        return 3 * price + sum(max(0, v - price * u) for u, v in deals)

    corners = {F(0)} | {F(v, u) for u, v in deals if v > 0}
    price = min(corners, key=upper)
    return {
        "Lãi khả thi": best(3),
        "Giá phụ": price,
        "Cận trên": upper(price),
        "Lãi tăng": best(4) - best(3),
    }


def experiment(rows, _):
    rounds, pairs, capacity, pair_fee, day_fee, budget = rows["G"]
    if rounds != 2 or pairs % 20:
        raise ValueError("P12 · cần hai đợt và số cặp tròn lô")
    days = ceil(F(pairs, capacity))
    cost = days * day_fee + pairs * pair_fee
    a = F(5, 100 * 3 * rounds)
    # Enumerate both independent block outcomes. Block 2 is ignored on early stop.
    paths = (("win", a), ("stop", a), ("continue", 1 - 2 * a))
    spent = risk = over = F(0)
    for (first, p), (second, q) in product(paths, repeat=2):
        again = first == "continue"
        total = cost * (1 + int(again))
        spent += p * q * total
        risk += p * q * (first == "win" or (again and second == "win"))
        over += p * q * (total > budget)
    return {
        "Ngày mỗi đợt": days,
        "Báo thắng sai": risk,
        "Chi kỳ vọng": spent,
        "Cam kết": cost * rounds,
        "Xác suất vượt": over,
    }


def stock_cost(plan, demand, fee):
    visit, target = plan
    stock = shortage = balances = 0
    for day, amount in enumerate(demand):
        if day == visit:
            stock = max(stock, target)
        delivered = min(stock, amount)
        shortage += amount - delivered
        stock -= delivered
        balances += stock
    terminal = max(0, 3 - stock)
    total = fee * int(visit is not None) + 2 * balances + 5 * (shortage + terminal)
    return total, shortage, terminal


def inventory(rows, future):
    demand = [rows["D0"][0], rows["D1"][0]]
    omit = (None, 0)
    plans = [omit, *product(range(2), range(1, 5))]

    def choose(fee):
        return min(plans, key=lambda p: (stock_cost(p, demand, fee)[0], p != omit))

    opt = choose(7)
    actual = [future["D0"][0], future["D1"][0]]
    realized, shortage, terminal = stock_cost(opt, actual, 7)
    return {
        "Ngày nạp": opt[0],
        "Mức nạp tới": opt[1],
        "Chi dự báo": stock_cost(opt, demand, 7)[0],
        "Chuyến khi phí 9": int(choose(9) != omit),
        "Thiếu phục vụ": shortage,
        "Hụt cuối kỳ": terminal,
        "Chi chấm": realized,
        "Bỏ qua": stock_cost(omit, actual, 7)[0],
    }


def reservations(rows, _):
    clients = tuple(rows.values())
    quota = ceil(F(sum(remote for _, remote in clients), 2))

    def plans(second):
        for choices in product((None, 0, second), repeat=len(clients)):
            if choices.count(0) > 1 or choices.count(second) > 3:
                continue
            allocated = [
                (abs(x - site), far)
                for (x, far), site in zip(clients, choices) if site is not None
            ]
            if any(d > 40 for d, _ in allocated):
                continue
            yield sum(far for _, far in allocated), len(allocated), sum(d for d, _ in allocated)

    served, neg_distance = max((s, -d) for r, s, d in plans(70) if r >= quota)
    return {
        "Số xa tối thiểu": quota,
        "Xa tối đa ở 71": max(r for r, _, _ in plans(71)),
        "Chỗ ở 70": served,
        "Tổng mét": -neg_distance,
    }


def alerts(rows, _):
    paths = tuple(rows.values())
    shuffled = list(zip(*(sorted(c) for c in zip(*paths, strict=True)), strict=True))

    def quantile(sample):
        lows = sorted(min(5 + delta for delta in accumulate(path)) for path in sample)
        return lows[ceil(F(len(sample), 2)) - 1]

    # An alert in the no-shortfall week costs both false-positive and nuisance points.
    original, changed = quantile(paths), quantile(shuffled)
    return {
        "Phân vị gốc": original,
        "Phân vị ghép lại": changed,
        "Hiệu điểm": F(-22, 10) * (int(changed < 0) - int(original < 0)),
    }


def schedules(rows, extra):
    phases = ((rows["A1"], rows["A2"]), (rows["B1"],))
    if rows["A1"][-1] != rows["A2"][-1]:
        raise ValueError("P16 · lãi quý của A không nhất quán")
    capacities = ((8, 3, 3), (8, 3, 3 + extra), (8, 3, 3))
    for start_a, start_b in product((None, 0, 1), (None, 0, 1, 2)):
        used = [[0] * 3 for _ in capacities]
        net = 0
        for begin, series in zip((start_a, start_b), phases):
            if begin is None:
                continue
            net += (6 - begin - len(series)) * series[0][-1]
            for q, stage in enumerate(series, start=begin):
                net -= stage[0]
                for col, units in enumerate(stage[:3]):
                    used[q][col] += units
        if all(u <= c for actual, cap in zip(used, capacities) for u, c in zip(actual, cap)):
            yield net, start_a, start_b


def initiatives(rows, _):
    best = max(schedules(rows, 0), key=lambda plan: plan[0])
    expanded = max(schedules(rows, 3), key=lambda plan: plan[0])
    alternatives = {(a, b): v for v, a, b in schedules(rows, 0)}
    return {
        "A đi trước": alternatives[0, 2],
        "B đi trước": alternatives[1, 0],
        "Chênh lệch": best[0] - alternatives[0, 2],
        "Sau tăng công": expanded[0],
        "Lợi ích tăng": expanded[0] - best[0],
    }


CASES = {
    "P05": ("A B", 5, assistance),
    "P06": ("A B C", 2, cashback),
    "P07": ("X Y", 4, assignments),
    "P08": ("S1 S2 S3 S4", 2, portfolios),
    "P09": ("A B", 4, queue),
    "P10": ("A B", 6, retention),
    "P11": ("A B", 2, merchants),
    "P12": ("G", 6, experiment),
    "P13": ("D0 D1", 1, inventory),
    "P14": ("A B C D", 2, reservations),
    "P15": ("T1 T2 T3 T4", 2, alerts),
    "P16": ("A1 A2 B1", 4, initiatives),
}
