"""Evaluation environment. Hidden requests never enter a policy call."""

import numpy as np

from projects.P13 import model

from .policy import Window, revise
from .spec import DAYS, ADAPTIVE, METHODS, STAGES, digest


def commit(data, locked):
    """Bind each policy to its complete day-zero plan before drawing any requests."""
    fingerprint = digest(data, ordered=True)
    result = {}
    for kind in METHODS:
        source = "baseline" if kind == "baseline" else "reference"
        rows = [[r["id"], r["day"], r["target"]] for r in locked[source]]
        result[kind] = digest(["P13/opening/v1", fingerprint, kind, source, rows])
    return result


def future(data: dict, rng, first_pct: int, second_pct: int | None = None) -> np.ndarray:
    """P13 innovations. Redraw only week two for the reversal experiment."""
    past = np.array(data["history"])
    means = []
    for h in (past, past[:, -7:]):
        means.append(np.maximum(h, 0).sum(axis=1) / np.maximum(1, (h >= 0).sum(axis=1)))
    n = len(past)
    day = rng.lognormal(-0.5 * 0.19**2, 0.19, size=(1, DAYS))
    machine = rng.lognormal(-0.5 * 0.14**2, 0.14, size=(n, 1))
    season = model._season(np.arange(DAYS))
    rate = (0.75 * means[0] + 0.25 * means[1])[:, None] * (season / season.mean()) * day * machine
    result = rng.poisson(rate * first_pct / 100)
    if second_pct is not None:
        result[:, 7:] = rng.poisson(rate[:, 7:] * second_pct / 100)
    return result


def observe(stock: np.ndarray, targets: np.ndarray, requests: np.ndarray) -> Window:
    """Produce owned arrays. Neither hidden demand nor its memory is passed through."""
    if (targets.shape != requests.shape or targets.ndim != 2 or not targets.size
            or stock.shape != (len(targets),) or requests.dtype.kind not in "iu"
            or np.any(requests < 0)):
        raise ValueError("Invalid event block")
    available = np.empty(targets.shape, dtype=np.int64)
    served = np.empty_like(available)
    for j in range(targets.shape[1]):
        available[:, j] = np.maximum(stock, targets[:, j])
        served[:, j] = np.minimum(available[:, j], requests[:, j])
        stock = available[:, j] - served[:, j]
    return Window(available, served)


def execute(data, forecast, first, kind, requests):
    """All tentative visits can change only up to the next committed block."""
    stock = np.asarray(data["initial"], dtype=np.int64)
    pending = first
    used, marks = [], []
    window = None
    depleted = unavailable = 0
    for t, u in zip(STAGES, STAGES[1:]):
        budget = data["visits"] - len(used)
        signal = 1.0
        if t and kind in ADAPTIVE:
            pending, signal = revise(data, forecast, kind, t, window, budget, pending)
        if len(pending) > budget or any(r["day"] < t for r in pending):
            raise ArithmeticError("Visit budget or time boundary breached")
        block = [r for r in pending if r["day"] < u]
        pending = [r for r in pending if r["day"] >= u]
        used.extend(block)
        targets = model._book(data, block)[:, t:u]
        view = data["initial"] if not t else [window.available.tolist(), window.served.tolist()]
        marks.append(dict(day=t, remaining=budget, factor=signal, observed=digest(view),
                          committed=digest([[r["id"], r["day"], r["target"]] for r in block])))
        window = observe(stock, targets, requests[:, t:u])
        stock = window.available[:, -1] - window.served[:, -1]
        depleted += int(np.count_nonzero(window.served == window.available))
        unavailable += int(np.count_nonzero(window.available == 0))
    triples = [[r["id"], r["day"], r["target"]] for r in used]
    metrics = model.replay(data, {"rows": used}, requests)
    if int(stock.sum()) != metrics["final_bundles"]:
        raise ArithmeticError("Execution ledger differs from replay")
    card = {key: metrics[key] for key in (
        "trips", "empty_trips", "transport_k", "holding_k", "shortage_cost_k",
        "terminal_cost_k", "terminal_shortfall_bundles", "demand_bundles",
        "delivered_bundles", "final_bundles", "shortage_bundles", "machine_days_short",
        "idle_bundle_days", "fill_rate",
    )}
    card.update(score=float(metrics["kpi"]), violations=0, status="FEASIBLE",
                depleted_days=depleted, zero_supply_days=unavailable,
                decision_hash=digest(triples))
    return triples, marks, card


def evaluate(data, forecast, locked, requests):
    if requests.shape != (len(data["ids"]), DAYS):
        raise ValueError("Missing request days")
    decisions, updates, methods = {}, {}, {}
    for kind in METHODS:
        first = locked["baseline"] if kind == "baseline" else locked["reference"]
        decisions[kind], updates[kind], methods[kind] = execute(data, forecast, first, kind, requests)
    return dict(decisions=decisions, updates=updates, methods=methods)
