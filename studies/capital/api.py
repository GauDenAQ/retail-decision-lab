"""Public integration point. The only access to latent draws is in scoring and replay."""
from __future__ import annotations

from math import fsum
from pathlib import Path
import sys

import numpy as np
from threadpoolctl import threadpool_limits

from .contract import N, UNIT, NOTICE, RULE, VERSION, fingerprint, stamp
from .policy import Portfolio, HOLD, PENALTY, TOL
from .verify import audit

# The v1.1.0 P04 module imports retail_lab from the uninstalled src tree.
_src = str(Path(__file__).resolve().parents[2] / "src")
sys.path.insert(0, _src)
try:
    from retail_lab.world import make_world
    from projects.P04 import model
finally:
    sys.path.remove(_src)

__all__ = ["run", "audit"]


def fixed(data: dict, reserve: float):
    """Run unmodified P04.solve with proportional tightening on both capital caps."""
    if not 0 <= reserve <= 1:
        raise ValueError("invalid reserve")
    reduced = dict(data, capital_cap=data["capital_cap"] * (1 - reserve),
                   region_cap=data["region_cap"] * (1 - reserve))
    return model.solve(reduced, {"capital_each": 55 * (1 - reserve)})


def plan(data: dict):
    """No seed, scoring scenario, truth, or posterior information in this interface."""
    portfolio = Portfolio(data)
    controls = dict(baseline=model.solve(data, {}), reference=fixed(data, .05),
                    tier=model.baseline(data, {}))
    choices = {name: [r["offer"] for r in d["rows"]] for name, d in controls.items()}
    status = {name: d["status"] for name, d in controls.items()}
    solution = portfolio.solve(choices.values())
    choices["candidate"] = solution.picks
    status["candidate"] = solution.status
    return portfolio, choices, status, solution


def evaluate(data, truth, scenario, portfolio, picks, status) -> dict:
    """Apply the unmodified P04 cash flows. Price the capital shortfall separately."""
    rows = [{"id": data["offers"][j]["id"], "offer": j} for j in picks]
    shock = {"base": 1., "shift": 1.1}[scenario]
    out = model.evaluate(data, {"rows": rows}, truth, {"util_shock": shock})
    forecast = portfolio.score(picks)
    if not np.isfinite(forecast):
        raise ValueError("infeasible decision")
    cap, el, reviews, *regions = portfolio.resources[:, picks].sum(axis=1).tolist()
    realized = [0.] * 4
    for j in picks:
        o = data["offers"][j]
        if o["action"] != "review":
            i = o["id"]
            delta = o["limit"] - data["profiles"][i]["old"]
            u = min(1., o["u"] * truth["demand"][i] * shock)
            realized[o["region"]] += float(.12 * delta * (.31 + .69 * u * o["q"]))
    regional = fsum(max(0., k - data["region_cap"]) for k in realized)
    shortfall = max(regional, float(out["excess_capital"]))
    headroom = max(0., data["capital_cap"] - cap)
    charge = HOLD * headroom
    penalty = PENALTY * shortfall
    values = dict(score=float(out["kpi"] - charge - penalty), violations=0, status=status,
                  net_k=out["kpi"], fee_k=charge, penalty_k=penalty, shortfall_k=shortfall,
                  excess_k=float(out["excess_capital"]), region_excess_k=regional,
                  over_count=int(out["excess_capital"] > TOL),
                  regions_over_count=sum(k > data["region_cap"] + TOL for k in realized),
                  el_excess_k=float(out["excess_loss"]), capital_k=float(out["realized_capital"]),
                  el_k=float(out["realized_loss"]), headroom_k=headroom,
                  reserve_pct=100 * headroom / data["capital_cap"],
                  reviews_count=int(reviews), increases_count=out["increases"],
                  plan_capital_k=cap, plan_el_k=el, plan_region_max_k=max(regions),
                  plan_net_k=fsum(data["offers"][j]["net"] for j in picks),
                  plan_score_k=forecast)
    return values


def _assemble(seed, scenario, world, data, truth, result):
    portfolio, choices, status, solution = result
    metrics = {name: evaluate(data, truth, scenario, portfolio, js, status[name])
               for name, js in choices.items()}
    for kpi in metrics.values():
        kpi["net_delta_k"] = kpi["net_k"] - metrics["baseline"]["net_k"]
    record = dict(seed=seed, scenario=scenario, methods=metrics, unit=UNIT, n=len(data["profiles"]),
                  decisions=choices, input_hash=fingerprint({**world, "old": world["limit"]}),
                  explanation=RULE, disclaimer=NOTICE, version=VERSION,
                  certificate=dict(prices=solution.prices, plan_bound_k=solution.bound))
    record["checksum"] = stamp(record)
    return record


def run(seed: int, scenario: str) -> dict:
    """Run the frozen study on one population. Both situations use identical decisions."""
    if type(seed) is not int or seed < 0 or type(scenario) is not str or scenario not in ("base", "shift"):
        raise ValueError("expected nonnegative integer seed and base or shift")
    with threadpool_limits(limits=1):
        world, truth = make_world(N, seed)
        data = model.generate(world, {})
        result = plan(data)
        return _assemble(seed, scenario, world, data, truth, result)
