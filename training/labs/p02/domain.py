"""Versioned synthetic groups. Only information available at menu-design time."""
from __future__ import annotations

import hashlib
import json
from random import Random

DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
MAX_SEED = 2**31 - 1
KEEP = "KEEP"
SCENARIOS = ("base", "stress")


def canonical(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def make_case(seed: int) -> dict:
    if type(seed) is not int or not 0 <= seed <= MAX_SEED:
        raise ValueError("Seed phải là số nguyên từ 0 đến 2147483647.")
    rng = Random(seed)
    # Three successive, completed 30-day windows. No future balances.
    # id, count, history, incumbent utility (or None), single, utilities A/B/C,
    # usage margins A/B/C, fee sensitivity, reward utilization, eligible.
    rows = [
        ("A", 42, [10000, 15000, 5000], 29, 11, [35, 46, 47], [14, 24, 32], 100, 40, True),
        ("B", 70, [9999, 10000, 10000], None, 3, [27, 27, 30], [11, 19, 23], 100, 50, True),
        ("C", 54, [2000, 2300, 1800], None, -5, [30, 65, 72], [9, 25, 29], 70, 30, True),
        ("D", 35, [20000, 30000, 10000], 41, 12, [28, 61, 75], [23, 28, 53], 100, 65, True),
        ("E", 40, [31000, 32000, 33000], 18, 4, [26, 39, 86], [16, 30, 45], 80, 50, True),
        ("F", 45, [6150, 3850, 2000], 22, 13, [50, 76, 109], [18, 34, 47], 75, 45, True),
        ("G", 28, [70000, 72000, 77000], None, 19, [38, 57, 83], [11, 24, 50], 110, 75, True),
        ("H", 26, [500, 600, 800], None, 0, [5, 10, 12], [7, 11, 19], 115, 60, True),
        ("I", 18, [8000, 9000, 8500], None, 5, [90, 110, 150], [23, 45, 80], 60, 40, False),
        ("J", 65, [13000, 15000, 17000], None, 18, [31, 70, 90], [15, 34, 50], 85, 40, True),
        ("K", 58, [2800, 3000, 3600], None, 7, [35, 53, 98], [10, 16, 33], 95, 55, True),
        ("L", 24, [55000, 55000, 48000], 60, 0, [28, 45, 60], [8, 18, 46], 100, 60, True),
    ]
    groups = []
    for label, count, history, old, single, utility, usage, weight, redeem, eligible in rows:
        count += rng.randint(-6, 6)
        if label not in "ABHIL":
            utility = [x + rng.randint(-5, 5) for x in utility]
            redeem += rng.randint(-8, 8)
        groups.append(dict(group=label, count=count, balance_30d_k=history,
                           old_net_k=old, single_net_k=single, value_k=utility,
                           usage_k=usage, weight_pct=weight, redeem_pct=redeem, eligible=eligible))
    variants = []
    for tier, op, perk, overhead, versions in (
        ("A", 4, 8, 100, [(18, 10000), (28, 10000), (28, 24000)]),
        ("B", 8, 18, 180, [(32, 20000), (46, 32000), (54, 32000)]),
        ("C", 12, 30, 310, [(50, 36000), (68, 52000), (76, 72000)]),
    ):
        for v, (fee, limit) in enumerate(versions, 1):
            variants.append(dict(code=tier + str(v), fee_k=fee, threshold_k=limit,
                                 service_k=op, reward_k=perk, fixed_k=overhead))
    settings = dict(
        base=dict(weight_add=0, usage_pct=100, redemption_add=0, contact_k=3),
        stress=dict(weight_add=30, usage_pct=70, redemption_add=30, contact_k=5),
    )
    case = dict(disclaimer=DISCLAIMER, schema="rdl.p02.v1", seed=seed, months=12,
                records_days=30, groups=groups, packages=variants,
                outside={"OLD": [30, 6], "SINGLE": [9, 3], "OUT": [0, 0]},
                scenarios=settings, budget_d=78_000_000)
    case["case_id"] = hashlib.sha256(canonical(case)).hexdigest()
    return case


def checked_case(raw: dict) -> dict:
    if type(raw) is not dict or raw.get("schema") != "rdl.p02.v1":
        raise ValueError("Không nhận ra phiên bản đề P02.")
    expected = make_case(raw.get("seed"))
    if canonical(raw) != canonical(expected):
        raise ValueError("Đề đã thay đổi. Hãy tạo lại từ seed gốc.")
    return expected


def submission(case: dict, base=None, robust=None) -> dict:
    return dict(disclaimer=DISCLAIMER, case_id=case["case_id"], base=base, robust=robust)
