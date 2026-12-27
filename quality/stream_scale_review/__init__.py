"""RDL-139: read-only review of public development cases."""
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS",
            "NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[key]="1"

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SRC=ROOT/"research"/"stream_scale"
DEV=[(s,n,10000) for n in (20000,50000) for s in (17,42,59)]
MANIFEST="f05944bac78b4fc4c1c88712ecf51c9ea8c3c3920707a8a3c868702cd02c69b6"
PLAN="82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373"
from quality.stream_bound_review import NOTICE, need, cap, S, D, ceil_div
