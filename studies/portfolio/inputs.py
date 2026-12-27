"""Synthetic input and scoring streams. Training retains only decision-time fields."""

import hashlib
import json

from retail_lab import DISCLAIMER
from retail_lab.world import make_world
from projects.P08 import model

TRAIN_N = 800
SCORE_N = 1200
SCENARIOS = {"base": 0.60, "shift": 0.90}
NAMES = ("baseline", "reference", "candidate")
UNIT = model.UNIT
EXPLANATION = (
    "So sánh chia đều (sửa L1 khi cần), LP CVaR lịch sử và phân bổ theo nhân tố "
    "có phòng vệ. Điểm bằng lợi nhuận sau phí trừ 0,45 lần CVaR 95%. "
    "Số lần vượt trần ngoài mẫu được báo riêng. " + DISCLAIMER
)


def validate(seed, scenario):
    if type(seed) is not int or seed < 0 or type(scenario) is not str or scenario not in SCENARIOS:
        raise ValueError("expected a nonnegative integer seed and base or shift")


def fingerprint(value):
    payload = json.dumps(
        value,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=lambda arr: arr.tolist(),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def training(seed):
    world, _ = make_world(TRAIN_N, seed)
    data = model.generate(world, {})
    kept = (
        "fund",
        "loss_limit",
        "cell_max",
        "product_max",
        "region_max",
        "min_short",
        "seconds",
        "fee",
        "alpha",
        "penalty",
    )
    data["settings"] = {k: data["settings"][k] for k in kept}
    for key in ("loss", "old", "pre"):
        data[key].flags.writeable = False
    return data


def future(seed, scenario, keys):
    _, truth = make_world(TRAIN_N, seed)
    return model.shocks(truth["rng"], SCORE_N, SCENARIOS[scenario], keys)
