"""Independent checks for the structural transfers, paired scores and diagnostic bound."""

import csv
import gzip
import io
import json
from math import isclose
from pathlib import Path

import numpy as np
import pytest

from . import DISCLAIMER, HERE, PLAN
from .__main__ import lock
from .bound import tangent, upper
from .experiment import historical, SCENES, NAMES, scenarios, seeds, trial
from .policy import clip_to_history, decisions, moments, proposals
from .summary import summarize
from projects.P08 import model
from retail_lab.engine import digest, dump


def test_lock_and_separation():
    assert lock() == json.loads((HERE/"lock.json").read_bytes())
    used = {42, 43, 44, 45, 46, 47, 48, 49, 50, 51, *range(2401, 2421),
            3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661}
    for phase, n in (("development", 64), ("confirmation", 512), ("diagnostic", 4096)):
        sample = set(seeds(phase))
        assert len(sample) == n and used.isdisjoint(sample)
        used.update(sample)


def test_fill_by_hand_and_reordered_columns():
    data, _ = historical(seeds("smoke")[0])
    answer = np.full(24, 1/24)
    answer[[2, 3, 20, 21]] = [1/12-.08, 0, .10, .08+.08333333333333333-.10]
    w = proposals(data)["fill"]
    np.testing.assert_allclose(w, answer)
    assert w.reshape(3, 2, 4)[:, 0, :].sum() == pytest.approx(.42)
    assert np.maximum(w-data["old"], 0).sum() == pytest.approx(.08)
    backwards = {**data, "keys": data["keys"][::-1], "pre": data["pre"][::-1],
                 "loss": data["loss"][:, ::-1]}
    for method, value in proposals(data).items():
        np.testing.assert_allclose(value, proposals(backwards)[method][::-1])


def test_clip_and_abstention():
    d, _ = historical(seeds("smoke")[0])
    w = proposals(d)["fill"]
    row = np.full((1, len(w)), .11)
    row[0, 20] = .19
    d["loss"] = row
    clipped = clip_to_history(d, w)
    assert np.max(row@clipped) == pytest.approx(.115)
    assert 0 < np.linalg.norm(clipped-d["old"]) < np.linalg.norm(w-d["old"])
    d["loss"][:] = .117
    with pytest.raises(ValueError, match="infeasible"):
        clip_to_history(d, w)


def test_smooth_covariance_and_no_future_inputs():
    d, _ = historical(seeds("smoke")[0])
    assert "train_corr" not in d["settings"] and "correlation" not in d["settings"]
    before = dump(d)
    base = decisions(d)
    assert dump(d) == before
    d["settings"].update(train_corr=.01, correlation=.99)
    changed = decisions(d)
    for method in NAMES:
        np.testing.assert_allclose(base[method], changed[method], atol=1e-9)
    for stress in (0., .5):
        mu, cov = moments(np.array(d["keys"]), d["loss"], stress)
        assert min(mu) > 0 and np.linalg.eigvalsh(cov).min() > 0


def test_linear_bound_by_direct_scoring():
    d, rng = historical(seeds("smoke")[0])
    tests = scenarios(rng, d["keys"])
    term = np.array(d["keys"])[:, 1]
    np.testing.assert_array_equal(tests["long_shock"], tests["change"]*(1+.2*term))
    a = proposals(d)["fill"]
    for key in SCENES:
        loss = tests[key]
        g = tangent(loss, d["pre"], a)
        limit = upper(d, a, g)
        anchor = model.performance(d, a, loss)["kpi"]
        for w in [d["old"], *proposals(d).values()]:
            diff = model.performance(d, w, loss)["kpi"] - anchor
            charge = 19*(np.abs(w-d["old"]).sum() - np.abs(a-d["old"]).sum())
            plane = 10000*g@(w-a)-charge
            assert diff <= plane + 1e-7 <= limit + 1e-6


def test_missing_and_altered_pairs():
    rows, receipts = [], []
    for seed in seeds("smoke"):
        values, receipt, _ = trial(seed)
        rows.extend(values)
        receipts.append(receipt)
    result = summarize("smoke", rows, receipts)
    for name in NAMES:
        v = result["groups"]["change"][name]
        assert sum(v["accounting"].values()) == pytest.approx(v["minus_fixed"]["mean"])
    for bad in (rows[:-1], [rows[0], *rows], [{**rows[0], "kpi": -99}, *rows[1:]],
                [{**rows[0], "test_id": "wrong"}, *rows[1:]]):
        with pytest.raises(ValueError):
            summarize("smoke", bad, receipts)


def verify(out):
    """Replay every saved position without using the optimizer or its objective."""
    report = json.loads((out/"summary.json").read_bytes())
    assert report["notice"] == DISCLAIMER and report["lock_sha256_lf"] == digest(
        (HERE/"lock.json").read_bytes().replace(b"\r\n", b"\n"))
    files = {}
    for name in ("decisions.json", "scores.csv"):
        files[name] = gzip.decompress((out/(name+".gz")).read_bytes())
        assert digest(files[name]) == report["uncompressed_sha256"][name]
    receipts = json.loads(files["decisions.json"])["receipts"]
    rows = list(csv.DictReader(io.StringIO(files["scores.csv"].decode())))
    for r in rows:
        for key in r.keys() - {"scene", "method", "test_id"}:
            r[key] = int(r[key]) if key in ("seed", "breaches") else float(r[key])
    expected = summarize(report["phase"], rows, receipts)
    for key, value in expected.items():
        assert report[key] == value, key
    table = {(r["seed"], r["scene"], r["method"]): r for r in rows}
    for receipt in receipts:
        seed = receipt["seed"]
        d, rng = historical(seed)
        assert digest(dump(d)) == receipt["train_id"]
        assert isclose(float(max(d["loss"]@d["old"])), receipt["max_fixed"], abs_tol=1e-12)
        if receipt["blocked"]:
            continue
        assert set(receipt["weights"]) == set(NAMES)
        weights = np.array([receipt["weights"][m] for m in NAMES])
        assert weights.min() >= -1e-9 and weights.max() <= .10+1e-8
        np.testing.assert_allclose(weights.sum(axis=1), 1., rtol=0, atol=1e-8)
        by_axis = weights.reshape(-1, 3, 2, 4)
        assert by_axis.sum((2, 3)).max() <= .47+1e-8
        assert by_axis.sum((1, 2)).max() <= .37+1e-8
        assert by_axis[:, :, 0, :].sum((1, 2)).min() >= .42-1e-8
        assert np.max(d["loss"] @ weights.T) <= .115+1e-8
        assert np.allclose(weights[0], 1/24)
        target = proposals(d)["fill"]
        np.testing.assert_allclose(weights[-1], clip_to_history(d, target), rtol=0, atol=1e-10)
        turnover = np.maximum(weights-1/24, 0).sum(axis=1)
        fee = 38*turnover
        for scene, loss in {"train": d["loss"], **scenarios(rng, d["keys"])}.items():
            key = "change" if scene == "train" else scene
            prefix = "train_" if scene == "train" else ""
            if not prefix:
                assert digest(dump(loss)) == receipt["tests"][scene]
            records = [table[seed, key, m] for m in NAMES]
            ratios = np.einsum("ij,kj->ik", loss, weights)
            tail = np.sort(ratios, axis=0)[-len(loss)//20:].mean(axis=0)*10000
            profit = (weights@d["pre"]-ratios.mean(axis=0))*10000-fee
            values = dict(profit=profit, cvar=tail, kpi=profit-.45*tail)
            if not prefix:
                values.update(turnover=turnover, fee=fee, breaches=(ratios>.115).sum(axis=0))
            for field, val in values.items():
                np.testing.assert_allclose(val, [r[prefix+field] for r in records], rtol=0, atol=1e-7)
    return len(rows)


def transformed_bound(d, slope, radius, shift):
    """Rebuild the relaxed LP as purchases and sales, without absolute epigraphs."""
    import warnings
    from scipy.optimize import linprog
    b = d["old"]
    a = proposals(d)["fill"]
    groups = np.asarray(d["keys"])
    matrix = np.asarray([*(groups[:, 0] == p for p in range(3)),
                         *(groups[:, 2] == g for g in range(4)), groups[:, 1] == 1], dtype=float)
    rhs = np.array([.47]*3 + [.37]*4 + [.58]) - matrix@b
    fee = .0019 - radius
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        solution = linprog(np.r_[fee-slope, fee+slope], A_ub=np.c_[matrix, -matrix],
                           b_ub=rhs, A_eq=[np.r_[np.ones(24), -np.ones(24)]], b_eq=[0],
                           bounds=[(0, .10-1/24)]*24 + [(0, 1/24)]*24, options={"threads": 1})
    assert solution.success
    return 10000*(-solution.fun + slope@(b-a) + .0038*.08 + shift)


def verify_bound(out, full):
    from scipy.stats import t
    report = json.loads((out/"summary.json").read_bytes())
    assert report["notice"] == DISCLAIMER and report["blocks"] == 4096
    assert report["lock_sha256_lf"] == digest((HERE/"lock.json").read_bytes().replace(b"\r\n", b"\n"))
    d, _ = historical(seeds("development")[0])
    a = proposals(d)["fill"]
    assert set(report["groups"]) == set(PLAN["common"])
    for name, item in report["groups"].items():
        slope, radius = np.asarray(item["slope"]), np.asarray(item["radius"])
        raw = transformed_bound(d, slope, 0., 0.)
        adjusted = transformed_bound(d, slope, radius, item["shift"])
        assert abs(item["finite_panel"] - raw) < 1e-6
        assert abs(item["approximate_upper"] - adjusted) < 1e-6
        assert adjusted >= raw >= -1e-7
        if full:
            samples = []
            for seed in seeds("diagnostic"):
                shocks = model.shocks(np.random.default_rng(seed), 1200, PLAN["common"][name],
                                      d["keys"])
                top = np.argsort(shocks@a)[-60:]
                marginal = d["pre"] - np.mean(shocks, axis=0) - .45*np.mean(shocks[top], axis=0)
                samples.append(marginal-marginal.mean())
            samples = np.asarray(samples)
            halfwidth = t.ppf(1-.025/75, 4095)/64
            np.testing.assert_allclose(slope, samples.mean(axis=0), atol=1e-12, rtol=0)
            np.testing.assert_allclose(radius, samples.std(axis=0, ddof=1)*halfwidth, atol=1e-12, rtol=0)
            assert abs(item["shift"] - np.std(samples@a, ddof=1)*halfwidth) < 1e-12
    return len(report["groups"])


def test_bound_against_distinct_formulation():
    d, rng = historical(seeds("smoke")[0])
    a = proposals(d)["fill"]
    loss = scenarios(rng, d["keys"])["change"]
    slope = tangent(loss, d["pre"], a)
    radius = np.linspace(0., .0002, 24)
    expected = transformed_bound(d, slope, radius, .0001)
    assert upper(d, a, slope, radius, .0001) == pytest.approx(expected, abs=1e-6)


def test_zero_fee_accounting():
    rows, receipts = [], []
    for seed in seeds("smoke"):
        values, receipt, _ = trial(seed)
        rows.extend(values)
        receipts.append(receipt)
    report = summarize("smoke", rows, receipts)
    for group in report["groups"].values():
        fixed = group["fixed"]
        for name in set(NAMES)-{"fixed"}:
            cell = group[name]
            assert cell["kpi"]+cell["fee"]-fixed["kpi"] == pytest.approx(cell["zero_fee_difference"])
            implied = cell["break_even_pct"]*100*cell["turnover"]
            assert cell["zero_fee_difference"] == pytest.approx(implied)


def test_saved_diagnostics_and_explicit_dual_certificate():
    assert verify_bound(HERE/"diagnostic", full=False) == 3
    item = json.loads((HERE/"diagnostic"/"summary.json").read_bytes())["groups"]["change"]
    g = np.asarray(item["slope"])
    f = .0019
    budget = g[2]+f
    term = g[21]-f-budget
    reduced = g-budget-term*(np.arange(24)//4 % 2)
    assert term >= 0
    assert reduced[2] == pytest.approx(-f)
    assert reduced[21] == pytest.approx(f)
    assert reduced[3] <= -f and reduced[20] >= f
    unchanged = np.setdiff1d(np.arange(24), [2, 3, 20, 21])
    assert np.abs(reduced[unchanged]).max() < f
    assert abs(item["finite_panel"]) < 1e-7


@pytest.mark.parametrize("phase", ["development", "confirmation"])
def test_saved_results(phase):
    folder = HERE/phase
    summary = json.loads((folder/"summary.json").read_bytes())
    assert summary["phase"] == phase and summary["matched"] == len(seeds(phase))
    for name, sha in summary["uncompressed_sha256"].items():
        assert digest(gzip.decompress((folder/(name+".gz")).read_bytes())) == sha
    if phase == "confirmation":
        assert summary["weakest_lower"] > 0
        assert not summary["practical_pass"] and not summary["risk_pass"]
        assert summary["groups"]["long_shock"]["fill"]["minus_fixed"]["losses"] == 512


if __name__ == "__main__":
    import sys
    if not __debug__:
        raise RuntimeError("Verification requires assertions")
    print(DISCLAIMER)
    folder = Path(sys.argv[1])
    if (folder/"decisions.json.gz").exists():
        print(verify(folder), "scores replayed")
    else:
        print(verify_bound(folder, full=True), "diagnostic panels replayed")
