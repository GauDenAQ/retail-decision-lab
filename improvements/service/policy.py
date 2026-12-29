"""Điều chỉnh lịch R30 chỉ từ các quan sát tại thời điểm xếp lại ca."""

from __future__ import annotations

from quality.appointment_cost import choice
from research.shift_assignment.market import WEIGHTS
from research.shift_assignment.plan import Board

DELAY, FEE, LIMIT = 30, 14_000, 12
VARIANTS = ("free", "late", "window", "aligned", "bounded")


def _openings(board):
    booked = {}
    for route in board.p["prior"]:
        clock = 0
        for i in route:
            booked[i] = clock
            clock += board.jobs[i]["minutes"]
    return booked


def _prefix_size(b, j, row):
    time = b.ready[j]
    for k, i in enumerate(row[:LIMIT]):
        time += b.period[i] + 5
        if time > b.p["horizon"]:
            return k
    return min(len(row), LIMIT)


def _independent(starts, n):
    """Phân phối giờ sẵn sàng cộng nhiễu tích lũy sau k việc."""
    table = [starts]
    for _ in range(n - 1):
        nxt = {}
        for t, weight in table[-1].items():
            for x, a in WEIGHTS:
                z = t + x
                nxt[z] = nxt.get(z, 0) + weight * a
        table.append(nxt)
    return table


class Prefix:
    """Một nhân viên và đoạn lịch chắc chắn hoàn tất kể cả khi mọi việc đều chậm."""

    def __init__(self, b, j, row, booked):
        self.n = n = _prefix_size(b, j, row)
        self.b, self.j, self.row, self.booked = b, j, row, booked
        self.first, self.last = min(b.start_mass[j]), b.ready[j]
        self.maximum = [0] * (1 << n)
        self.minimum = [0] * (1 << n)
        for mask in range(1, 1 << n):
            bit = mask & -mask
            i = row[bit.bit_length() - 1]
            self.maximum[mask] = self.maximum[mask ^ bit] + b.period[i] + 5
            self.minimum[mask] = self.minimum[mask ^ bit] + b.period[i] - 5
        self.thresholds = []
        for i in row[:n]:
            limits = [booked[i] + DELAY] if i in booked else []
            if b.loss[i]:
                limits += [b.jobs[i]["due"] - b.period[i] - x for x, _ in WEIGHTS]
            self.thresholds.append(limits)
        self.independent = _independent(b.start_mass[j], n)
        self.memo = {}

    def _value(self, i, size, total):
        """Tổng điểm có thể thay đổi dưới I và C, cùng mẫu số 60 × 5ⁿ."""
        key = i, size, total
        if key in self.memo:
            return self.memo[key]
        b, n = self.b, self.n
        by = self.booked[i] + DELAY if i in self.booked else -1
        ontime = b.jobs[i]["due"] - b.period[i]
        independent = sum(
            w * ((FEE * 5 if t + total <= by else 0)
                 + b.loss[i] * sum(v for x, v in WEIGHTS if t + total + x <= ontime))
            for t, w in self.independent[size].items()
        )
        # C chỉ rút một lần cho cả vùng. Kỳ vọng cộng được giữa các nhân viên.
        common = sum(
            w * v * ((FEE if t + total + size * x <= by else 0)
                     + (b.loss[i] if t + total + (size + 1) * x <= ontime else 0))
            for t, w in b.start_mass[self.j].items() for x, v in WEIGHTS
        )
        score = independent * b.powers[n - size - 1] + common * b.powers[n - 1]
        self.memo[key] = score
        return score

    def _allows(self, mask, k, variant):
        """Kiểm từng việc trên hai lịch ghép cặp dùng chung mọi thời lượng."""
        if variant == "free":
            return True
        old = (1 << k) - 1
        if old == mask:
            return True
        lo, hi = self.minimum, self.maximum
        # Các việc chung và giờ sẵn sàng triệt tiêu trong hiệu giờ bắt đầu.
        ahead = hi[old & ~mask] - lo[mask & ~old]
        behind = hi[mask & ~old] - lo[old & ~mask]
        if variant == "bounded" and max(ahead, behind) > 60:
            return False
        if behind > 0 and any(self.first + lo[old] <= q < self.last + hi[mask]
                              for q in self.thresholds[k]):
            return False
        if variant == "late":
            return True
        i = self.row[k]
        if i not in self.booked:
            return behind <= 0
        appointment = self.booked[i]
        if variant == "window":
            if behind > 0 and self.last + hi[mask] > appointment + DELAY:
                return False
            if ahead > 0 and self.first + lo[mask] < appointment - DELAY:
                return False
        else:
            # |mới - hẹn| ≤ |cũ - hẹn|. Hiệu khác 0 cách nhau ít nhất 5 phút.
            if behind > 0 and 2 * self.last + hi[mask] + min(hi[old], hi[mask] - 5) > 2 * appointment:
                return False
            if ahead > 0 and 2 * self.first + lo[mask] + max(lo[old], lo[mask] + 5) < 2 * appointment:
                return False
            # Không biến hẹn quá muộn thành quá sớm khi đi qua giờ hẹn.
            if ahead > 0 and self.first + lo[mask] < appointment - DELAY <= self.last + hi[old]:
                return False
        return True

    def solve(self, variant):
        if variant not in VARIANTS:
            raise ValueError("Biến thể không được hỗ trợ")
        if self.n < 2:
            return list(self.row)
        # Mục tiêu cộng theo tập việc đã làm. Ưu tiên ít đổi vị trí khi hòa.
        dp = {0: (0, 0, ())}
        full = (1 << self.n) - 1
        for mask in range(full):
            if mask not in dp:
                continue
            score, stable, taken = dp[mask]
            size = mask.bit_count()
            nominal = (self.maximum[mask] + self.minimum[mask]) // 2
            remaining = full ^ mask
            while remaining:
                bit = remaining & -remaining
                remaining ^= bit
                k = bit.bit_length() - 1
                if not self._allows(mask, k, variant):
                    continue
                i = self.row[k]
                candidate = score + self._value(i, size, nominal), stable - abs(size - k), taken + (i,)
                target = mask | bit
                if target not in dp or candidate > dp[target]:
                    dp[target] = candidate
        return list(dp[full][2]) + list(self.row[self.n:])


def _run(problem, options, variants):
    pick = choice.decide(problem, options, delay=DELAY, fee=FEE, rule="R")
    anchor = options[pick.selected]
    board = Board(problem)
    try:
        booked = _openings(board)
        alternatives = {k: [] for k in variants}
        for j, row in enumerate(anchor):
            prefix = Prefix(board, j, row, booked)
            for key in variants:
                alternatives[key].append(prefix.solve(key))
        for routes in alternatives.values():
            board.check(routes)
        return pick.selected, alternatives
    finally:
        board.prefix.cache_clear()


def decide(problem, options):
    """Trả về lịch đã bảo vệ, chỉ yêu cầu dữ liệu quan sát và bốn lịch hợp lệ."""
    return _run(problem, options, ("aligned",))[1]["aligned"]


def comparison(problem, options):
    """Lưu riêng các biến thể thí nghiệm để đo giá của từng điều kiện."""
    return _run(problem, options, VARIANTS)
