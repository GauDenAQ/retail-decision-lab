"""Tests of experiment design without reading confirmation outcomes."""
from copy import deepcopy
from math import isclose
from unittest.mock import patch
import json

import pytest

from . import api, cli, experiment, world, policy


def test_sample_sets_and_no_t_inference_on_constant_pairs():
    seeds = experiment.confirmation()
    assert len(set(seeds)) == 100 and set(seeds).isdisjoint(experiment.DEV)
    assert experiment.paired([0]*12)["ci95"] is None
    p = experiment.paired([1,-1,1,-1])
    assert p["mean"] == 0 and p["wins"] == p["losses"] == 2 and p["ci95"][0] < 0 < p["ci95"][1]


def test_prebooking_exhaustive_on_step_paths():
    cases, _ = world.draw(6103)
    tested = 0
    for q in cases:
        for c in (0,1):
            if not policy.allowed(q, c, 1):
                continue
            # Unconditional probability increase from helping at whichever step is open.
            # On a stop at j the conditional lift is divided by 1-r. Its probability
            # contains the same factor, which cancels exactly.
            total = 0.
            for j in range(q.stage, 4):
                mass = .92
                for s in range(q.stage, j):
                    mass *= q.p[s]*(.4+.25*q.digital)
                uplift = (1-q.p[j])*q.lift[1][c]
                for s in range(j+1, 4):
                    uplift *= q.p[s]
                total += mass*uplift
            assert isclose(total, policy.reservation(q, c), abs_tol=1e-12)
            tested += 1
    assert tested > 10


def test_exhaustive_conditional_threshold_and_common_uniform():
    from dataclasses import replace
    from .tiny import toy
    qs, hs = toy()
    q, h = qs[0], hs[0]
    counts = [0]*4
    for k in range(1000):
        x = replace(h, u=(0.,0.,0.,(k+.5)/1000))
        early = world.morning((q,), (x,), "base", {})
        take = {0:0} if early[0][0] < 4 else {}
        counts[0] += early[0][0] == 4
        for i, (scenario, late) in enumerate((("base",{}), ("base",take), ("null",take)), 1):
            counts[i] += world.final((q,), (x,), scenario, early, {}, late)[0] == 4
    assert counts == [210,400,700,400]


def test_more_budget_tomorrow_does_not_repair_a_violation_today():
    r = api.run(6102, "base", caps=(75,75))
    altered = deepcopy(r)
    altered["caps"] = [0,150]
    altered["public_hash"], altered["world_hash"], altered["input_hash"] = world.hashes(
        *world.draw(6102), "base", (0,150))
    errors = api.audit(altered)
    assert any("period limit" in error for error in errors)


def test_replacing_only_future_permissions_and_outcomes():
    cases, hidden = world.draw(6104)
    from dataclasses import replace
    initial = api.run(6104, "base")
    changed = tuple(replace(h, retained=False, u=tuple(1-x for x in h.u)) for h in hidden)
    with patch.object(api, "draw", return_value=(cases, changed)):
        alt = api.run(6104, "base")
    for key in policy.NAMES:
        assert alt["decisions"][key]["now"] == initial["decisions"][key]["now"]
        assert alt["decisions"][key]["reserved"] == initial["decisions"][key]["reserved"]
        assert alt["decisions"][key]["later"] == []


def test_cli_sample_json_and_missing_lock(capsys):
    assert cli.main(["sample","--index","0","--full"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert api.audit(r) == []
    assert cli.main(["sample","--index","-1"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "STOP"
    with patch.object(cli, "check_lock", side_effect=ValueError("lock required")):
        with patch.object(cli, "measure_once", side_effect=AssertionError):
            assert cli.main(["sample","--phase","confirm"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "STOP"
