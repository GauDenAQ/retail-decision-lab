"""Separate P13 service-level study. Local synthetic data only."""

import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
FIXED = ("periodic", "baseline", "reference")
OPTIONS = {"premium": (30, 0.), "shield": (72, 0.), "reserve": (30, .75)}
ADAPTIVE = ("simple", "candidate", "state", *OPTIONS)
METHODS = (*FIXED, *ADAPTIVE)
SCENES = ("shift", "base", "reversal")
STAGES = (0, 4, 7, 10, 14)
REVISION_K = 100
TARGET = 98
COHORT = "891e4c696d01857785b0748d78b084adf9db94adc0b726c069ad690a9456686f"
