"""Development seeds 5201..5230 and deterministic tiny fixtures only."""
from copy import deepcopy
from dataclasses import replace
from itertools import product
import json
from math import sqrt
from pathlib import Path
from statistics import fmean, stdev
import subprocess
import sys

import lab  # noqa: F401
import numpy as np
import pytest
from scipy.special import ndtr

from . import checks as audit
from . import design as d
from . import experiment as exp
from .demo import demo
from .trial import execute, observed, settle, WORLDS


@pytest.fixture(scope="module")
def data():
    return exp.table(5201)


@pytest.fixture(scope="module")
def options(data):
    return d.plans(data)


def test_full_budget_oracle_and_ties(data):
    tiny = dict(data, traffic=[14]*3, capacity=[2]*3)
    # Only n=20 or n=40 fit under the time cap. First blocks cost 60,100,140.
    for budget, allocation in ((0, (0, 0, 0)), (299, (0, 0, 0)), (300, (20, 20, 20)),
                               (360, (40, 20, 20)), (400, (20, 40, 20)),
                               (440, (20, 20, 40)), (600, (40, 40, 40))):
        assert d.allocate(tiny, budget) == allocation == audit.fixed_oracle(tiny, budget)
    tie = dict(tiny, sd=[4]*3, unit_cost=[1]*3, day_cost=[4]*3)
    assert d.allocate(tie, 240) == (20, 20, 40)
    assert d.allocate(dict(tiny, capacity=[0, 1, 2])) == (0, 0, 0)
    for seed in exp.SEEDS:
        table = exp.table(seed)
        assert d.allocate(table) == audit.fixed_oracle(table, 950)
    for budget in (False, -1, 1.2, 5001):
        with pytest.raises(ValueError):
            d.allocate(data, budget)
    with pytest.raises(KeyError):
        d.allocate({})
    with pytest.raises(ValueError):
        d.allocate(dict(data, sd=[4., 7., float("nan")]))


def test_forecast_not_used_by_variance_choice(data):
    alternate = dict(data, effect=[-50., 0., 210.])
    for method in d.NEW:
        assert d.plans(alternate)[method] == d.plans(data)[method]
    assert tuple(d.allocate(data)) == (80, 180, 100)
    assert d.plans(data)["fixed"].committed == 948


@pytest.mark.parametrize("blocks", range(1, 13))
def test_all_crossings_integral_and_nonadjacent_paths(blocks):
    grid, bonf, safe = d.thresholds(blocks)
    independent = audit.check_grid(grid, safe)
    assert sum(mass for mass, _ in independent) <= .05/3
    prev, c = 0, None
    for i, (k, z) in enumerate(zip(grid, safe)):
        mass, spend = independent[i]
        bound = d.crossing_bound(z, c, sqrt(prev/k))
        assert mass <= bound+1e-13 and bound <= spend
        assert .99999997*spend <= bound
        assert ndtr(-bonf[i]) == pytest.approx(spend, abs=2e-14)
        if i:
            assert z < bonf[i]
        c, prev = z, k
    arm = d.arm("adjacent", 20*blocks, blocks)
    # Exact Gaussian first-crossing probability includes the lower stopping rule.
    for scale in (.6, 1.):
        stages = audit.integrate_arm(arm, 0., 4., scale, 64)
        assert sum(win for _, win, _ in stages) <= sum(mass for mass, _ in independent)+1e-12
    with pytest.raises(ValueError, match="alpha"):
        audit.check_grid(grid, (1.,)*len(safe))


def test_null_formula_and_worse_model(data, options):
    exact = {name: audit.expectation(data, p, WORLDS["null"]) for name, p in options.items()}
    assert exact["fixed"]["fwer"] == pytest.approx(1-(1-1/60)**3)
    a = 1/120
    assert exact["v1_interim"]["fwer"] == pytest.approx(1-(1-a-(1-2*a)*a)**3)
    assert exact["peek"]["fwer"] > .05 >= exact["adjacent"]["fwer"]
    for mode in ("null", "mixed", "delayed", "benefit", "volatile"):
        oracle = audit.expectation(data, options["guard"], WORLDS[mode])
        assert oracle["fwer"] <= .05
        assert oracle["wrong"] >= oracle["fwer"]
    assert audit.expectation(data, options["adjacent"], WORLDS["volatile"])["fwer"] > .05


def test_scalar_exhaustive_paths_and_label_latency(data):
    # All 3^4 observation strings for the first arm. The other two are skipped.
    empty = d.arm("adjacent", 0, 0)
    arm = d.arm("adjacent", 80, 8)
    plan = d.Plan((arm, empty, empty), 112)
    x = np.zeros((81, 3, 12))
    x[:, 0, :4] = list(product((-4., 0., 4.), repeat=4))
    for mode in ("mixed", "delayed"):
        world = WORLDS[mode]
        paths = execute(data, plan, x, world.lag)
        account = settle(data, world, paths)
        for i in range(81):
            audit.check_sample(data, plan, world, x, paths, account, i)
        assert paths["day"][0, 0] == 2+world.lag
        assert paths["received"][0, 0] == (22 if mode == "mixed" else 80)
        assert paths["examined"][0, 0] == 20
        assert not paths["release"][0, 0] and paths["release"][-1, 0]
    # Equal to either boundary means continue. A strict win stops all access to the future.
    x = np.zeros((3, 3, 12))
    x[:, 0, 0] = [arm.upper[0], arm.lower, arm.upper[0]+.1]
    x[2, 0, 1:] = np.nan
    paths = execute(data, plan, x, 0)
    assert list(paths["stage"][:, 0]) == [4, 4, 1]
    x[0, 0, 1] = np.nan
    with pytest.raises(ValueError, match="missing mature"):
        execute(data, plan, x, 0)


def test_future_not_read_after_early_end(data, options):
    for method in ("adjacent", "peek", "guard", "v1_interim"):
        p = options[method]
        x = np.full((2, 3, 12), 10.)
        x[1] *= -1
        baseline = execute(data, p, x, 0)
        for g, a in enumerate(p.arms):
            x[:, g, a.looks[0]:] = np.nan
        rerun = execute(data, p, x, 0)
        assert all(np.array_equal(arr, rerun[k]) for k, arr in baseline.items())
        assert baseline["release"][0].all() and not baseline["release"][1].any()


def test_wrong_is_not_type_one_and_opportunity_is_not_spending(data, options):
    path = execute(data, options["fixed"], np.zeros((3, 3, 12)), 0)
    path["release"][:] = [[False, False, False], [False, True, False], [True, True, True]]
    ledger = settle(data, WORLDS["mixed"], path)
    assert ledger["wrong"].tolist() == [True, False, True]
    assert ledger["fwer"].tolist() == ledger["harm"].tolist() == [False, False, True]
    assert ledger["power"].tolist() == [0., 1., 1.]
    assert ledger["regret_k"][1] > ledger["spent_k"][1]
    zero = d.plans(data, 0)["adjacent"]
    no_trial = execute(data, zero, np.zeros((1, 3, 12)), 0)
    stats = settle(data, WORLDS["null"], no_trial)
    assert "power" not in stats and not stats["fwer"][0] and stats["profit_k"][0] == 0.


def test_v1_exact_equivalence(data, options):
    noise = exp.draws(5201, 250)
    for name in d.OLD:
        plan = options[name]
        true = WORLDS["benefit"]
        path = execute(data, plan, observed(data, true, noise), 0)
        exp.v1_match(data, plan, true, noise, path, settle(data, true, path))
        old_fn = dict(v1_equal=d.legacy.baseline, v1_neyman=d.legacy.neyman,
                      v1_interim=d.legacy.interim, v1_opt=d.legacy.solve)[name]
        assert audit.expectation(data, plan, true)["profit_k"] == pytest.approx(old_fn(data, {})["objective"])


def test_independent_audit_rejects_repricing(data, options, monkeypatch):
    p = options["adjacent"]
    world = WORLDS["delayed"]
    obs = observed(data, world, exp.draws(5201, 1))
    path = execute(data, p, obs, world.lag)
    stats = settle(data, world, path)

    def fail(*args, **kwargs):
        raise AssertionError("planner used by checker")
    monkeypatch.setattr(d, "plans", fail)
    monkeypatch.setattr(d, "thresholds", fail)
    audit.check_plan(data, "adjacent", p)
    audit.check_sample(data, p, world, obs, path, stats, 0)
    for key in ("examined", "received", "day", "spent", "stage"):
        altered = deepcopy(path)
        altered[key][0, 2] += 1
        with pytest.raises(ValueError, match=key):
            audit.check_sample(data, p, world, obs, altered, stats, 0)
    with pytest.raises(ValueError, match="profit"):
        audit.check_sample(data, p, world, obs, path, dict(stats, profit_k=stats["profit_k"]+1), 0)
    with pytest.raises(ValueError, match="commitment"):
        audit.check_plan(data, "adjacent", replace(p, committed=p.committed-1))
    weak = replace(p.arms[0], upper=(1.,)*4)
    with pytest.raises(ValueError, match="alpha"):
        audit.check_plan(data, "adjacent", replace(p, arms=(weak, *p.arms[1:])))


def test_saved_conditional_precision_and_integrals():
    result = json.loads(exp.SAVE.read_text(encoding="utf-8"))
    assert result["disclaimer"] == d.NOTICE
    assert result["seeds"] == [t["seed"] for t in result["traces"]] == list(exp.SEEDS)
    assert result["trials_per_seed"] == exp.REPS == 10000
    assert result["v1_trials_checked"] == 3600000
    assert result["max_quad_diff"] < 1e-7
    for sc in WORLDS:
        for name in d.NAMES:
            group = result["methods"][sc][name]
            for key, report in group.items():
                column = result["fields"].index(key)
                values = [row["trials"][sc][name][column] for row in result["traces"]]
                assert fmean(values) == pytest.approx(report["mean"], abs=1e-8, rel=0)
                assert stdev(values) == pytest.approx(report["sd_seed"], abs=1e-8, rel=0)
                if "zero_upper95" in report:
                    assert report["mean"] == report["se"] == 0 and report["ci95"] is None
                    assert (1-report["zero_upper95"])**(exp.REPS*30) == pytest.approx(.05)
                    assert 0 <= report["integral"] <= report["zero_upper95"]
                elif "integral" in report:
                    assert abs(report["mean"]-report["integral"]) <= 6*report["se"]+1e-7
                if key in ("fwer", "wrong", "harm", "missed", "early"):
                    se = sqrt(sum(p*(1-p) for p in values)/(exp.REPS-1))/30
                    assert se == pytest.approx(report["se"], abs=1e-12)
        for a, b in exp.PAIRS:
            diffs = result["differences"][sc][a+"-"+b]
            for k, point in diffs.items():
                estimates = result["methods"][sc]
                assert point["mean"] == pytest.approx(estimates[a][k]["mean"]-estimates[b][k]["mean"],
                                                     abs=1e-8)


def test_demo_end_to_end():
    for idx in (-1, 10000, True):
        with pytest.raises(ValueError):
            demo(index=idx)
    p = subprocess.run([sys.executable, "-B", "-m", "research.sequential.demo",
                        "--seed", "5201", "--scenario", "delayed", "--index", "0"],
                       cwd=Path(__file__).resolve().parents[2], capture_output=True, timeout=15)
    assert p.returncode == 0 and not p.stderr
    result = json.loads(p.stdout.decode("utf-8"))
    assert result["disclaimer"] == d.NOTICE and result["checked_against_scalar_path"]
    row = result["groups"][2]
    assert (row["day"], row["examined"], row["received"], row["spent"]) == (12, 40, 96, 384)
    assert result["metrics"]["profit_k"] == pytest.approx(-804.4)



def test_v1_bound_against_every_plan_and_repriced_counterexample(data):
    from projects.P12 import audit as old_audit
    from .v1_check import inspect as check_v1

    for seed in exp.SEEDS:
        table = exp.table(seed)
        best = d.legacy.solve(table, {})
        checked = check_v1(table, best)
        assert checked["feasible"] > 1 and checked["shortfall"] < 1e-7
    for budget in (0, 1, 25, 60, 200, 950, 5000):
        decision = d.legacy.solve(data, {"budget_k": budget})
        assert check_v1(data, decision, budget)["shortfall"] < 1e-7
    equal = d.legacy.baseline(data, {})
    assert check_v1(data, equal)["shortfall"] > 2400
    fake = dict(equal, status="OPTIMAL", bound=equal["objective"], gap=0.)
    # V1 verifies the supplied arithmetic, not a global bound.
    assert old_audit.check(data, fake, {}) == []
    with pytest.raises(ValueError, match="false optimum"):
        check_v1(data, fake)


def test_rare_events_are_not_certified_impossible():
    saved = json.loads(exp.SAVE.read_text(encoding="utf-8"))
    point = saved["methods"]["mixed"]["guard"]["harm"]
    assert point["mean"] == 0 and point["ci95"] is None
    assert 0 < point["integral"] < point["zero_upper95"]
    assert saved["differences"]["delayed-mixed"]["adjacent"]["power"]["ci95"] is None


def test_two_cumulative_looks_can_already_exceed_five_percent():
    z = d.NORMAL.inv_cdf(1-1/60)
    lower = 1/60 + (.5-1/60)*ndtr(-sqrt(2)*z)
    assert 1-(1-lower)**3 > .051
    arm = d.arm("peek", 40, 20)
    p = sum(win for _, win, _ in audit.integrate_arm(arm, 0., 4., 1., 80))
    assert p > lower


def test_paired_alarm_replay_without_trial_engine():
    # Offline oracle only. Earliest upper vs earliest lower using full noise matrices.
    saved = json.loads(exp.SAVE.read_text(encoding="utf-8"))
    variances, means = [], []
    for trace in saved["traces"]:
        rng = np.random.default_rng(np.random.SeedSequence(trace["seed"], spawn_key=(57, 0)))
        noise = rng.standard_normal((10000, 3, 12))
        outcomes = []
        for method in ("peek", "adjacent"):
            release = np.zeros(10000, dtype=bool)
            for g, n in enumerate(trace["plans"][method]["pairs"]):
                blocks = n//20
                count = min(4, blocks)
                k = np.array([(j*blocks+count-1)//count for j in range(1, count+1)])
                z = np.cumsum(noise[:, g], axis=1)[:, k-1]/np.sqrt(k)
                upper = d.NORMAL.inv_cdf(59/60) if method == "peek" else d.thresholds(blocks)[2]
                first_win = np.where(z > upper, k, 100).min(axis=1)
                first_stop = np.where(z < -1.5, k, 100).min(axis=1)
                release |= first_win < first_stop
            point = trace["trials"]["null"][method][saved["fields"].index("fwer")]
            assert release.mean() == pytest.approx(point)
            outcomes.append(release)
        gains = np.count_nonzero(outcomes[0] & ~outcomes[1])
        losses = np.count_nonzero(outcomes[1] & ~outcomes[0])
        avg = (gains-losses)/10000
        means.append(avg)
        variances.append((gains+losses-10000*avg**2)/9999)
    point = saved["differences"]["null"]["peek-adjacent"]["fwer"]
    assert point["mean"] == pytest.approx(fmean(means))
    assert point["se"] == pytest.approx(sqrt(sum(variances))/3000, abs=1e-13)


def test_lesson_and_archived_tables():
    from .report import render

    assert exp.SAVE.with_name("TABLES.md").read_text(encoding="utf-8") == render()
    first = demo(5201, "delayed", "adjacent", 0)
    immediate = demo(5201, "mixed", "adjacent", 0)
    assert first["metrics"]["wrong"] and not first["metrics"]["fwer"]
    assert first["metrics"]["regret_k"] == pytest.approx(17022.4)
    assert first["metrics"]["unused"] == 56 and immediate["metrics"]["unused"] == 0
    assert immediate["metrics"]["spent_k"] == 704 and first["metrics"]["spent_k"] == 928
    for method, day in (("fixed", 19), ("peek", 11)):
        win = demo(5201, "delayed", method, 0)
        assert win["groups"][1]["release"] and win["groups"][1]["day"] == day


def test_independent_per_day_regret_reconstruction(data, options):
    # Alternative ledger: track affected exposures vs omniscient baseline per day.
    for mode in ("null", "benefit", "mixed", "delayed", "volatile"):
        world = WORLDS[mode]
        obs = observed(data, world, exp.draws(5201, 5))
        for method, plan in options.items():
            path = execute(data, plan, obs, world.lag)
            stats = settle(data, world, path)
            for rep in range(5):
                rows = audit.scalar(data, plan, obs[rep], world.lag)
                before, after, expense = 0., 0., 0
                for g, (arm, row) in enumerate(zip(plan.arms, rows)):
                    cap = data["capacity"][g]
                    traffic = data["traffic"][g]
                    delta = world.effect[g]
                    best = max(0., traffic*delta)
                    remaining = arm.pairs
                    # V1 pauses between batches; accumulate within each cycle.
                    if arm.fresh and arm.pairs:
                        batch = arm.pairs//len(arm.looks)
                        cycle = (batch+cap-1)//cap+world.lag
                    for day in range(1, 91):
                        if day <= row["day"]:
                            if arm.fresh:
                                remaining = max(0, batch-((day-1) % cycle)*cap)
                            intake = min(cap, remaining)
                            remaining -= intake
                            if intake:
                                expense += data["day_cost"][g]+data["unit_cost"][g]*intake
                            before += best-delta*intake
                        else:
                            after += best-(traffic*delta if row["release"] else 0.)
                assert expense == stats["spent_k"][rep], method
                assert before == pytest.approx(stats["trial_loss_k"][rep]), method
                assert after == pytest.approx(stats["selection_loss_k"][rep]), method
                assert expense+before+after == pytest.approx(stats["regret_k"][rep]), method

