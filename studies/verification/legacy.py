"""Directly compare public-study controls to the v1.1.0 implementations they name."""

from __future__ import annotations

from importlib import import_module

import numpy as np

from retail_lab import integrated
from retail_lab.world import make_world
from studies.verification.minute_ref import dispatch


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"legacy comparator mismatch: {label}")


def verify(name, pair):
    if name == "coordination":
        count = 0
        for label, record in pair.items():
            market = integrated.build(
                "small", record["seed"], {"staff_pct": 4 if label == "base" else 0.4}
            )
            old = integrated.coordinate(market)
            tags = {"reference": old["preferred"], "baseline": "repaired", "feedback": "joint"}
            for method, key in tags.items():
                expected = [[r["offer"], r["staff"]] for r in old[key]["rows"]]
                equal(record["decisions"][method], expected, method)
                count += 1
        return count

    record = pair["base"]
    pid = {
        "capital": "P04",
        "portfolio": "P08",
        "retention": "P10",
        "inventory": "P13",
        "queueing": "P09",
    }[name]
    model = import_module(f"projects.{pid}.model")
    world, hidden = make_world(record["n"], record["seed"])
    data = model.generate(world, {})
    actual = record["decisions"]
    if name == "capital":
        plans = {"baseline": model.solve(data, {}), "tier": model.baseline(data, {})}
        fixed = dict(
            data, capital_cap=data["capital_cap"] * 0.95, region_cap=data["region_cap"] * 0.95
        )
        plans["reference"] = model.solve(fixed, {"capital_each": 55 * 0.95})
        for tag, plan in plans.items():
            equal(actual[tag], [r["offer"] for r in plan["rows"]], tag)
        return len(plans)
    if name == "portfolio":
        expected = model.solve(data, {})
        if not np.allclose(
            actual["reference"]["weights"],
            [r["weight"] for r in expected["rows"]],
            atol=1e-8,
            rtol=1e-8,
        ):
            raise ValueError("legacy empirical LP weights")
        if model.fits(data, data["old"]):
            equal(actual["baseline"]["weights"], list(data["old"]), "equal weights")
            return 2
        return 1
    if name == "retention":
        equal(actual["baseline"], model.baseline(data, {})["rows"], "risk")
        equal(actual["reference"], model.solve(data, {})["rows"], "incremental")
        return 2
    if name == "inventory":
        equal(actual["baseline"], model.solve(data, {})["rows"], "P13 forecast")
        equal(actual["reference"], model.buffered(data, {})["rows"], "P13 buffer")
        return 2
    if name == "queueing":
        comparisons = dict(
            baseline=model.edf, reference=model.roster_edf, fifo=model.baseline, p09=model.solve
        )
        count = 0
        for label, case in pair.items():
            data = model.generate(
                make_world(record["n"], record["seed"])[0],
                {"peak_shift": 0 if label == "base" else -2},
            )
            repeat = {i for i, u in enumerate(hidden["u"]) if u < 0.16}
            for method, fn in comparisons.items():
                plan = fn(data, {})
                fresh = case["decisions"][method]
                equal(fresh["starts"], [s * 240 for s in plan["shifts"]], method)
                trace = dispatch(data, plan["shifts"], plan["strategy"], repeat)
                equal(
                    fresh["actions"],
                    [[r["start"], r["staff"], r["id"]] for r in trace["rows"]],
                    method,
                )
                equal(fresh["rework"], trace["rework"], method)
                count += 1
        return count
    raise ValueError(name)
