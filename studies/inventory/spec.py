"""Wire format and frozen, synthetic P13 environment. No policy imports."""

import hashlib
import json

from projects.P13 import model
from src.retail_lab import DISCLAIMER
from src.retail_lab.world import make_world

N = 180
DAYS = 14
CONFIG = dict(n=N, profile="standard", visits_pct=24, trip_cost=25, holding=1, penalty=12)
LEVELS = {"base": 100, "shift": 60}
METHODS = ("baseline", "reference", "candidate")
UNIT = "nghìn đồng / 14 ngày"
EXPLANATION = (
    "Điểm bằng âm tổng phí chuyến, giữ tồn, thiếu cầu và hụt mục tiêu cuối kỳ. "
    "Lịch dự báo gốc và lịch cộng hai bó đối chiếu với lịch chọn theo chi phí "
    "trên 128 đường cầu học từ lịch sử. Mọi lịch được khóa trước khi chấm."
)


def check_request(seed: int, scenario: str) -> None:
    if type(seed) is not int or not 0 <= seed < 2**63:
        raise ValueError("Expected a nonnegative 63-bit integer seed")
    if type(scenario) is not str or scenario not in LEVELS:
        raise ValueError("Expected base or shift")


def instance(seed: int) -> tuple[dict, dict]:
    world, truth = make_world(N, seed)
    return model.generate(world, CONFIG), truth


def digest(value, *, ordered=False) -> str:
    # P13 inputs consist entirely of ASCII strings, integers and arrays.
    # Preserve their JSON key order to match the v1.1.0 persisted data hash.
    raw = json.dumps(value, separators=(",", ":"), allow_nan=False, sort_keys=not ordered)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def metadata(seed: int, scenario: str, data: dict) -> dict:
    return dict(seed=seed, scenario=scenario, n=N, unit=UNIT, disclaimer=DISCLAIMER,
                input_hash=digest(data, ordered=True), explanation=EXPLANATION)
