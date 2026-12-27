"""Shared serialization only. Labels and units are part of the study contract."""
from hashlib import sha256
import json

import numpy as np

N = 3000
UNIT = "nghìn đồng / 12 tháng"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
NAMES = ("baseline", "reference", "candidate", "tier")
RULE = ("Điểm = thu ròng P04 − 2% vốn chưa phân bổ theo kế hoạch − "
        "max(vượt tổng, tổng vượt từng vùng) sau biến động. Điểm cao hơn tốt hơn. "
        "Chỉ tính vi phạm tại lúc lập kế hoạch. Tiền _k theo nghìn đồng, "
        "_pct theo %, _count theo lượt. " + NOTICE)
VERSION = "RDL-21/1.0/P04-7138090"


def fingerprint(fields: dict) -> str:
    """Hash ordered raw features and fixed protocol version, never hidden outcomes."""
    h = sha256(VERSION.encode())
    for key in ("region", "segment", "income", "spend", "old", "activity", "risk"):
        h.update(key.encode("ascii") + b"\x00")
        h.update(np.asarray(fields[key], dtype="<f8").tobytes())
    return h.hexdigest()


def stamp(payload: dict) -> str:
    return sha256(json.dumps(payload, allow_nan=False, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8")).hexdigest()
