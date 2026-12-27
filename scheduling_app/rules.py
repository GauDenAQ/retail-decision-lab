"""Strict synthetic recipes and pure-integer reconstruction of operational events."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

from dispatch import audit

DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
VERSION = "dispatch-case-1"
UNIT = "đồng dự báo trong 30 ngày"
SEED_START = 13601
SEED_END = 13699
SIZES = {"smoke": (80, 4), "small": (1000, 8)}
# budget share, missing workers, fraction of blocked customers in percent
SCENARIOS = {
    "initial": (100, 0, 0),
    "exchange": (100, 0, 0),
    "steady": (100, 0, 0),
    "absence": (100, 1, 0),
    "withdrawals": (100, 0, 10),
    "contraction": (75, 0, 0),
    "combined": (80, 1, 6),
}
NAMES = {
    "initial": "Lập lịch lần đầu",
    "exchange": "Bài tập đổi một đề xuất lấy hai",
    "steady": "Giữ điều kiện, có lịch cũ",
    "absence": "Vắng một người",
    "withdrawals": "Chặn một số mã khách",
    "contraction": "Thu hẹp quỹ",
    "combined": "Nhiều biến động",
}
METHODS = ("v0", "v3", "screen")
TITLES = {"v0": "v0", "v3": "v3", "screen": "Kiểm giá rồi tìm từ v0"}


class BadConfig(ValueError):
    """Unsupported synthetic recipe."""


class InvalidReport(ValueError):
    """Missing, contradictory, malformed or unverifiable evidence."""


class Unavailable(RuntimeError):
    """A required generator or planner failed."""


def need(ok, msg="Hồ sơ không khớp dữ liệu hoặc chứng cứ."):
    if not ok:
        raise InvalidReport(msg)


def encode(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=False,
                      sort_keys=True, allow_nan=False).encode("utf-8")


def fingerprint(x):
    return sha256(encode(x)).hexdigest()


def require_json(x, depth=0):
    need(depth <= 96, "Cấu trúc hồ sơ quá sâu.")
    if type(x) is dict:
        for key, item in x.items():
            need(type(key) is str)
            require_json(item, depth + 1)
    elif type(x) is list:
        for item in x:
            require_json(item, depth + 1)
    else:
        need(type(x) in (str, bool, int, type(None)), "Chỉ nhận JSON với số nguyên.")


def config(seed, profile, scenario, budget_pct, capacity_pct, seconds):
    def integer(v, a, b):
        return type(v) is int and a <= v <= b

    if not integer(seed, SEED_START, SEED_END):
        raise BadConfig(f"Hạt phải là số nguyên từ {SEED_START} đến {SEED_END}.")
    if type(profile) is not str or profile not in SIZES:
        raise BadConfig("Chọn quy mô smoke hoặc small.")
    if type(scenario) is not str or scenario not in SCENARIOS:
        raise BadConfig("Tên kịch bản không hợp lệ.")
    if budget_pct is None:
        budget_pct = SCENARIOS[scenario][0]
    if not integer(budget_pct, 0, 100) or not integer(capacity_pct, 0, 100):
        raise BadConfig("Tỷ lệ quỹ và lượt kênh phải là số nguyên từ 0 đến 100.")
    if not integer(seconds, 0, 30):
        raise BadConfig("Mốc tìm kiếm phải là số nguyên từ 0 đến 30 giây.")
    return dict(seed=seed, profile=profile, scenario=scenario, budget_pct=budget_pct,
                capacity_pct=capacity_pct, seconds=seconds)


def priority(tag, n, seed):
    return sorted(range(n), key=lambda i: sha256(f"redispatch/{tag}/{seed}/{i}".encode("ascii")).digest())


def exchange(c):
    """Explicit adversarial teaching case. No hidden outcome or contact data."""
    n, people = SIZES[c["profile"]]
    unit = 1_000_000 + (c["seed"] - SEED_START) * 1000
    costs = [(52, 5_200_000)] + [(51, 5_100_000 - i) for i in range(1, n - 2)]
    costs.append((50, 4_975_000))
    offers = [dict(client=i, product=0, channel=1, region=0, reserve=k * unit, gain=g, minutes=0)
              for i, (k, g) in enumerate(costs)]
    offers.append(dict(client=n - 1, product=0, channel=0, region=0, reserve=0, gain=1, minutes=12))
    return dict(n=n, capacity=[1, n - 1, 0], budget=101 * unit, offers=offers, prior=[], blocked=[],
                staff=[dict(region=int(i > 0), skills=[0], minutes=60) for i in range(people)],
                penalties=[600, 200, 50])


def exchange_value(c, p):
    """At most two offers fit. Only the cheapest and second-cheapest can fit together."""
    unit = 1_000_000 + (c["seed"] - SEED_START) * 1000
    quota = p["capacity"][1]
    cash = p["budget"] // unit
    return int(p["capacity"][0] > 0) + max(
        value for k, spend, value in ((0, 0, 0), (1, 50, 4_975_000), (1, 51, 5_099_999),
                                      (1, 52, 5_200_000), (2, 101, 10_074_999))
        if quota >= k and cash >= spend
    )


def reconstruct(c, source, original):
    """No random generator, planner, solver or outcome source is used."""
    audit.validate(source)
    n, workers = SIZES[c["profile"]]
    need(source["n"] == n and len(source["staff"]) == workers and not source["blocked"]
         and not source["prior"] and source["penalties"] == [600, 200, 50], "Sai đề ban đầu.")
    if c["scenario"] == "exchange":
        need(encode(source) == encode(exchange(c)), "Sai cấu trúc ca đổi đề xuất.")
    else:
        need(source["budget"] == n * 1650 and source["capacity"] == [n*k//100 for k in (10, 15, 17)]
             and all(s["minutes"] == 60 for s in source["staff"]), "Sai hạn mức ban đầu.")
    if c["scenario"] in ("initial", "exchange"):
        need(original is None, "Lập lịch lần đầu phải có lịch cũ trống.")
    else:
        audit.audit(source, original)
    _, drop, withdraw = SCENARIOS[c["scenario"]]
    p = deepcopy(source)
    p["prior"] = deepcopy(original["rows"]) if original is not None else []
    p["budget"] = source["budget"] * c["budget_pct"] // 100
    p["capacity"] = [v * c["capacity_pct"] // 100 for v in source["capacity"]]
    p["blocked"] = sorted(priority("withdraw", n, c["seed"])[:n * withdraw // 100])
    missing = sorted(priority("staff", workers, c["seed"])[:drop])
    for w in missing:
        p["staff"][w]["minutes"] = 0
    audit.validate(p)
    context = dict(n=n, staff=workers, offers=len(p["offers"]), absent=missing, blocked=len(p["blocked"]),
                   base_budget=source["budget"], budget=p["budget"], base_capacity=source["capacity"],
                   capacity=p["capacity"], prior_contacts=len(p["prior"]),
                   prior_score=original["score"] if original is not None else None)
    return p, context
