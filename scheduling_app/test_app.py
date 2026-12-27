"""Regression coverage for the public API, CLI, budgets and adversarial teaching case."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from . import BadConfig, InvalidReport, Unavailable, markdown, run, verify
from . import app
from .__main__ import main
from .rules import DISCLAIMER, METHODS, SCENARIOS, encode, fingerprint


@pytest.fixture(scope="module")
def sample():
    return run()


def test_locked_default_roundtrip(sample):
    original = encode(sample)
    summary = verify(json.loads(original), rebuild=True)
    assert sample["summary"] == summary and encode(sample) == original
    assert summary["disclaimer"] == DISCLAIMER and DISCLAIMER in markdown(summary)
    assert summary["recipe"]["seed"] == 13601
    assert summary["context"]["budget"] == 105600
    assert summary["context"]["blocked"] == 4
    assert all(m["changes"]["withdrawn"] == 3 for m in summary["methods"].values())
    assert "Số mã bị chặn là 4." in markdown(summary)
    assert "| Loại do bị chặn |" in markdown(summary)
    assert summary["decision"]["score"] == 133_179
    assert summary["decision"]["upper"] == 133_179
    assert summary["decision"]["method"] == "v0"
    assert summary["methods"]["v0"]["price_upper"] >= 133_179


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_each_scenario_and_same_problem(scenario):
    record = run(seed=13699, scenario=scenario)
    s = verify(record)
    d, h = s["decision"], s["context"]
    assert d["score"] == max(m["score"] for m in s["methods"].values()) <= d["upper"]
    assert d["upper"] == min(m["upper"] for m in s["methods"].values())
    assert d["affected"] == len(d["edits"])
    assert h["blocked"] == 80 * SCENARIOS[scenario][2] // 100
    assert h["budget"] == h["base_budget"] * SCENARIOS[scenario][0] // 100
    assert len(h["absent"]) == SCENARIOS[scenario][1]
    assert (record["payload"]["initial"] is None) == (scenario in ("initial", "exchange"))
    for k in METHODS:
        a = s["methods"][k]
        assert a["score"] == a["gross"] - a["penalty"] <= a["upper"] <= a["price_upper"]
        assert a["reserve"] <= h["budget"]
        assert all(v <= cap for v, cap in zip(a["usage"], h["capacity"], strict=True))
        assert all(a["worker_minutes"][i] == 0 for i in h["absent"])


def test_override_original_percent_and_floor():
    s = verify(run(budget_pct=83, capacity_pct=49))
    assert s["context"]["budget"] == 132_000 * 83 // 100
    assert s["context"]["capacity"] == [3, 5, 6]


@pytest.mark.parametrize("option", ("capacity_pct", "budget_pct"))
def test_no_contacts_with_prior_penalties(option):
    s = verify(run(**{option: 0}))
    assert s["decision"]["score"] == -9000 and s["decision"]["gap"] == 0
    for result in s["methods"].values():
        assert result["contacts"] == result["reserve"] == 0
        assert result["changes"]["withdrawn"] == 3
        assert result["changes"]["dropped"] == 15
        assert result["penalty"] == 600 * 15


@pytest.mark.parametrize("options", [
    {"seed": 13600}, {"seed": 13700}, {"seed": True}, {"seed": 13601.0},
    {"budget_pct": -1}, {"budget_pct": 101}, {"capacity_pct": 1.0}, {"capacity_pct": False},
    {"seconds": -1}, {"seconds": 31}, {"seconds": None}, {"profile": "standard"},
    {"scenario": "actual"}, {"scenario": []},
])
def test_bad_config_before_generation(options, monkeypatch):
    def forbidden(*_):
        pytest.fail("Invalid request reached the generator")

    monkeypatch.setattr(app, "_generate", forbidden)
    with pytest.raises(BadConfig):
        run(**options)


def test_exchange_answer_and_tighter_budget():
    full = verify(run(profile="small", scenario="exchange"))
    assert full["decision"]["score"] == full["decision"]["upper"] == 10_075_000
    assert full["methods"]["v3"]["score"] == 10_075_000
    assert full["decision"]["improvement"] == 10_075_000 - full["methods"]["v0"]["score"]
    if full["decision"]["improvement"]:
        assert {x["client"] for x in full["decision"]["edits"]} == {0, 1, 998}
    less = verify(run(profile="small", scenario="exchange", budget_pct=99))
    assert less["decision"]["score"] == less["decision"]["upper"] == 5_200_001


def test_no_outcome_data_or_replanning_on_replay(sample, monkeypatch):
    from dispatch import market

    def forbidden(*a, **kw):
        pytest.fail("Attempt to inspect future outcomes or solve during verification")

    monkeypatch.setattr(market, "settle_plans", forbidden)
    assert verify(run(seed=13602))["version"] == sample["version"]
    monkeypatch.setattr(app, "_libraries", forbidden)
    assert verify(sample) == sample["summary"]


def test_tampering_even_with_rewritten_digest(sample):
    for path in (
        ("v0", "score"), ("v3_evidence", "summary", "upper"),
        ("screen_evidence", "summary", "upper"), ("source", "budget"), ("initial", "ceiling"),
    ):
        bad = deepcopy(sample)
        q = bad["payload"]
        for name in path[:-1]:
            q = q[name]
        q[path[-1]] += 1
        bad["payload_sha256"] = fingerprint(bad["payload"])
        with pytest.raises(InvalidReport):
            verify(bad)
    bad = deepcopy(sample)
    bad["summary"]["decision"]["gap"] = False
    with pytest.raises(InvalidReport):
        verify(bad)
    bad = deepcopy(sample)
    del bad["payload"]["v3_evidence"]
    bad["payload_sha256"] = fingerprint(bad["payload"])
    with pytest.raises(InvalidReport):
        verify(bad)


@pytest.mark.parametrize("reason", ["disabled", "timeout"])
@pytest.mark.parametrize("method", ["tree", "price"])
def test_zero_seconds_rejects_extra_search(reason, method):
    """Both forged proofs are mathematically valid but impossible for this recipe."""
    from .check import freeze
    from .rules import reconstruct
    from research.certificate_engine.followup import quick

    path = Path(__file__).parent / "examples" / "open" / "result.json"
    payload = json.loads(path.read_bytes())["payload"]
    payload["signals"]["screen"] = reason
    record = freeze(payload)
    q = record["payload"]
    p, context = reconstruct(q["recipe"], q["source"], q["initial"])
    proof = q["screen_evidence"]["proof"]
    if method == "tree":
        # The recorded example has three resources after reduction.
        proof.update(method="tree", tree={"prices": [0, 0, 0]})
    else:
        # Changing the price of an absent employee leaves the same bound.
        proof["prices"]["staff"][context["absent"][0]] += 1
    record["payload_sha256"] = fingerprint(q)
    assert quick.verify(p, q["v0"], q["screen_evidence"])["upper"] == q["v0"]["ceiling"]
    with pytest.raises(InvalidReport):
        verify(record)


def test_strict_v3_cannot_report_a_degraded_portfolio():
    from .check import freeze

    path = Path(__file__).parent / "examples" / "combined" / "result.json"
    p = json.loads(path.read_bytes())["payload"]
    empty = dict(p["v0"], rows=[], score=-9_000, strategy="empty")
    assert p["v0"]["score"] > empty["score"]
    d = p["v3_evidence"]
    d["portfolio"].update(
        solutions={"empty": empty}, checks=[], errors=["v0", "v1"],
        summary=dict(basis="degraded", winner="empty", price="empty",
                     v0_called=True, upper=empty["ceiling"]))
    d["plan"] = dict(empty, strategy="guard_empty_degraded")
    d["summary"] = dict(basis="degraded", winner="v2", certificate="open", upper=empty["ceiling"])
    p["v3"] = dict(empty, strategy="components_v2_degraded")
    with pytest.raises(InvalidReport):
        freeze(p)


def test_timeout_remains_verified(monkeypatch):
    def timeout(p, x, **kw):
        p["capacity"][1] = 0
        x["rows"].clear()
        raise TimeoutError

    monkeypatch.setattr(app.quick, "prove", timeout)
    r = run()
    s = verify(r)
    assert s["exit_code"] == 7 and s["signals"]["screen"] == "timeout"
    assert s["methods"]["screen"] == s["methods"]["v0"]
    assert r["payload"]["v0"]["rows"] and r["payload"]["screen_evidence"]["proposal"] is None


def test_missing_certificate_stops_export(monkeypatch):
    monkeypatch.setattr(app.quick, "prove", lambda *a, **kw: None)
    with pytest.raises(InvalidReport):
        run()


def test_mutable_planner_is_rejected():
    p = {"quota": [1]}

    def edit(q):
        q["quota"][0] = 0
        return []

    with pytest.raises(InvalidReport):
        app._safe_call(p, edit)
    assert p == {"quota": [1]}


@pytest.mark.parametrize(("example", "expected"), [("combined", 0), ("exchange", 0), ("open", 3)])
def test_packaged_examples(example, expected, capsys):
    p = Path(__file__).parent / "examples" / example / "result.json"
    assert main(["verify", "--input", str(p), "--bundle", "--json"]) == expected
    s = json.loads(capsys.readouterr().out)
    assert s["exit_code"] == expected and (s["decision"]["gap"] > 0) == (expected == 3)


def test_cli_all_files_and_no_site_packages(tmp_path, capsys):
    path = tmp_path / "ca có dấu"
    opts = ["run", "--out", str(path), "--json"]
    assert main(opts) == 0
    assert json.loads(capsys.readouterr().out)["decision"]["gap"] == 0
    command = ["verify", "--input", str(path / "result.json"), "--bundle", "--json"]
    assert main(command) == 0
    assert main(opts) == 6
    child = subprocess.run([sys.executable, "-B", "-S", "-m", "scheduling_app", *command],
                           cwd=Path(__file__).resolve().parents[1], capture_output=True, check=False)
    assert child.returncode == 0
    assert json.loads(child.stdout)["decision"]["score"] == 133_179
    (path / "report.md").write_text("changed", encoding="utf-8")
    assert main(command) == 4
    assert main(["verify", "--input", str(path / "result.json")]) == 0


def test_cli_errors(tmp_path, monkeypatch):
    fresh = tmp_path / "new"
    run_options = ["run", "--out", str(fresh)]
    assert main(run_options + ["--seed", "21"]) == 2
    assert not fresh.exists()
    report = tmp_path / "bad.json"
    verify_options = ["verify", "--input", str(report)]
    assert main(verify_options) == 6
    for sample in ('{"a": 1, "a": 1}', '{"x": NaN}', '{"y": 1.0}', "null", "[]"):
        report.write_text(sample, encoding="utf-8")
        assert main(verify_options) == 4

    def fail(*a, **kw):
        raise TimeoutError

    monkeypatch.setattr(app, "_generate", fail)
    with pytest.raises(Unavailable):
        run()
    assert main(run_options) == 5 and not fresh.exists()


def test_cli_produces_files_on_optional_timeout(tmp_path, monkeypatch):
    def timeout(*args, **kw):
        raise TimeoutError

    monkeypatch.setattr(app.quick, "prove", timeout)
    out = tmp_path / "timed"
    assert main(["run", "--out", str(out)]) == 7
    assert main(["verify", "--input", str(out / "result.json"), "--bundle"]) == 7
