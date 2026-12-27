"""P01 scale trial. All production commands require a separately registered plan."""
import os
import time
from pathlib import Path

START = time.perf_counter()

for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
from research.stream_scale import NOTICE,VERSION,SCALE,require,stream
from research.stream_scale.journal import canonical,digest,same,store,ZERO
