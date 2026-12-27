"""RDL-132. Offline reviewer, independent of the candidate allocator and checker."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AUTHOR = ROOT / "research" / "stream_bound"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
S = 10**6
# Store values as integer multiples of 2^-100 VND. Reject non-representable values.
D = 1 << 100


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def cap(t):
    return (3*t//50, 3*t//20, 11*t//50, 2500*t)


def ceil_div(x,y):
    return -(-x//y)
