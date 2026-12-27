"""Development-only stress test of participation uncertainty in P02."""

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PROTOCOL_LF = "59a10e9cdcca2a91db4abe13f62283806f94d4860a9d6f0243b2d14c28e37e26"
TRAIN = tuple(range(4601, 4619))
TEST = tuple(range(4619, 4631))
SCENES = ("base", "shift", "reversal")
METHODS = ("none", "fixed", "nominal", "immediate", "option", "mid", "floor",
           "robust", "pure", "blind120", "plugin", "probe")
GRID = (.25, .5, .625, .75, 1.)
CASES = {**{str(q): q for q in (*GRID, .1)}, "variable": .25, "false_positive": .25}
