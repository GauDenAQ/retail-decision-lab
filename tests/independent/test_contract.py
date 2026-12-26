"""Cross-cutting tests. Running review.py selects exactly one submitted project."""
import copy
from importlib import import_module
import math
import os
from pathlib import Path

import pytest

from .checks import config, persisted, plain

ROOT = Path(__file__).resolve().parents[2]
FOCUS = os.getenv("RDL_REVIEW_PROJECT")
PROJECTS = ([FOCUS] if FOCUS else
            [f"P{i:02d}" for i in range(1, 13)
             if (ROOT / f"projects/P{i:02d}/audit.py").exists()
             and (ROOT / f"projects/P{i:02d}/model.py").exists()])
HIDDEN = {"truth", "seed", "u", "counterfactual", "true_probability", "future_outcome"}


@pytest.mark.parametrize("project", PROJECTS)
def test_heldout_serialization_audit(project, tmp_path):
    """Reproduce from a new world. Change the hidden world only, then resubmit."""
    from retail_lab.world import make_world

    model = import_module(f"projects.{project}.model")
    audit = import_module(f"projects.{project}.audit")
    cfg = config(model)
    original_cfg = copy.deepcopy(cfg)
    n, seed = cfg["n"], 172391
    world, truth = make_world(n, seed)
    observed = plain({k: v for k, v in world.items() if k != "rng"})
    assert not HIDDEN.intersection(observed)
    data = model.generate(world, cfg)
    assert observed == plain({k: v for k, v in world.items() if k != "rng"})
    snapshot = persisted(tmp_path, "input.json", data)
    assert not HIDDEN.intersection(snapshot)
    frozen_cfg = persisted(tmp_path, "config.json", cfg)
    assert frozen_cfg == plain(original_cfg)
    results = {}
    scorecards = {}
    policies = {"baseline": model.baseline, "solve": model.solve, **getattr(model, "EXTRA", {})}
    for label, policy in policies.items():
        if not label.isidentifier():
            raise AssertionError(f"Invalid policy label {label}")
        decision = policy(data, cfg)
        assert plain(data) == snapshot, f"{label} mutated input"
        assert plain(cfg) == frozen_cfg, f"{label} mutated configuration"
        saved = persisted(tmp_path, f"{label}.json", decision)
        assert saved["status"] in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}
        assert math.isfinite(saved["objective"])
        if saved["status"] == "OPTIMAL" and saved.get("bound") is not None:
            # Bound and value refer to the forecast objective in the same units.
            assert saved["bound"] == pytest.approx(saved["objective"], abs=1e-5, rel=1e-5)
        assert audit.check(snapshot, saved, frozen_cfg) == []
        results[label] = saved
        metrics = model.evaluate(data, decision, copy.deepcopy(truth), cfg)
        assert math.isfinite(metrics["kpi"])
        assert plain(decision) == saved
        assert plain(data) == snapshot
        assert plain(cfg) == frozen_cfg
        scorecards[label] = metrics
    persisted(tmp_path, "metrics.json", scorecards)
    probe = copy.deepcopy(results["solve"])
    probe["objective"] += 1.0 + abs(probe["objective"]) * .2
    tampered = persisted(tmp_path, "forged_objective.json", probe)
    errors = audit.check(snapshot, tampered, frozen_cfg)
    assert isinstance(errors, list) and len(errors) > 0
    persisted(tmp_path, "detected.json", errors)

    # Explicitly perturb every hidden outcome before proposing the next policy.
    prior, original_truth = make_world(n, seed)
    _, shock = make_world(n, seed + 7)
    assert plain(original_truth["u"]) != plain(shock["u"])
    original_truth.update(shock)
    replay = model.generate(prior, cfg)
    assert plain(replay) == snapshot
    again = model.solve(replay, cfg)
    assert plain(again["rows"]) == results["solve"]["rows"]
    assert again["objective"] == pytest.approx(results["solve"]["objective"])
    # Incoming records are not guaranteed to be sorted by id. Invalid addresses
    # and a simulated post-event column should not become decision features.
    import numpy as np
    upstream, _ = make_world(n, seed)
    order = np.random.default_rng(11217).permutation(n)
    swapped = {key: (value[order] if isinstance(value, np.ndarray) else value)
               for key, value in upstream.items()}
    swapped["future_outcome"] = np.ones(n, dtype=int)
    replay_data = model.generate(swapped, cfg)
    assert "future_outcome" not in replay_data
    permutation_decision = model.solve(replay_data, cfg)
    assert permutation_decision["objective"] == pytest.approx(again["objective"])
    assert plain(permutation_decision["rows"]) == results["solve"]["rows"]
    note = plain(model.explain(replay, again, cfg))
    assert all(isinstance(note[key], str) and note[key].strip() for key in ("selected", "rejected"))
    persisted(tmp_path, "reason.json", note)


@pytest.mark.parametrize("project", PROJECTS)
def test_control_extremes_together(project, tmp_path):
    """All controls at both extremes, and two alternating combinations."""
    from retail_lab.world import make_world
    from retail_lab.engine import config as application_config

    model = import_module(f"projects.{project}.model")
    audit = import_module(f"projects.{project}.audit")
    policies = {"solve": model.solve, "baseline": model.baseline, **getattr(model, "EXTRA", {})}
    evidence = []
    for scenario in range(4):
        settings = {}
        for i, (key, spec) in enumerate(model.CONTROLS.items()):
            upper = scenario if scenario < 2 else ((i + scenario) % 2)
            settings[key] = spec[2 + upper]
        if project == "P10":
            # Keep the extra historical trial bounded during independent smoke checks.
            settings["history_size"] = min(settings["history_size"], 960)
        cfg = application_config(model, "smoke", settings)
        assert cfg["n"] <= 1000
        observed, hidden = make_world(cfg["n"], 57205)
        simulation = model.generate(observed, cfg)
        frozen = plain(simulation)
        evidence.append(dict(settings=settings, seed=57205, methods={}))
        for label, policy in policies.items():
            decision = policy(simulation, cfg)
            report = plain(decision)
            status = report["status"]
            assert status in {"FEASIBLE", "OPTIMAL", "TIME_LIMIT_FEASIBLE"}
            assert math.isfinite(report["objective"])
            assert audit.check(frozen, report, cfg) == []
            scored = model.evaluate(simulation, decision, copy.deepcopy(hidden), cfg)
            assert math.isfinite(scored["kpi"])
            evidence[-1]["methods"][label] = dict(
                status=status, objective=report["objective"], kpi=scored["kpi"])
        assert plain(simulation) == frozen
    persisted(tmp_path, f"{project}_control_extremes.json", evidence)
