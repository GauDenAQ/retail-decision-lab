"""Development-only P13 study of changing the opening service calendar."""

import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("base", "reversal", "shift")
EPOCHS = (0, 4, 7, 10, 14)
OPENINGS = ("locked", "full", "joint", "block", "menu")
