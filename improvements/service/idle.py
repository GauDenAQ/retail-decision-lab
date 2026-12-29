"""Xếp việc đã sẵn sàng vào khoảng chờ lịch hẹn, kiểm cả phần đuôi của tuyến."""

from research.shift_assignment.market import WEIGHTS
from research.shift_assignment.plan import Board, require
from .policy import _openings


class Line:
    """Mỗi việc có một tập giờ đến cho phép. Hai lịch dùng cùng giờ đến."""

    def __init__(self, board, j, releases, booked):
        self.b, self.j, self.release, self.booked = board, j, releases, booked
        self.latest = [board.p["horizon"] - d - 5 for d in board.period]

    def start(self, t, i, arrival):
        opened = max(t, arrival)
        return opened if opened <= self.latest[i] else None

    def end(self, t, i, noise, arrival):
        opening = self.start(t, i, arrival)
        return t if opening is None else opening + self.b.period[i] + noise

    def states(self, row):
        """Tập mọi mốc có thể trước mỗi việc, kể cả khi bỏ một việc ở cuối."""
        clocks = [set(self.b.start_mass[self.j])]
        for i in row:
            clocks.append({self.end(t, i, x, r) for t in clocks[-1] for x, _ in WEIGHTS
                           for r in self.release[i]})
        return clocks

    def safe_if_added(self, i, start):
        """Không tăng chi phí hay tạo việc quá sớm khi phục vụ thay vì bỏ."""
        if i in self.booked and start < self.booked[i] - 30:
            return False
        could_be_late = start + self.b.period[i] + 5 > self.b.jobs[i]["due"]
        return self.b.gain[i, self.j] >= self.b.loss[i] * could_be_late

    def preserves(self, pairs, suffix):
        """Một cặp đồng hồ cho mỗi đường đã đi, cùng thời lượng cho cùng một việc."""
        for i in suffix:
            future = set()
            for old, new in pairs:
                if old == new:
                    continue
                for r in self.release[i]:
                    a, b = self.start(old, i, r), self.start(new, i, r)
                    if a is not None:
                        if b is None or b > a:
                            return False
                        if i in self.booked and b < min(a, self.booked[i] - 30):
                            return False
                    elif b is not None and not self.safe_if_added(i, b):
                        return False
                    for x, _ in WEIGHTS:
                        left, right = self.end(old, i, x, r), self.end(new, i, x, r)
                        if left != right:
                            future.add((left, right))
            pairs = future
            if not pairs:
                return True
        return True

    def move(self, row, clocks):
        for a, first in enumerate(row):
            barrier = min(self.release[first])
            if max(self.release[first]) > self.latest[first] or max(clocks[a]) >= barrier:
                continue
            # Xét việc ở xa trước để giảm sớm các lần phải bỏ cuối ca.
            for k in range(len(row) - 1, a, -1):
                i = row[k]
                latest = max(max(clocks[a]), max(self.release[i]))
                if latest + self.b.period[i] + 5 > barrier:
                    continue
                earliest = max(min(clocks[a]), min(self.release[i]))
                if i in self.booked and earliest < self.booked[i] - 30:
                    continue
                if not self.safe_if_added(i, latest):
                    continue
                # Việc first bắt đầu ở đúng barrier trong cả hai lịch. Đến k,
                # đồng hồ giống nhau rồi lịch mới không cần làm lại i.
                pairs = {(self.end(t, i, x, r), t) for t in clocks[k]
                         for x, _ in WEIGHTS for r in self.release[i]}
                if self.preserves(pairs, row[k + 1:]):
                    return row[:a] + [i] + row[a:k] + row[k + 1:]
        return None

    def schedule(self, original):
        row = list(original)
        for _ in range(2 * len(row)):
            changed = self.move(row, self.states(row))
            if changed is None:
                break
            row = changed
        return row


def decide(problem, anchor, lead=0, radius=0):
    """Giờ đến quanh giờ hẹn trừ lead phút, bước 5 phút, biên radius phút."""
    b = Board(problem)
    try:
        require(type(lead) is int and 0 <= lead <= b.p["horizon"], "Số phút đến sớm")
        require(type(radius) is int and radius in (0, 15), "Sai số giờ đến")
        b.check(anchor)
        booked = _openings(b)
        release = [tuple(sorted({max(b.p["cut"], booked[i] - lead + x)
                                 for x in range(-radius, radius + 1, 5)}))
                   if i in booked else (b.p["cut"],) for i in range(b.n)]
        revised = [Line(b, j, release, booked).schedule(row) for j, row in enumerate(anchor)]
        b.check(revised)
        return revised
    finally:
        b.prefix.cache_clear()
