"""Frozen P10 population, historical randomization and future scoring experiment."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

import numpy as np

from projects.P10.learning import design, potential, randomized_history
from retail_lab.world import make_world

N = 5000
TRIAL_N = 7200
FUND = N * 65 // 100
COST = 5
UNIT = "nghìn đồng/90 ngày"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
EXPLANATION = (
    "Giữ nguyên lịch sử, hồ sơ và danh sách hỗ trợ giữa hai kịch bản. "
    "Điểm là lãi kỳ vọng sau phí so với không hỗ trợ theo xác suất mô phỏng, "
    "tách khỏi lãi dự báo và ước lượng từ thử nghiệm ngẫu nhiên. " + NOTICE
)
METHODS = ("baseline", "reference", "candidate")


@dataclass(frozen=True)
class Observed:
    """Only decision-time inputs. Identity orders ties, never enters a regression."""

    profiles: dict
    history: dict

    def digest(self) -> str:
        h = hashlib.sha256()
        h.update(b"RDL25:P10;90days;arm:0,1,7;recent<2;level<=.65;drop>=.08")
        h.update(f";fund:{FUND};cost:{COST};margin:70+min(200,spend*.009)".encode())
        for tables in (self.profiles, self.history):
            for key, column in sorted(tables.items()):
                # Fix byte order and data type, including platform-dependent integer widths.
                dtype = {"b": "u1", "i": "<i8", "u": "<u8", "f": "<f8"}[column.dtype.kind]
                h.update(json.dumps([key, dtype, column.shape]).encode())
                h.update(column.astype(dtype, copy=False).tobytes("C"))
        return h.hexdigest()


@dataclass(frozen=True)
class Future:
    """A complete simulation, plus one observed response per randomized identity."""

    probabilities: np.ndarray
    uniforms: np.ndarray
    assignment: np.ndarray
    response: np.ndarray


def validate_input(seed: int, scenario: str) -> None:
    if type(seed) is not int or seed < 0 or seed >= 2**64:
        raise ValueError("Expected a nonnegative 64-bit seed")
    if type(scenario) is not str or scenario not in ("base", "shift"):
        raise ValueError("Expected 'base' or 'shift'")


def generate(seed: int) -> tuple[Observed, dict]:
    """Same draw order and inputs as projects.P10.model.generate, without any fitting."""
    world, hidden = make_world(N, seed)
    profiles = {
        k: world[k]
        for k in ("id", "activity", "digital", "recent", "consent", "segment", "spend", "region")
    }
    previous = np.clip(world["activity"] + world["rng"].normal(0.16, 0.19, N), 0, 1)
    profiles["previous"] = previous
    history = randomized_history(world["rng"], TRIAL_N, 1.0)
    return Observed(profiles, history), hidden


def features(p: dict) -> np.ndarray:
    return design(
        p["activity"], p["digital"], p["previous"] - p["activity"], p["recent"], p["segment"]
    )


def eligible(p: dict) -> np.ndarray:
    return (
        p["consent"]
        & (p["recent"] < 2)
        & (p["activity"] <= 0.65)
        & (p["previous"] - p["activity"] >= 0.08)
    )


def gains(p: dict) -> np.ndarray:
    return 70 + np.minimum(200, p["spend"] * 0.009)


def reveal(p: dict, hidden: dict, scenario: str) -> Future:
    """Only the scorer accesses hidden demand, the regime and the evaluation RNG."""
    shock = {"base": 0.0, "shift": -0.8}[scenario]
    probs = potential(features(p), 1.0, demand=hidden["demand"], shock=shock)
    # P10 uses the same randomization stream in evaluation, independent of fitting.
    n = len(p["id"])
    a = hidden["rng"].integers(0, 3, n)
    y = hidden["rng"].random(n) < probs[np.arange(n), a]
    return Future(probs, hidden["u"], a, y)
