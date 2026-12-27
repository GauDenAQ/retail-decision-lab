"""Reconcile development tables and adversarially check feasible-but-suboptimal records."""

import copy
import csv
import json
from pathlib import Path
import statistics

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from . import api, factors, inputs

EVIDENCE = Path(__file__).resolve().parent / "evidence"
SEEDS = range(3201, 3231)


def _load(filename):
    with (EVIDENCE / filename).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module", autouse=True)
def one_thread():
    with threadpool_limits(limits=1):
        yield


def test_all_240_development_rows():
    results = json.loads((EVIDENCE / "summary.json").read_text(encoding="utf8"))
    observations = _load("trials.csv")
    assert len(observations) == 240
    by = {(int(r["seed"]), r["scenario"], r["policy"]): r for r in observations}
    assert len(by) == len(observations)
    assert results["disclaimer"] == inputs.DISCLAIMER
    assert results["seed_range"] == [3201, 3230]
    for scenario in ("base", "shift"):
        block = results[scenario]
        assert block["violations"] == 0
        repaired = [s for s in SEEDS if by[s, scenario, "baseline"]["repaired"] == "True"]
        assert repaired == block["repairs"] == [3206]
        assert block["raw_equal_breaches"] == sum(
            int(by[s, scenario, "baseline"]["raw_equal_breaches"]) for s in SEEDS
        )
        for method in (*inputs.NAMES, "pooled_only"):
            rows = [by[s, scenario, method] for s in SEEDS]
            for r in rows:
                assert int(r["violations"]) == 0
                assert float(r["score"]) == pytest.approx(
                    float(r["profit"]) - 0.45 * float(r["cvar"])
                )
                assert float(r["fee"]) == pytest.approx(38 * float(r["turnover"]))
                assert -1e-6 <= float(r["gap"]) <= 0.025001
            for key, value in block["means"][method].items():
                assert statistics.fmean(float(r[key]) for r in rows) == pytest.approx(value)
            assert sum(int(r["breaches"]) for r in rows) == block["total_breaches"][method]
            if method == "candidate":
                assert max(float(r["gap"]) for r in rows) == pytest.approx(
                    block["largest_candidate_gap"]
                )
                continue
            pair = block["candidate_minus"][method]
            x = np.array(
                [
                    float(by[s, scenario, "candidate"]["score"])
                    - float(by[s, scenario, method]["score"])
                    for s in SEEDS
                ]
            )
            assert pair["n"] == 30
            assert pair["mean"] == pytest.approx(x.mean())
            assert pair["sd"] == pytest.approx(x.std(ddof=1))
            assert pair["wins"] == int((x > 1e-8).sum())
            assert pair["losses"] == int((x < -1e-8).sum())
            assert pair["ties"] == int((abs(x) <= 1e-8).sum())
            assert pair["worst_seed"] == SEEDS[int(x.argmin())]
            assert pair["p10"] == pytest.approx(np.percentile(x, 10))
            assert pair["median"] == pytest.approx(np.median(x))
            assert pair["minimum"] == pytest.approx(x.min())
            assert pair["maximum"] == pytest.approx(x.max())
            # Student t, 29 degrees of freedom, two-sided 95% interval.
            margin = 2.045229642 * np.std(x, ddof=1) / np.sqrt(len(x))
            assert pair["ci95"] == pytest.approx([x.mean() - margin, x.mean() + margin], abs=1e-8)


def test_sensitivity_uses_same_inputs_and_fees():
    rows = _load("sensitivity.csv")
    observations = _load("trials.csv")
    assert len(rows) == 30
    assert {int(r["seed"]) for r in rows} == {3201}
    for r in rows:
        penalty, fee = float(r["multiplier"]), float(r["fee_percent"])
        assert float(r["score"]) == pytest.approx(float(r["profit"]) - penalty * float(r["cvar"]))
        assert float(r["fee"]) == pytest.approx(100 * fee * float(r["turnover"]))
        if (penalty, fee) == (0.45, 0.38):
            initial = next(
                a for a in observations if all(a[k] == r[k] for k in ("seed", "scenario", "policy"))
            )
            for k in ("score", "profit", "turnover", "penalty", "breaches"):
                assert r[k] == initial[k]


def test_repaired_development_case():
    record = api.run(3206, "base")
    assert record["repaired"] and record["raw_equal_breaches"] == 1
    assert record["decisions"]["baseline"]["policy"] == "l1_repair"
    assert api.audit(record) == []
    assert record["methods"]["baseline"]["turnover"] == pytest.approx(0.299630510625)
    record["repaired"] = False
    assert api.audit(record)


def test_suboptimal_replacement_rejected_after_scores_and_fingerprint_refreshed():
    clean = api.run(3201, "base")
    data = inputs.training(3201)
    test = inputs.future(3201, "base", data["keys"])
    regimes = factors.regimes(data)
    for name in ("reference", "candidate"):
        bad = copy.deepcopy(clean)
        decisions = bad["decisions"]
        decisions[name]["weights"] = decisions["baseline"]["weights"]
        bad["methods"] = api.measure(data, decisions, regimes, test)
        bad["decisions_hash"] = inputs.fingerprint(decisions)
        errors = api.audit(bad)
        assert errors and f"{name} bound" in errors[0]
