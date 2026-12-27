"""Read-only independent review of a sealed P07 appointment trial."""
import os

for _key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_key] = "1"

from quality.shift_review import NOTICE, UNIT, digest, encode, identical, require

N = 1024
REF = "reference"
ORDER = (REF, "candidate", "p07", "baseline")
TERMS = {"R30": (30, 14000), "candidate": (30, 14000),
         "R0": (30, 0), "R60": (60, 14000)}
