"""Strict, local-only publication format for the completed P04 experiment."""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import os
import re

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
VERSION = "RDL106/v1"
DELIVERY = "RDL176/v1"
SIZE = 1000
C, R, EPS = 165_000., 51_150., 1e-7
FAMILIES = ("scalar", "conditional")
LEVELS = ("02", "03", "04", "05")
ARMS = ("baseline", "reference", "candidate", "scenario_v2", "fixed_10", "saturation", "keep",
        *FAMILIES, *(f"{f}_{v}" for f in FAMILIES for v in LEVELS[:-1]))
WORLDS = ("base", "shift", "reversal")


class InvalidDelivery(ValueError):
    """Only fixed diagnostics supplied by the checker may be shown at the CLI."""


def need(ok, label):
    if not ok:
        raise InvalidDelivery(label)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def line(value):
    return canonical(value) + b"\n"


def parse(raw):
    value = json.loads(raw.decode("utf-8"))
    need(line(value) == raw, "JSON phải chuẩn UTF-8, khóa duy nhất và đúng một LF")
    return value


def valid_hash(value):
    return type(value) is str and bool(re.fullmatch("[a-f0-9]{64}", value))


@dataclass(frozen=True)
class Pins:
    plan_sha256: str
    lock_sha256: str
    tail_sha256: str
    summary_sha256: str

    def __post_init__(self):
        need(all(valid_hash(x) for x in asdict(self).values()), "Cần đủ bốn dấu SHA-256 chuẩn")


def filename(i):
    return f"records/{i:04d}.json.gz"
