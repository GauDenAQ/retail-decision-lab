"""Finite development harness. No authorization for large or new seeds."""
from pathlib import Path
import os

HERE = Path(__file__).resolve().parent
for _key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
             "BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[_key] = "1"

from research.stream_bound import NOTICE,VERSION,SCALE,require
from projects.P01 import stream

DEV = tuple((n,10000,s) for n in (20000,50000) for s in (17,42,59))
SMALL = tuple((n,b,s) for n,b in ((1000,250),(5000,1000),(10000,1000)) for s in (17,42,59))
SCHEMA = "P01-scale-v1"
