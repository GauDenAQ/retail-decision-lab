"""RDL-65. Synthetic merchant accounts. All money in thousand VND."""

import os

# Keep numerical libraries single-threaded when launched through python -m.
for _thread_var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_thread_var] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "nghìn đồng / danh mục 320 hộ / 90 ngày"
N = 320
BUDGET = 192
UNIT_K = 15
SCENES = ("stable", "cycling", "switch")
METHODS = ("none", "uniform", "gross", "bank", "reference", "covered", "candidate", "greedy")
OPTIONS = ((0, 0), (1, 15), (1, 30), (1, 45), (2, 15), (2, 30), (2, 45))
COST = (0, 1, 2, 3, 2, 4, 6)
