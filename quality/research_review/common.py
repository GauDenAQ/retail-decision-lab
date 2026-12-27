from hashlib import sha256
from pathlib import Path
from math import isfinite
import json

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ROOT = Path(__file__).resolve().parents[2]
LIMITS = ROOT / "research/coordination_limits"
MENU = ROOT / "research/menu_option"
EXCEPTION = 313893907


def need(condition, label):
    if not condition:
        raise ValueError(label)


def same(got, expected, field, tol=1e-7):
    if isinstance(expected, dict):
        for k, v in expected.items():
            same(got[k], v, f"{field}/{k}", tol)
    elif isinstance(expected, (list, tuple)):
        for i, (u, v) in enumerate(zip(got, expected, strict=True)):
            same(u, v, f"{field}/{i}", tol)
    elif isinstance(expected, float):
        need(
            type(got) in (float, int) and isfinite(got) and abs(got - expected) <= tol,
            f"{field} {got} vs {expected}",
        )
    else:
        need(type(got) is type(expected) and got == expected, field)


def digest(obj):
    canonical = json.dumps(
        obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False
    )
    return sha256(canonical.encode("utf8")).hexdigest()


def pairs():
    return [
        json.loads(line) for line in (LIMITS / "development/pairs.jsonl").read_bytes().splitlines()
    ]
