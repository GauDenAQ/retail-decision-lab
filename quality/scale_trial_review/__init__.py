"""Independent RDL-146 reader. No allocation engine imports on the audit path."""
import os
import sys
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS",
             "VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SRC=ROOT/"research"/"scale_trial"
sys.path.insert(0,str(ROOT/"src"))
NOTICE="Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
DEV=(17,42,59)
STAGES=("100k","1m","10m")
ZERO="0"*64
S=10**6
P01="257bcb90a29ee625648f76ef0ca69aca11032b94abbf869afd21d7179932c65f"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def cap(t):
    return [3*t//50,3*t//20,11*t//50,2500*t]
