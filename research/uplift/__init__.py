"""P10 extension. Synthetic data only. Restrict library threads at the CLI boundary."""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
DEVELOPMENT = tuple(range(8801, 8833))
SCENES = ("future", "shock", "null")
METHODS = ("none", "risk", "ratio", "T", "R")
PERIODS = {-240: (32768, 0.08), -120: (8192, 0.15), 0: (4096, 0.24)}
FEES = (0, 4, 12)
DAYS = (None, 1, 7)
UNIT = "nghìn đồng/90 ngày"
