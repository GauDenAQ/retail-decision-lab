"""RDL-106. A synthetic, fixed-size simulation, with no operational endpoints."""
import os

for _backend in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                 "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[_backend] = "1"

VERSION = "RDL106/v1"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
N, SIZE, CAL, AUX = 3000, 1000, 1024, 2048
C, R, EL, REVIEWS, EPS = 165000., 51150., 15000., 60, 1e-7
FAMILIES = ("scalar", "conditional")
LEVELS = ("02", "03", "04", "05")
HISTORY = ("baseline", "reference", "candidate", "scenario_v2", "fixed_10")
ARMS = (*HISTORY, "saturation", "keep", *FAMILIES,
        *(f"{family}_{level}" for family in FAMILIES for level in LEVELS[:-1]))
SCENES = ("base", "shift", "reversal")
STREAMS = dict(public=[0], score=[2], calibration=[106, 1], event=[106, 2], diagnostic=[106, 3])


def require(condition, why):
    if not condition:
        raise ValueError(why)
