"""Boundary, arithmetic and noninterference tests. No new P07 cohort is created."""

from copy import deepcopy
from fractions import Fraction
import json
from math import sqrt
from statistics import mean, stdev

import pytest
from scipy.stats import t

from . import registry, cases, statistics
from .__main__ import main


def test_plan_parser_receipt_and_bad_cli(monkeypatch, tmp_path):
    # Isolate the parser. The endpoints below are test numbers, never passed to a generator.
    h = registry.sha
    old = registry.encode(registry.DEVELOPMENT)
    malformed = tmp_path / "old.json"
    malformed.write_bytes(old)
    dst = tmp_path / "must not exist"
    c = registry.digest(registry.sources())
    args = ["run", "--out", str(dst), "--plan", str(malformed),
            "--code", c, "--sha256", h(old)]
    with pytest.raises(SystemExit) as stop:
        main(args)
    assert stop.value.code == 2
    assert main(args + ["--plan-only"]) == 1
    assert main([*args[:5], "--code", "0" * 64, "--sha256", h(old), "--plan-only"]) == 1
    assert not dst.exists()
    with pytest.raises(ValueError):
        registry.parse_seeds(old, h(old))
    assert registry.COUNT == 1024
    monkeypatch.setattr(registry, "COUNT", 2)
    boundary = [1_000_000, 2**31 - 1]
    raw = registry.encode(boundary)
    assert registry.parse_seeds(raw, h(raw)) == tuple(boundary)
    with pytest.raises(ValueError):
        registry.parse_seeds(raw + b"\n", h(raw))
    for v in ([1_000_000] * 2, [19701, 19702], [999999, 1000000], [1000000, 2**31],
              [1000000, True], [1e6, 1000001], [1000000], {}, None, ["1000001", 1000000]):
        bad = registry.encode(v)
        with pytest.raises(ValueError):
            registry.parse_seeds(bad, h(bad))


def test_exact_gate_and_two_independent_conditions():
    assert statistics.COUNT == 1024
    n = 1024
    critical = float(t.ppf(.95, n - 1))
    # A deterministic arithmetic sequence, not P07 observations.
    money = [0, 14_000, -20_000, 30_000] * (n // 4)
    harm = [-2, 0, 1, 0] * (n // 4)
    q = statistics.primary(money, harm)
    assert q["lower_utility"] == pytest.approx(mean(money) - critical * stdev(money) / sqrt(n))
    assert q["upper_bad"] == pytest.approx(mean(harm) + critical * stdev(harm) / sqrt(n))
    assert q["promising"] and q["bad_ok"] and q["utility_ok"]
    assert not statistics.primary(money, [-v for v in harm])["promising"]
    assert not statistics.primary([0] * n, harm)["promising"]
    z = statistics.primary([1] * n, [0] * n)
    assert z["degenerate_utility"] and z["degenerate_bad"] and z["promising"]
    # A positive monetary mean and a negative harm mean alone are insufficient.
    q = statistics.primary([1] + [0] * (n - 1), [-1] + [0] * (n - 1))
    assert not q["utility_ok"] and not q["bad_ok"]
    with pytest.raises(ValueError):
        statistics.primary(money[:3], harm[:3])
    with pytest.raises(ValueError):
        statistics.primary([False] * n, harm)


def test_gate_boundary_as_exact_inequality(monkeypatch):
    # t=1 and exactly one unit in n shifts gives mean = standard error.
    monkeypatch.setattr(statistics, "T", Fraction(1))
    q = statistics.primary([1] + [0] * 1023, [-1] + [0] * 1023)
    assert not q["utility_ok"] and q["bad_ok"] and not q["promising"]


def test_keep_original_cohort_and_strict_boundary():
    rows = [dict(id=i, phase=phase, booked=booked, appointment=ap, start=t, net=i)
            for i, (phase, booked, ap, t) in enumerate((
                ("pending", 0, 0, 30), ("pending", 0, 90, 121), ("pending", 1, 80, None),
                ("pending", None, None, None), ("active", 2, 0, 80), ("done", 2, 0, 40)))]
    m = dict(items=rows, score=15, cancelled=1, violations=0, overtime=0)
    people, result = statistics._ledger(m, 30, 14000)
    assert people == [0, 1, 2]
    assert result == dict(score=15, cancelled=1, delayed=1, bad=2, utility=-27985)
    assert statistics._ledger(m, 60, 14000)[1]["bad"] == 1
    assert statistics._ledger(m, 30, 0)[1]["utility"] == 15


def test_exact_public_tie_break_and_no_hidden_fields():
    p, _ = cases.market.golden("deadline")
    routes = {k: [[0, 1]] for k in cases.METHODS}
    chosen = cases.select(p, routes)
    for item in chosen.values():
        assert item == dict(selected="reference", tied=list(cases.METHODS), law="I", gain="0")
    with pytest.raises(ValueError):
        cases.select(dict(p, elapsed=[20, 20]), routes)
    malicious = deepcopy(routes)
    malicious["outcomes"] = [100, 200]
    with pytest.raises(ValueError):
        cases.select(p, malicious)


def test_public_selection_against_archived_development_and_direct_law():
    # Use saved routes only. Do not require a solver to break ties identically on another host.
    from zipfile import ZipFile
    from research.shift_assignment import trial
    base = registry.BASE
    history = json.loads((base / "quality/appointment_cost/cases.json").read_bytes())
    old = {q["seed"]: q for q in history["cases"] if q["scenario"] == "absence"}
    assert sorted(old) == list(range(19701, 19731))
    with ZipFile(trial.HERE / "development/records.zip") as z:
        for seed in sorted(old):
            r = json.loads(z.read(f"small-{seed}-absence.json"))
            routes = {k: v["routes"] for k, v in r["decisions"].items()}
            x = cases.select(r["problem"], routes)
            frozen = old[seed]["rules"]["R"]["selected"]
            for label, h, c in (("R30", 2, 2), ("R0", 2, 0), ("R60", 4, 2)):
                assert x[label]["selected"] == frozen[h][c]
                assert Fraction(x[label]["gain"]) >= 0
            cases._settings(r["diagnostics"])
            # These archived v1 shifts predate the new per-region solver receipts.
            assert cases.api.audit(r) == []
            cases._correct_choice(r["problem"], routes, x, r["decisions"])
            if seed in registry.DEVELOPMENT:
                x["R30"]["gain"] = "-1"
                with pytest.raises(ValueError):
                    cases._correct_choice(r["problem"], routes, x, r["decisions"])


def test_solver_error_is_not_timeout():
    cases._settings(dict(seconds=2.0, passes=4, p07="TIME_LIMIT_FEASIBLE",
                         nominal=dict(lp="finished", mip="limit")))
    with pytest.raises(ValueError):
        cases._settings(dict(seconds=2.0, passes=4, p07="error",
                             nominal=dict(lp="finished", mip="limit")))
