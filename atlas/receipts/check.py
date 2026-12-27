"""Kiểm độc lập ghép khoản thu. Mọi ví dụ đều là giả lập."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import match  # noqa: E402

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def enumerate_scores(weights):
    """Liệt kê mọi ghép một-một, kể cả phương án không ghép gì."""
    plans = []
    columns = range(len(weights[0]) if weights else 0)
    used = set()
    edges = set()

    def visit(row, score):
        if row == len(weights):
            plans.append((score, frozenset(edges)))
            return
        visit(row + 1, score)
        for col in columns:
            value = weights[row][col]
            if value and col not in used:
                used.add(col)
                edges.add((row, col))
                visit(row + 1, score + value)
                edges.remove((row, col))
                used.remove(col)

    visit(0, 0)
    return plans


def compare(weights, margins):
    plans = enumerate_scores(weights)
    best, winner = max(plans, key=lambda item: item[0])
    # Chỉ cần xét cạnh của một nghiệm tốt nhất vì chính nghiệm ấy cũng đạt ngưỡng.
    gaps = {e: best - max(s for s, plan in plans if e not in plan) for e in winner}
    original = [row[:] for row in weights]
    for margin in margins:
        # Lấy giao trực tiếp theo định nghĩa, độc lập với phép tính độ giảm điểm.
        common = set(winner)
        for score, plan in plans:
            if score >= best - margin:
                common.intersection_update(plan)
        expected = {edge: gaps[edge] for edge in common}
        actual = match.choose(weights, margin)
        assert weights == original, "Đã thay đổi đề bài"
        assert type(actual) is tuple and len(actual) == 2
        value, chosen = actual
        assert type(value) is int and type(chosen) is dict
        assert all(type(e) is tuple and len(e) == 2 and all(type(i) is int for i in e)
                   and type(g) is int and g > margin for e, g in chosen.items())
        assert actual == (best, expected), (weights, margin, best, expected, actual)


def check_matrices():
    margins = (0, 1, 2)
    small = 0
    for entries in product((0, 1, 3), repeat=9):
        compare([list(entries[i:i+3]) for i in (0, 3, 6)], margins)
        small += 1
    assert small == 19683
    print(f"3×3 · {small} ma trận · {small * len(margins)} lần đối chiếu", flush=True)

    # Nhiều nghiệm đồng hạng, đổi chéo, thiếu cạnh và đường chéo trội.
    rng = Random(280)
    larger = [
        [[0] * 6 for _ in range(6)],
        [[1] * 6 for _ in range(6)],
        [[15 if i == j else 14 if j == (i + 1) % 6 else 0 for j in range(6)]
         for i in range(6)],
        [[10, 9, 0, 0, 0, 0], [9, 0, 0, 0, 0, 0]] +
        [[0, 0, 2, 2, 0, 0] for _ in range(4)],
    ]
    for _ in range(12):
        larger.append([[rng.randrange(10) for _ in range(6)] for _ in range(6)])
    margins = (0, 1, 2, 5, 6, 100)
    for matrix in larger:
        compare(matrix, margins)
    print(f"6×6 · {len(larger)} ma trận · {len(larger) * len(margins)} lần đối chiếu")

    # Kiểm ma trận chữ nhật và chênh đúng một điểm trên số nguyên rất lớn.
    large = 2**60
    for extra in ([], [[], []], [[large, large + 1]], [[large], [large + 1]]):
        compare(extra, margins)
    print("Qua 4 ca rỗng hoặc chữ nhật, mỗi ca 6 mức biên.")


def verify_result(result, optimum, rows, orders, payments):
    assert set(result) == {"optimum", "suggestions", "review_orders", "review_payments"}
    assert type(result["optimum"]) is int and result["optimum"] == optimum, result
    assert all(type(gap) is int for _, _, gap in result["suggestions"])
    assert result["suggestions"] == rows, result
    assert result["review_orders"] == orders, result
    assert result["review_payments"] == payments, result


def check_examples():
    # A và B hòa trước khi nhận Q. Giờ phát sinh của Q không đủ để dùng khoản thu này.
    examples = (
        (0, 2, 0, [], [], []),
        (4, 2, 0, [], ["A", "B"], []),
        (5, 2, 0, [], ["A", "B", "C"], []),
        (7, 0, 11, [], ["A", "B", "C"], ["P"]),
        (15, 2, 54, [("C", "R", 43)], ["A", "B"], ["P"]),
        (21, 2, 54, [("C", "R", 43)], ["A", "B"], ["P"]),
        (22, 2, 95, [("A", "Q", 41), ("B", "P", 11), ("C", "R", 43)], [], []),
        (22, 11, 95, [("A", "Q", 41), ("C", "R", 43)], ["B"], ["P"]),
        (22, 41, 95, [("C", "R", 43)], ["A", "B"], ["P", "Q"]),
        (22, 43, 95, [], ["A", "B", "C"], ["P", "Q", "R"]),
    )
    for now, margin, *wanted in examples:
        verify_result(match.example(now, margin), *wanted)
    print(f"Ví dụ · {len(examples)} tổ hợp thời điểm và biên")


def reject(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError("Đã chấp nhận đầu vào không hợp lệ")


def check_suggestions():
    from dataclasses import replace

    order = match.Event("A", "shop", 80_000, 10, 10)
    payment = match.Event("P", "shop", 80_000, 10, 10)

    def one(o, p, expected, margin=0):
        kept = expected > margin
        rows = [("A", "P", expected)] if kept else []
        verify_result(match.suggest([o], [p], 100, margin), expected, rows,
                      [] if kept else ["A"], [] if kept else ["P"])

    # Số tiền là số nguyên theo một đồng tiền. Chênh lệch được đo bằng điểm.
    one(order, payment, 16, 15)
    one(order, payment, 16, 16)
    one(order, replace(payment, ref="A"), 48)
    one(order, replace(payment, minute=9), 0)
    one(order, replace(payment, minute=25, received=60), 1)
    one(order, replace(payment, minute=25, received=60), 1, 1)
    one(order, replace(payment, minute=26, received=26, ref="A"), 0)
    one(replace(order, manual=True), payment, 0)
    one(order, replace(payment, manual=True), 0)
    one(order, replace(payment, ref="other"), 0)
    one(order, replace(payment, shop="other"), 0)
    one(order, replace(payment, currency="USD"), 0)
    one(replace(order, currency="USD"), replace(payment, currency="USD"), 16)
    one(order, replace(payment, amount=79_999), 0)
    one(replace(order, amount=0), replace(payment, amount=0), 0)
    one(replace(order, amount=-1), replace(payment, amount=-1), 0)
    one(replace(order, amount=2**60), replace(payment, amount=2**60 + 1), 0)
    one(replace(order, amount=2**60), replace(payment, amount=2**60), 16)
    verify_result(match.suggest([order], [], 10), 0, [], ["A"], [])
    verify_result(match.suggest([], [payment], 10), 0, [], [], ["P"])
    # Điểm cặp B–P là 7 nhưng bỏ cặp chỉ giảm 1 vì còn cách ghép A–P được 6 điểm.
    newer = replace(order, key="B", minute=11, received=11)
    later = replace(payment, minute=20, received=20)
    for both in ([order, newer], [newer, order]):
        verify_result(match.suggest(both, [later], 20, 0), 7, [("B", "P", 1)], ["A"], [])
        verify_result(match.suggest(both, [later], 20, 1), 7, [], ["A", "B"], ["P"])

    # Một bản đến sau không được làm biến mất khoản thu đã ghi nhận.
    duplicate = replace(payment, received=20)
    for pair in ([duplicate, payment], [payment, duplicate]):
        for now in (10, 20):
            verify_result(match.suggest([order], pair, now), 16, [("A", "P", 16)], [], [])
    conflict = replace(duplicate, amount=40_000)
    verify_result(match.suggest([order], [payment, conflict], 19), 16, [("A", "P", 16)], [], [])
    reject(match.suggest, [order], [payment, conflict], 20)
    reject(match.suggest, [order, replace(order, shop="other")], [payment], 10)

    # Khóa đơn có tham chiếu trùng hoặc mâu thuẫn với khoản thu đã nhận,
    # kể cả khi có một khoản thu khác đúng số tiền nhưng thiếu tham chiếu.
    linked = replace(payment, key="Q", ref="A", received=21)
    other = replace(linked, key="R")
    verify_result(match.suggest([order], [payment, linked, other], 21), 0, [],
                  ["A"], ["P", "Q", "R"])
    for disputed in (replace(linked, manual=True), replace(linked, amount=81_000),
                     replace(linked, currency="USD"), replace(linked, shop="other")):
        verify_result(match.suggest([order], [disputed, payment], 20), 16,
                      [("A", "P", 16)], [], [])
        verify_result(match.suggest([order], [disputed, payment], 21), 0,
                      [], ["A"], ["P", "Q"])
    for invalid in (None, True, -1, 1.0, "10"):
        reject(match.suggest, [order], [payment], invalid)
        reject(match.suggest, [order], [payment], 10, invalid)
    for kwargs in (dict(amount=80_000.0), dict(amount=True), dict(received=True),
                   dict(minute=False), dict(minute=-1), dict(minute=11), dict(ref=None),
                   dict(key=""), dict(currency=" "), dict(shop=""), dict(manual=1)):
        reject(match.suggest, [order], [replace(payment, **kwargs)], 10)
    many = [replace(payment, key=str(i)) for i in range(11)]
    reject(match.suggest, [order], many, 10)
    many[-1] = replace(many[-1], received=11)
    verify_result(match.suggest([order], many, 10), 16, [], ["A"], sorted(map(str, range(10))))
    print("Qua kiểm thời gian, đơn vị, hòa điểm, trùng mã, cờ manual và dữ liệu sai.")


def main():
    if not __debug__:
        sys.exit("Cần bật assert, bỏ tùy chọn -O.")
    print(NOTICE)
    check_examples()
    check_suggestions()
    check_matrices()


if __name__ == "__main__":
    main()
