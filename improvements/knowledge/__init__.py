"""O32. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
MODES = ("steady", "updates", "surge")
PROFILES = {"base": (1, 1), "review2": (2, 1), "repair2": (1, 2)}
THRESHOLDS = (40, 80, 90, 100)
DEV = 291000
TEST = 292000
BOOT = 298000
REPEATS = 20000
MIN_N = 600
MIN_COVERAGE = 0.50
