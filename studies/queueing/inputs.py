"""Adapter to the synthetic P09 stream. No policy receives this module's seed or truth."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# P09 imports retail_lab from the project's src layout. Keep direct -m usage local.
_src = str(Path(__file__).resolve().parents[2] / "src")
_added = _src not in sys.path
if _added:
    sys.path.insert(0, _src)
try:
    from retail_lab.world import make_world
    from projects.P09 import model
finally:
    if _added:
        sys.path.remove(_src)

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "hồ sơ đúng hạn/ngày"
EXPLANATION = (
    "Tối đa số hồ sơ hoàn tất cả lần sửa trước hoặc đúng hạn. "
    "Tồn tính là trễ. Phút 30 chỉ dùng lượng đến trước mốc này để chuyển ca. "
    "Ưu tiên việc chờ cộng dồn từ 90 phút, sau đó việc còn kịp hạn. "
    "Chuyển ca cần thỏa thuận trước. " + NOTICE
)
N = 750


def fingerprint(value: object) -> str:
    wire = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(wire.encode("utf-8")).hexdigest()


def day(seed: int, scenario: str) -> tuple[dict, tuple[bool, ...], str]:
    if type(seed) is not int or seed < 0:
        raise ValueError("Expected a nonnegative integer seed")
    if type(scenario) is not str or scenario not in ("base", "shift"):
        raise ValueError("Expected base or shift")
    world, hidden = make_world(N, seed)
    data = model.generate(world, {"peak_shift": 0 if scenario == "base" else -2})
    repeat = tuple(bool(u < data["rework_pct"] / 100) for u in hidden["u"])
    return data, repeat, fingerprint([data, repeat])
