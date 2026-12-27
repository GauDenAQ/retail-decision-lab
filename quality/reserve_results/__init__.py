"""Read-only independent checks of the one released P04 panel."""
from pathlib import Path

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ROOT = Path(__file__).resolve().parents[2] / "reports" / "reserve" / "evidence"
N = 1000
ARMS = ("baseline", "reference", "candidate", "scenario_v2", "fixed_10",
        "saturation", "keep", "scalar", "conditional", "scalar_02", "scalar_03",
        "scalar_04", "conditional_02", "conditional_03", "conditional_04")
PRIMARY = ("scalar", "conditional")
SCENES = ("base", "shift", "reversal")
TIE = 1e-8


def require(ok, message):
    if not ok:
        raise ValueError(message)
