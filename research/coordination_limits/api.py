"""One identical-input comparison. Import lab before loading this module."""

from time import perf_counter

from retail_lab import DISCLAIMER
from retail_lab.integrated import build, coordinate, settle
from retail_lab.world import make_world
from studies.coordination.audit import fingerprint
from studies.coordination.solver import bound_from_prices, solve as old_solve

from .audit import audit
from .solver import solve

__all__ = ("run", "audit")


def snapshot(d):
    fields = ("id", "product", "channel", "region", "raw_net", "expected", "day", "expires")
    common = {k: d[k] for k in ("budget", "capacities", "staff", "consent", "recent")}
    return dict(**common, offers=[[o[k] for k in fields] for o in d["offers"]])


def _card(d, plan, truth):
    actual = settle(d, plan, truth)
    minutes = sum(plan["minutes"])
    return dict(score=actual["simulated_net"], spend=actual["simulated_spend"],
                forecast=plan["net"], reserve=plan["reserve"], expected_cost=plan["expected_cost"],
                contacts=plan["contacts"], calls=plan["channel_load"][0],
                peak_load=plan["peak_load"], minutes=minutes,
                unfilled_capacity=60 * len(d["staff"]) - minutes, conflicts=0, violations=0)


def compare(seed: int, scenario: str, *, reverse=False):
    if (type(seed) is not int or not 0 <= seed < 2**31 or type(scenario) is not str
            or scenario not in ("base", "shift")):
        raise ValueError("Expected a 31-bit integer and base or shift")
    data = build("small", seed, {"staff_pct": 4.0 if scenario == "base" else .4})
    market = snapshot(data)
    input_hash = fingerprint(market)
    old = coordinate(data)
    plans = dict(baseline=old["repaired"], feedback=old["joint"], reference=old[old["preferred"]])
    times, proofs = {}, {}
    for name in (("candidate", "original") if reverse else ("original", "candidate")):
        algorithm = old_solve if name == "original" else solve
        start = perf_counter()
        plans[name], proofs[name] = algorithm(data, plans["reference"], seconds=5.)
        times[name] = perf_counter() - start
    if fingerprint(snapshot(data)) != input_hash:
        raise ValueError("Market changed")
    decisions = {k: [[r["offer"], r["staff"]] for r in plan["rows"]] for k, plan in plans.items()}
    # Only now obtain the common latent draws for settlement.
    _, truth = make_world(data["n"], seed)
    methods = {k: _card(data, p, truth) for k, p in plans.items()}
    for name, upper in (("candidate", proofs["candidate"]["upper"]),
                        ("original", bound_from_prices(data, proofs["original"]))):
        methods[name].update(ceiling=upper, absolute_gap=max(0., upper - methods[name]["forecast"]))
    record = dict(disclaimer=DISCLAIMER, n=data["n"], unit="nghìn đồng / 30 ngày",
                  seed=seed, scenario=scenario, market=market, input_hash=input_hash,
                  explanation="Thu ròng thực hiện là score. Cận và khoảng cách chỉ áp dụng cho dự báo.",
                  methods=methods, decisions=decisions, proofs=proofs,
                  decision_hashes={k: fingerprint([input_hash, k, rows])
                                   for k, rows in decisions.items()})
    return record, times


def run(seed: int, scenario: str) -> dict:
    return compare(seed, scenario)[0]

