"""Check transportable report consistency without rerunning a holdout."""

import importlib.util
from copy import deepcopy
import pytest
from retail_lab.engine import ROOT, read


@pytest.fixture
def report_module(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location("portal_report", ROOT / "tools/release.py")
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    return target


@pytest.mark.parametrize("field", ["interval", "profile", "units", "point", "version", "params"])
def test_release_rejects_changed_scenario(report_module, field):
    group = read(ROOT / "reports/evaluation.json")["projects"]["P01"]
    original = report_module.summarize_project("P01", group)
    assert original["pairs"] == 10
    changed = deepcopy(group)
    if field == "interval":
        changed["paired"]["greedy"]["ci95"][0] -= 4
    elif field == "profile":
        changed["profile"] = "small"
    elif field == "units":
        changed["unit"] = "unknown"
    elif field == "point":
        changed["runs"][0]["scores"]["greedy"] += 1
    elif field == "version":
        changed["code_hash"] = "bad"
    elif field == "params":
        changed["params"] = {"call_pct": 0}
    with pytest.raises(ValueError):
        report_module.summarize_project("P01", changed)


def test_16_scenarios_and_named_units():
    card = read(ROOT / "docs/catalog.json")["comparison"]
    assert list(card) == [f"P{i:02}" for i in range(1, 17)]
    assert sum(len(p["scores"]) for p in card.values()) == 100
    for i, p in enumerate(card.values(), start=1):
        assert p["unit"] and p["kpi"]
        if i <= 4:
            a = p["study"]
            assert len(a["seeds"]) == 3 and len(a["rows"]) >= 3
            assert all(x["ms"] > 0 and x["cost"] >= 0 for x in a["rows"])
        for k, summary in p["paired"].items():
            assert abs(summary["mean"] - (p["mean"]["solve"] - p["mean"][k])) < 1e-7


def test_switching_reference_can_reverse_the_conclusion():
    card = read(ROOT / "docs/catalog.json")["comparison"]
    for pid, other in [("P09", "roster_edf"), ("P13", "buffered")]:
        p = card[pid]["mean"]
        assert p["baseline"] < p["solve"] < p[other]
