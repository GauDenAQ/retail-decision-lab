"""Public JSON API for RDL-23."""

from copy import deepcopy

from projects.P13 import model

from .audit import audit
from .policy import plan
from .spec import CONFIG, LEVELS, check_request, digest, instance, metadata

__all__ = ["run", "audit"]


def _score(data: dict, truth: dict, rows: list[dict], level: int) -> dict:
    # Every replay starts with the very same hidden generator state.
    decision = {"rows": rows}
    actual = model.evaluate(data, decision, deepcopy(truth), {**CONFIG, "stress_pct": level})
    forecast = model.replay(data, decision, data["forecast"])["kpi"]
    return dict(
        score=float(actual["kpi"]), violations=0, status="FEASIBLE",
        decision_hash=digest(rows), forecast_score_k=forecast,
        **{k: actual[k] for k in (
            "trips", "empty_trips", "transport_k", "holding_k", "shortage_cost_k",
            "terminal_cost_k", "terminal_shortfall_bundles", "demand_bundles",
            "delivered_bundles", "final_bundles", "shortage_bundles", "machine_days_short",
            "idle_bundle_days", "fill_rate",
        )},
    )


def run(seed: int, scenario: str) -> dict:
    check_request(seed, scenario)
    data, truth = instance(seed)
    header = metadata(seed, scenario, data)
    decisions = plan(data)
    if header["input_hash"] != digest(data, ordered=True):
        raise ArithmeticError("Planning modified its inputs")
    methods = {key: _score(data, truth, rows, LEVELS[scenario])
               for key, rows in decisions.items()}
    return dict(**header, decisions=decisions, methods=methods)
