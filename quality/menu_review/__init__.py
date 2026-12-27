"""RDL-115. Independent local reconstruction of synthetic P02 data."""
import os

for name in ("MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
             "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[name] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
TRAIN = range(4601, 4619)
DEV = range(4619, 4631)
STATES = ("base", "shift", "reversal")
NAMES = ("none", "fixed", "nominal", "immediate", "option", "mid", "floor",
         "robust", "pure", "blind120", "plugin", "probe")
LEVELS = ("0.25", "0.5", "0.625", "0.75", "1.0")
CASES = (*LEVELS, "0.1", "variable", "false_positive")


def require(test, note):
    if not test:
        raise ValueError(note)
