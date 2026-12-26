"""Exercise the local web backend with real solvers. No network or browser required."""
from pathlib import Path
import json

import pytest


@pytest.mark.parametrize("project,params", [
    ("P01", {"cash_per_client": 0., "call_pct": 0}),
    ("P02", {"waiver_scale": .5, "elasticity": 1.8}),
    ("P03", {"budget_bp": 0., "market_bp": 110.}),
    ("P04", {"capital_each": 0., "loss_each": 0.}),
])
def test_local_panel_parameters_recompute_evidence(tmp_path, monkeypatch, project, params):
    from retail_lab import web, engine
    base = tmp_path / "Kết quả có dấu"
    monkeypatch.setattr(engine, "RUNS", base)
    monkeypatch.setattr(web, "RUNS", base)

    def invoke(settings):
        response = web.solve_request({"project": project, "seed": 76003, "params": settings})
        folder = base / response["run"] / project
        assert response["project"] == project
        assert response["seed"] == 76003 and response["n"] <= 1000
        assert response["violations"] == 0
        assert all(response["params"][k] == v for k, v in settings.items())
        disk = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
        assert response["methods"]["solve"]["kpi"] == disk["methods"]["solve"]["kpi"]
        assert response["methods"]["baseline"]["kpi"] == disk["methods"]["baseline"]["kpi"]
        assert response["delta"] == pytest.approx(
            disk["methods"]["solve"]["kpi"] - disk["methods"]["baseline"]["kpi"])
        return response

    initial = invoke({})
    revised = invoke(params)
    assert revised["run"] != initial["run"]
    assert revised["methods"]["solve"]["kpi"] != pytest.approx(initial["methods"]["solve"]["kpi"])
    if project in ("P01", "P03"):
        assert revised["methods"]["solve"]["kpi"] == 0


@pytest.mark.parametrize("params", [{"call_pct": -1}, {"cash_per_client": "x"}, {"undefined": 1}])
def test_panel_invalid_parameters_do_not_write(monkeypatch, params):
    from retail_lab import web

    def unexpected_write(*args):
        pytest.fail("Invalid parameters reached the run writer")

    monkeypatch.setattr(web, "new_run", unexpected_write)
    with pytest.raises(ValueError):
        web.solve_request({"project": "P01", "seed": 1, "params": params})
