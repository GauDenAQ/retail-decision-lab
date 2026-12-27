"""Four precommitted blocks, uncertain withdrawal volume and a hard network quota."""

import os

for _thread in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_thread] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
STAGES = (0, 4, 7, 10, 14)
SCENES = ("base", "reversal", "shift")
UNIT = "nghìn đồng / 14 ngày"
