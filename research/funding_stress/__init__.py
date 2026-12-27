"""RDL-108. A finite synthetic development experiment on dates and maturities."""
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SEEDS = tuple(range(4501, 4531))
PREMIUM = 20
STARTS = (1, 12, 24)
SCENES = {
    "base": ((165,190,215), 0.08, STARTS, 0),
    "lag": ((165,190,215), 0.08, STARTS, 7),
    "late": ((165,190,215), 0.08, (31,31,31), 0),
    "stress": ((105,130,155), 0.36, STARTS, 7),
    "reversal": ((235,165,75), 0.36, STARTS, 0),
}
METHODS = ("keep", "uniform", "nominal", "bucket", "dated")
GROUPS = 12
HORIZON = 398  # All events at dates 1..396, plus closing zero.
BUFFER = .02

