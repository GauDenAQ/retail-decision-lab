"""Independent synthetic P07 review."""
import hashlib
import json
import os
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "đồng mô phỏng / ca"
DEV = tuple(range(19701, 19731))
METHODS = ("baseline", "p07", "reference", "candidate")
SCENES = ("base", "absence", "slowdown", "cluster")
DRAWS = ((-5, 1), (0, 3), (5, 1))
HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "research" / "shift_assignment"


def encode(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identical(a, b, where):
    require(encode(a) == encode(b), where)
