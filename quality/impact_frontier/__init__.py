"""RDL-121. Budget sweep on public development cohorts only."""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SEEDS = tuple(range(8801, 8833))
UNIT, LIMIT, BASE = 4000, 1536, 768  # LIMIT and BASE count units of 4,000 VND.
METHODS = ("T", "R", "ratio", "risk", "none")
SCENES = ("future", "shock", "null")
TOL = 1e-5  # VND
JS_BUDGETS = (
    0,
    3999,
    4000,
    12000,
    52000,
    768000,
    1536000,
    2304000,
    3068000,
    3072000,
    3072001,
    3076000,
    4608000,
    6143999,
    6144000,
)


def need(condition, message):
    if not condition:
        raise ValueError(message)
