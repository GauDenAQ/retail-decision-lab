"""Constant metadata, separate from the policy and the independent replay."""
from studies.capital.contract import N, NOTICE, UNIT, fingerprint, stamp

VERSION = "RDL-39/1"
NAMES = ("baseline", "reference", "candidate", "scenario_v2", "fixed_10")
CASES = ("base", "shift", "reversal")
RULE = ("Điểm = thu ròng P04 − 2% vốn chừa lúc lập kế hoạch − max(vượt tổng, tổng vượt vùng). "
        "Điểm cao hơn tốt hơn. Chỉ lỗi cứng lúc lập kế hoạch là vi phạm. "
        "Vốn và dòng tiền _k tính theo nghìn đồng, _pct theo %, _count theo lượt. "
        "Chính sách mới bảo vệ cú sốc chung và tối đa một vùng theo mô hình. " + NOTICE)
