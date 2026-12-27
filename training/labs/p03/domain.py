"""Versioned synthetic cases. No answer, score or hidden inputs are stored."""

import hashlib
import json
from random import Random

DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
MAX_SEED = 2**31 - 1
KEEP = "KEEP"
MONTHS = (3, 6, 12)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def make_case(seed: int) -> dict:
    if type(seed) is not int or not 0 <= seed <= MAX_SEED:
        raise ValueError("Seed phải là số nguyên từ 0 đến 2147483647.")
    rng = Random(seed)
    groups = []
    dates = ("2024-01-31", "2023-11-30", "2024-02-29",
             "2024-08-31", "2025-01-31", "2024-12-15")
    for name, start in zip("ABCDEF", dates):
        if name == "A":
            amount, other, internal, p0 = 100_000, 5_000, 20, 50
            gains = [(15, 23), (12, 20), (9, 16)]
        else:
            amount = rng.randrange(8, 23) * 10_000
            other = rng.choice([0, 2_000, 7_000, 25_000, 60_000])
            internal = rng.choice([10, 20, 35, 55, 80])
            p0 = 100 if name == "F" else rng.randint(25, 82)
            gains = []
            for _ in MONTHS:
                first = rng.randint(4, 21)
                gains.append((first, first + rng.randint(2, 13)))
        offers = [
            dict(code=f"{months}M+{bp}", months=months, bonus_bp=bp,
                 p1_pct=min(100, p0 + gain))
            for months, lifts in zip(MONTHS, gains)
            for bp, gain in zip((10, 25), lifts)
        ]
        groups.append(dict(group=name, start=start, principal_k=amount, other_k=other,
                           internal_pct=internal, p0_pct=p0, offers=offers))
    total = sum(g["principal_k"] for g in groups)
    terms = [dict(months=m, replacement_bp=r, base_bp=b, cap_k=total * cap // 100)
             for m, r, b, cap in [(3, 600, 400, 35), (6, 670, 455, 42), (12, 735, 500, 32)]]
    case = dict(disclaimer=DISCLAIMER, schema="rdl.p03.v1", seed=seed, basis=365,
                unit="nghìn đồng", budget_k=total * rng.randint(3, 5) // 10_000,
                terms=terms, groups=groups)
    case["case_id"] = hashlib.sha256(canonical(case)).hexdigest()
    return case


def checked_case(raw: dict) -> dict:
    if type(raw) is not dict or raw.get("schema") != "rdl.p03.v1":
        raise ValueError("Không nhận ra phiên bản đề P03.")
    expected = make_case(raw.get("seed"))
    # Comparing the encoded representation also distinguishes booleans from integers.
    if canonical(raw) != canonical(expected):
        raise ValueError("Đề sai hoặc đã thay đổi. Hãy tạo lại đề từ seed ban đầu.")
    return expected


def submission(case: dict, choices=None) -> dict:
    return dict(disclaimer=DISCLAIMER, case_id=case["case_id"], decisions=[
        dict(group=g["group"], choice=None if choices is None else choices[g["group"]])
        for g in case["groups"]
    ])
