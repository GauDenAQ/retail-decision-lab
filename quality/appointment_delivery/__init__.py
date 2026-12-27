"""Read-only checks of the published P07 tables using only the standard library."""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
N = 1024


def require(ok, label):
    if not ok:
        raise ValueError(label)
