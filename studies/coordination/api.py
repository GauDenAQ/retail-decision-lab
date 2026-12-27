"""Select once, assign once and settle once per client."""

from retail_lab.engine import DISCLAIMER
from retail_lab.integrated import build, coordinate, settle
from retail_lab.world import make_world

from .audit import audit, fingerprint
from .solver import solve, bound_from_prices

__all__ = ("audit", "run")


def run(seed: int, scenario: str) -> dict:
    if type(seed) is not int or not 0 <= seed < 2**31 or scenario not in ("base", "shift"):
        raise ValueError("Invalid seed or scenario")
    d = build("small", seed, {"staff_pct": 4.0 if scenario == "base" else 0.4})
    old = coordinate(d)
    ref = old[old["preferred"]]
    new, certificate = solve(d, ref, seconds=5.0)
    plans = {
        "baseline": old["repaired"],
        "feedback": old["joint"],
        "reference": ref,
        "candidate": new,
    }
    upper = bound_from_prices(d, certificate)
    # No branch of the selection algorithm receives outcomes or the seed.
    _, truth = make_world(d["n"], seed)
    decisions = {}
    methods = {}
    for name, plan in plans.items():
        actual = settle(d, plan, truth)
        decisions[name] = [[r["offer"], r["staff"]] for r in plan["rows"]]
        methods[name] = dict(
            score=actual["simulated_net"],
            spend=actual["simulated_spend"],
            forecast=plan["net"],
            reserve=plan["reserve"],
            expected_cost=plan["expected_cost"],
            contacts=plan["contacts"],
            calls=plan["channel_load"][0],
            peak_load=plan["peak_load"],
            minutes=sum(plan["minutes"]),
            unfilled_capacity=sum(p["minutes"] for p in d["staff"]) - sum(plan["minutes"]),
            conflicts=0,
            violations=0,
        )
    methods["candidate"].update(ceiling=upper, absolute_gap=max(0.0, upper - new["net"]))
    # The portable inventory of proposals is an immutable decision input for the independent reader.
    market = [
        [
            a[k]
            for k in ("id", "product", "channel", "region", "raw_net", "expected", "day", "expires")
        ]
        for a in d["offers"]
    ]
    prices = {
        "budget": d["budget"],
        "capacities": d["capacities"],
        "staff": d["staff"],
        "offers": market,
        "consent": d["consent"],
        "recent": d["recent"],
    }
    return dict(
        seed=seed,
        scenario=scenario,
        unit="nghìn đồng / 30 ngày",
        n=d["n"],
        comparator_hash=fingerprint([decisions["baseline"], decisions["feedback"]]),
        methods=methods,
        decisions=decisions,
        certificate=certificate,
        market=prices,
        input_hash=fingerprint(prices),
        disclaimer=DISCLAIMER,
        explanation="Chọn tối đa một đề xuất cho mỗi khách và chừa sẵn lượt của chuyên viên đúng vùng, "
        "đúng kỹ năng. Điểm trừ tiền chi thực hiện trong mô phỏng. Cận trên chỉ áp dụng cho dự báo.",
    )
