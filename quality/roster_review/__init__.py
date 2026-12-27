"""Independent review of P09, development days only."""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
DAYS = tuple(range(2201, 2221))
DELTAS = (-2, -1, 0, 1, 2)
POLICIES = ("fixed", "roster", "balanced")


def require(ok, where):
    if not ok:
        raise ValueError(where)
