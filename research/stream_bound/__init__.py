"""Development-only P01 block certificates."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT/"src") not in sys.path:
    sys.path.insert(0,str(ROOT/"src"))

for _var in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","BLIS_NUM_THREADS",
             "NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[_var] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCHEMA = "P01-bound-v1"
SCALE = 10**6
UNIT = SCALE*1000
VERSION = "257bcb90a29ee625648f76ef0ca69aca11032b94abbf869afd21d7179932c65f"
SEEDS = (17,42,59)
CASES = ((1000,250),(5000,1000),(10000,1000))
KEYS = tuple((s,n,b) for n,b in CASES for s in SEEDS)
SCHEDULES = ("v0","pooled","free")
PRICES = ("v0","shared","nested")


def require(cond, why):
    if not cond:
        raise ValueError(why)


def config(seed,n,block):
    require(all(type(x) is int for x in (seed,n,block)) and (seed,n,block) in KEYS,
            "development configurations only")


def limits(end):
    return [end*6//100,end*15//100,end*22//100,2500*end]
