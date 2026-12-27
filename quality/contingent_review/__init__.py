"""Replay the public P13 development panel, excluding all other seeds."""
import hashlib
import json
import os
from pathlib import Path

for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_key] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "research" / "contingent_refill"
TIMES = (0, 4, 7, 10, 14)
PATHS = ("base", "reversal", "shift")
CONTROL = ("reference", "premium", "shield", "reserve") + tuple(
    f"{k}-{p}-150" for p in (72, 180) for k in ("locked", "full", "joint", "block", "menu"))
FACTOR = {f"p180-w75-c{c}-s{s}": (180, 75, c, s) for c in range(2) for s in range(2)}
NEW = dict(FACTOR, **{f"p{p}-w{w}-c1-s1": (p, w, 1, 1)
                      for p, w in ((72, 50), (180, 25), (180, 50), (360, 50), (600, 70))})
FOCUS = "p180-w75-c1-s1"
COMPARE = "p180-w75-c0-s0"


def require(ok, context):
    if not ok:
        raise ValueError(context)


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("ascii")).hexdigest()
