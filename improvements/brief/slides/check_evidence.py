"""Recheck the quantitative claims using only the local study data."""

import csv
import json
from math import isclose
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def load(file):
    source = json.loads((ROOT / file).read_text(encoding="utf-8"))
    assert source.get("notice", source.get("disclaimer")) == NOTICE
    return source


def rows(file):
    with (ROOT / file).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_service():
    data = load("service/evidence/arrival/summary.json")
    series = data["groups"]["exact"]["methods"]
    idle = rows("service/evidence/arrival/idle.csv")
    assert len(idle) == len({r["seed"] for r in idle}) == data["count"] == 256
    for key in ["new_bad", "rescued", "lost", "added", "wait_longer", "cancel_delta"]:
        assert sum(int(r[key]) for r in idle) == series["idle"][key]
    assert round(fmean(int(r["net_delta"]) for r in idle), 2) == 139769.68
    assert sum(int(r["booked"]) for r in idle) == 16713
    assert (series["by_arrival"]["rescued"], series["by_arrival"]["new_bad"]) == (2811, 882)
    case = data["first_new_bad"]["exact"]["by_arrival"]
    assert case["before"] == case["appointment"] == 230
    assert case["after"] == 270 and case["shift_net_delta"] == 421288
    replay = load("service/evidence/causal/summary.json")
    decisions = rows("service/evidence/causal/decisions.csv")
    for group, method, values in [
        ("known", "idle", (139769.68, 0, 0, 0)),
        ("mixed", "idle", (133400.64, 5, 7, 61)),
        ("mixed", "robust", (33716.59, 0, 0, 0)),
        ("mixed", "causal", (33771.28, 0, 0, 0)),
    ]:
        a = replay["groups"][group]["methods"][method]
        actual = [r for r in decisions if r["scenario"] == group and r["method"] == method]
        assert {r["seed"] for r in actual} == {r["seed"] for r in idle}
        assert len(actual) == 256
        assert (round(a["net"]["mean"], 2), a["new_bad"], a["lost"], a["wait_longer"]) == values
        assert round(fmean(int(r["net_delta"]) for r in actual), 2) == values[0]
        for key in ("new_bad", "lost", "wait_longer", "rescued", "added", "cancel_delta"):
            assert sum(int(r[key]) for r in actual) == a[key]


def check_receipts():
    weeks = rows("receipts/evidence/weeks.csv")
    results = load("receipts/evidence/summary.json")["results"]
    assert len(weeks) == 9000
    assert len({(r["seed"], r["method"]) for r in weeks}) == 9000
    for scene, methods in results.items():
        for method, stats in methods.items():
            group = [r for r in weeks if r["mode"] == scene and r["method"] == method]
            assert len(group) == 600
            assert sum(int(r["wrong"]) for r in group) == stats["wrong"]
            orders = sum(int(r["orders"]) for r in group)
            assert orders == stats["orders"] == 840000
            minutes = sum(int(r["ticks_20"]) for r in group) * 250 / orders
            assert isclose(stats["rates"]["20"]["minutes"], minutes)
    peak = results["peak"]
    forced = peak["forced"]["rates"]["20"]["minutes"]
    assert peak["near"]["wrong"] == 1097 and peak["forced"]["wrong"] == 0
    for name, expected in [("ref", 50.44), ("single", 1.17)]:
        assert round((1 - forced / peak[name]["rates"]["20"]["minutes"]) * 100, 2) == expected


def check_roster():
    cohorts = []
    for name, count, methods in [("confirmation", 80, 12), ("repair_confirmation", 60, 6)]:
        table = rows(f"roster/{name}.csv")
        result = load(f"roster/{name}.json")["groups"]["equal"]
        keys = {(r["seed"], r["scenario"], r["method"]) for r in table}
        assert len(keys) == len(table) == count * 3 * methods
        cohort = {r["seed"] for r in table}
        assert len(cohort) == count
        cohorts.append(cohort)
        for method, stats in result.items():
            group = [r for r in table if r["method"] == method]
            assert len(group) == count * 3
            for key in ("score", "on_time", "repeat_pending", "backlog"):
                assert isclose(fmean(float(r[key]) for r in group), stats["means"][key], abs_tol=6e-6)
        if count == 80:
            checks = [v["proposed_minus_method"] for k, v in result.items() if k != "proposed"]
            assert len(checks) == 11 and min(v["simultaneous95"][0] for v in checks) > 0
            test = result["guard110"]["proposed_minus_method"]
            assert [round(x, 2) for x in test["simultaneous95"]] == [1.47, 3.85]
            assert round(test["mean"], 2) == 2.66
        else:
            for variant in ("repair120", "repair240"):
                test = result[variant]["vs_proposed"]
                assert test["score"]["simultaneous95"][0] < 0
                assert test["repeat_pending"]["simultaneous95"][1] < 0
                assert test["on_time"]["delta"] < 0
    assert cohorts[0].isdisjoint(cohorts[1])


def check_atm():
    cohorts = []
    for name in ("holdout", "reserve_stock"):
        data = load(f"atm/{name}.json")
        records = data["records"]
        seeds = {r["seed"] for r in records}
        assert len(records) == len(seeds) == 32
        cohorts.append(seeds)
        stats = data["summary"]
        for method, scenes in records[0]["panels"].items():
            for scene in scenes:
                sample = [r["panels"][method][scene] for r in records]
                summary = stats[scene][method] if name == "holdout" else stats[method][scene]
                assert all(v["trips"] <= 604 for v in sample)
                assert all(v["met"] == (v["shortage_bundles"] * 50 <= v["demand_bundles"]) for v in sample)
                assert sum(v["met"] for v in sample) == summary["passed"]
                if name == "reserve_stock" and method == "stock_75":
                    other = [r["panels"]["stock_100"][scene] for r in records]
                    saving = fmean(b["revised_k"] - a["revised_k"] for a, b in zip(sample, other))
                    difference = fmean(a["worst_decile"] - b["worst_decile"] for a, b in zip(sample, other))
                    assert isclose(summary["saved_k"], saving)
                    assert isclose(summary["delta_decile"], difference, abs_tol=1e-8)
        if name == "holdout":
            assert stats["reversal"]["rebalanced"]["passed_with_weak"] == 15
        else:
            assert {k for k, v in stats["stock_75"].items() if not v["acceptable"]} == {"late", "ramp"}
    assert cohorts[0].isdisjoint(cohorts[1])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run this check with assertions enabled.")
    for study in [check_service, check_receipts, check_roster, check_atm]:
        study()
        print(study.__name__, "OK")
