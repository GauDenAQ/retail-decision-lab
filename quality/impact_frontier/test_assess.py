"""Independent anti-leakage, scoring and artifact-integrity checks."""

from copy import deepcopy
from math import exp
from types import SimpleNamespace

import numpy as np
import pytest

from . import NOTICE, TOL
from . import artifacts as store
from . import assess
from .frontier import decide, policy_inputs
from .summary import Sweep, decrease_positions


@pytest.fixture
def panels():
    # A hand-built exercise using an allowed teaching ID. No research outcome read.
    case = dict(notice=NOTICE, version=1, seed=8801, budget=3072000, rows=[])
    truth = dict(notice=NOTICE, version=1, seed=8801, rows=[])
    for uid in (1, 2):
        case["rows"].append(
            dict(
                id=uid,
                margin=100000.0,
                T=[0.2, 0.29, 0.43 if uid == 1 else 0.32],
                R=[0.2, 0.29, 0.29],
                t=[5000, 11000 if uid == 1 else 0],
                r=[5000, -3000],
            )
        )
        down = 0.29 / (0.29 + 0.71 * exp(0.8))
        truth["rows"].append(
            dict(
                id=uid,
                u=0.25,
                future=[0.2, 0.29, 0.29],
                shock=[0.2, down, down],
                null=[0.2, 0.2, 0.2],
            )
        )
    return case, truth


def test_early_rejection_of_other_keys_and_before_data(panels):
    case, _ = panels
    for seed in (True, 8801.0, 8800, 8833):
        with pytest.raises(ValueError):
            assess.inspect(seed, iter(()))
    case["rows"][0]["future"] = [0.1] * 3
    with pytest.raises(ValueError, match="pre-decision"):
        policy_inputs(case)


def test_outcomes_are_not_requested_if_node_disagrees(monkeypatch, panels):
    from impact import examples

    case, _ = panels
    monkeypatch.setattr(examples, "prepare", lambda seed: case)
    monkeypatch.setattr(
        examples, "outcomes", lambda seed: pytest.fail("premature scoring")
    )

    def incomplete(request):
        assert "truth" not in request
        return []

    monkeypatch.setattr(assess, "node", incomplete)
    with pytest.raises(ValueError, match="budget count"):
        assess.inspect(8801, iter(()))


def test_identity_and_post_treatment_checks(panels):
    case, truth = panels
    for key in ("id", "u", "future", "shock", "null"):
        sample = deepcopy(truth)
        sample["rows"][0][key] = 3 if key in ("id", "u") else [0.2, 0.4, 0.2]
        with pytest.raises(ValueError):
            assess.pricing(case, sample)
    case["rows"].reverse()
    with pytest.raises(ValueError):
        policy_inputs(case)
    case["rows"].reverse()
    case["rows"][0]["t"][1] += 1
    with pytest.raises(ValueError):
        policy_inputs(case)


def test_no_contact_high_draw_and_shrinking_customer_count(panels):
    case, truth = panels
    values, optima, plans = decide(case)
    prices = assess.pricing(case, truth)
    bounds = assess.upper_bounds(prices)
    rows = assess.evaluate(plans, values, optima, prices, bounds)
    t = rows["T"]
    assert list(t["forecast"][:4]) == [0, 5000, 10000, 11000]
    assert np.allclose(t["future"][:4], [0, 5000, 10000, -3000], rtol=0, atol=1e-8)
    assert list(t["future_draw"][:4]) == [0, 96000, 192000, 88000]
    assert list(t["contacts"][:4]) == [0, 1, 2, 1]
    assert t["future_draw"][2] > bounds["future"][2]
    assert np.array_equal(t["null_draw"], -t["spent"])
    assert np.array_equal(t["null"], -t["spent"])
    assert not rows["none"]["spent"].any()
    sweep = Sweep()
    sweep.consume(case, plans, rows, bounds, assess.signatures(plans))
    assert sweep.decreases["T"]["contacts"] == {"seeds": 1, "steps": 1}
    ex = sweep.witnesses["drop_T_future"]
    assert ex["budget"] == 8000 and ex["next_budget"] == 12000
    assert ex["first_changes"] == [[1, 1, 2], [2, 1, 0]]
    assert not plans["T"].flags.writeable
    bad = dict(plans, T=plans["T"].copy())
    bad["T"][0, 0] = 1
    with pytest.raises(ValueError, match="over budget"):
        assess.evaluate(bad, values, optima, prices, bounds)
    bad["T"][0, 0] = 0
    bad["T"][3, 0] = 0
    with pytest.raises(ValueError, match="optimum recovery"):
        assess.evaluate(bad, values, optima, prices, bounds)
    bad["T"][3, 0] = 2
    bounds["future"][2] -= 1
    with pytest.raises(ValueError, match="above truth bound"):
        assess.evaluate(bad, values, optima, prices, bounds)


def test_budget_tie_rule_and_threshold():
    sweep = Sweep()
    assert sweep.keep("near", 8801, np.array([767, 769])) == 767
    assert sweep.keep("near", 8802, np.array([769])) is None
    assert sweep.keep("near", 8803, np.array([768])) == 768
    assert decrease_positions("future", np.array([0, -TOL, -4 * TOL])).tolist() == [1]
    assert decrease_positions("forecast", np.array([1, 0, 2])).tolist() == [0]
    with pytest.raises(ValueError):
        sweep.finish()


def test_check_rejects_changed_discrete_values_and_bad_float():
    old = b"budget_vnd,T_by_T,T_future\n0,2.000000,3.000000\n"
    store.compare_csv(old, old.replace(b"3.000000", b"3.000001"))
    for bad in (
        old.replace(b"2.000000", b"2.000001"),
        old.replace(b"3.000000", b"3.000100"),
        old.replace(b"T_future", b"R_future"),
        old + b"0,2,3\n",
    ):
        with pytest.raises(ValueError):
            store.compare_csv(old, bad)
    for obj in ({"n": True}, {"n": 1.0}, {"n": 1, "extra": 3}):
        with pytest.raises(ValueError):
            store.compare_json({"n": 1}, obj)
    with pytest.raises(ValueError):
        store.compare_json([1.0], [float("nan")])


def test_manifest_binds_files_and_code_without_writing():
    source = dict(notice=NOTICE, implementation={"m.py": "old"})
    data = {"frontier.csv": b"old\n", "report.json": b"{}\n"}
    hashes = {name: store.digest(raw) for name, raw in data.items()}
    data["manifest.json"] = store.pretty(dict(source, outputs=hashes))

    class MemoryFolder:
        def __truediv__(self, key):
            return SimpleNamespace(
                is_symlink=lambda: False,
                exists=lambda: True,
                is_file=lambda: True,
                read_bytes=lambda: data[key].replace(b"\n", b"\r\n"),
            )

    folder = MemoryFolder()
    assert store.evidence(folder, source, False) == data
    with pytest.raises(ValueError, match="overwrite"):
        store.evidence(folder, source, True)
    with pytest.raises(ValueError, match="manifest"):
        store.evidence(folder, dict(source, implementation={"m.py": "changed"}), False)
    data["report.json"] = b"[]\n"
    with pytest.raises(ValueError, match="manifest"):
        store.evidence(folder, source, False)
