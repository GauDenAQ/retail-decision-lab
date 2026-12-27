"""Plan inputs and evaluation-only synthetic states, with explicit data boundaries."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json

import numpy as np

from projects.P02.market import COSTS, FEATURES, SEASON, catalog, features
from src.retail_lab.world import make_world

N = 1_000
UNIT = "nghìn đồng / 12 tháng"
VERSION = "RDL-43.1"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
METHODS = ("baseline", "reference", "candidate", "guard", "worst")
EXPLANATION = (
    "Biểu phí chung giữ nguyên 12 tháng. Phương án mới giảm mức lãi bỏ lỡ lớn nhất "
    "trên sáu trạng thái định trước. Đối chứng chính tối đa lãi danh nghĩa. "
    "Điểm chấm là lãi kỳ vọng tăng thêm so với chỉ có dịch vụ cũ, dùng lẻ và ngừng dùng, "
    "đã trừ phí vận hành. Nhóm giám sát chỉ được tổng hợp sau khi chốt. " + NOTICE
)
WATCH_INCOME = 9_000
BURDEN = 0.005
PRECISION = 6
FIXED = 4*12*13 + 4*13
NUM_MENUS = 12*12*13


@dataclass(frozen=True)
class State:
    mass: tuple[float, float, float]
    beta: tuple[float, float, float]
    usage: float
    demand: float
    balance: float


NOMINAL = State((1.,1.,1.), (1.,1.,1.), 1., 1., 1.)
PLAN = (
    NOMINAL,
    State((1.4,1.,.75), (1.55,1.35,1.2), .9, .9, .8),
    State((1.4,1.,.75), (1.55,1.35,1.2), 1.25, .9, 1.25),
    State((.75,1.,1.4), (.8,.85,.9), 1.3, 1.1, 1.25),
    State((1.,1.,1.), (1.25,1.25,1.25), 1.5, 1., 1.45),
    State((.75,1.,1.4), (.8,.85,.9), .8, 1.1, .8),
)
# These shocks are NOT supplied to the optimizer.
SHOCKS = {
    "base": NOMINAL,
    "shift": State((1.6,1.,.45), (1.9,1.55,1.2), 1.3, .85, 1.3),
    "reversal": State((.45,1.,1.6), (.65,.75,.9), .7, 1.15, .7),
}


@dataclass(frozen=True)
class Future:
    sensitivity: np.ndarray
    demand: np.ndarray
    balance: np.ndarray


def validate(seed, scenario):
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Seed must be an unsigned 64-bit integer.")
    if type(scenario) is not str or scenario not in SHOCKS:
        raise ValueError("Supported scenarios are base, shift and reversal.")


def population(seed):
    world, hidden = make_world(N, seed)
    # Copies by indexing remove the world RNG and every non-P02 column.
    return features(world, {"n": N}), hidden


def reveal(hidden):
    return Future(hidden["sensitivity"], hidden["demand"],
                  np.exp(.18*hidden["rng"].standard_normal(N) - .18**2/2))


def digest(x):
    controls = dict(version=VERSION, states=[asdict(w) for w in PLAN], unit=UNIT,
                    rows=catalog({}), cost=COSTS, season=SEASON, precision=PRECISION,
                    overhead=.85, fixed=FIXED)
    h = hashlib.sha256(json.dumps(controls, sort_keys=True, allow_nan=False).encode())
    for key in FEATURES:
        dtype = "<i8" if key in ("id","segment") else "<f8"
        a = np.asarray(x[key], dtype=dtype)
        h.update(f"{key}:{dtype}:{a.size}:".encode())
        h.update(a.tobytes("C"))
    return h.hexdigest()

