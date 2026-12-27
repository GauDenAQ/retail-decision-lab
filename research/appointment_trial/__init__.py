"""Pre-committed P07 simulation. No network, no user data, no release operations."""

import os

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
COUNT = 1024
SCHEMA = "p07-appointments/2"
METHODS = ("reference", "candidate", "p07", "baseline")
POLICIES = {"R30": (30, 14000), "candidate": (30, 14000), "R0": (30, 0), "R60": (60, 14000)}
