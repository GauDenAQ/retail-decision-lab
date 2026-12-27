"""Independent enumeration, negative tests and portability of integer replay."""

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from random import Random

import pytest

from dispatch import audit
from dispatch.test_audit_oracle import direct_score, resources, tiny
from research.portfolio_components import cases
from research.portfolio_solver.cases import phone as equal_calls, remote

from . import solver
from .__main__ import main
from .limits import Limits
from .verify import canonical, verify


def phone():
    p = equal_calls()
    p["staff"][0]["skills"] = [0, 1]
    p["offers"][1].update(minutes=16, product=1)
    return p


def all_plans(p):
    """Enumerate every feasible schedule including ties, zero and negative actions."""
    choices = [[None] for _ in range(p["n"])]
    for j, o in enumerate(p["offers"]):
        if o["client"] in p["blocked"]:
            continue
        if o["channel"]:
            choices[o["client"]].append([j, None])
        else:
            for a, w in enumerate(p["staff"]):
                if w["region"] == o["region"] and o["product"] in w["skills"]:
                    choices[o["client"]].append([j, a])
    limits = [p["budget"], *p["capacity"], *(s["minutes"] for s in p["staff"])]
    for group in product(*choices):
        rows = sorted(x for x in group if x is not None)
        if all(v <= h for v, h in zip(resources(p, rows), limits, strict=True)):
            yield direct_score(p, rows), rows


def checked(p, x, **kw):
    frozen = canonical([p, x])
    r = solver.prove(p, x, **kw)
    saved = canonical(r)
    summary = verify(p, x, json.loads(saved))
    assert canonical([p, x]) == frozen and canonical(r) == saved
    assert canonical(x) == canonical(r["original"])
    if r["proposal"] is not None:
        audit.audit(p, r["proposal"])
        assert summary["gain"] > 0 and summary["original_status"] == "beaten"
    else:
        assert not summary["gain"] and not r["actions"]
    assert summary["best_score"] <= summary["upper"]
    return r


def test_small_full_enumeration():
    rng = Random(200_000)
    for seed in range(40_001, 41_001):
        p = tiny(seed)
        plans = list(all_plans(p))
        optimum = max(v for v, _ in plans)
        value, rows = rng.choice(plans)
        r = checked(p, rows)
        s = r["summary"]
        assert value == s["original_score"]
        assert optimum == s["best_score"] == s["upper"], seed


def test_integer_ledger_negative_and_huge():
    p = remote([(1, -9), (0, -7), (0, -10)], 0)
    p.update(prior=[[0, None], [1, None], [2, None]], penalties=[8, 1, 1], blocked=[2])
    r = checked(p, [])
    assert r["summary"]["original_score"] == -16
    assert r["summary"]["upper"] == -15
    assert r["summary"]["after"]["events"] == [1, 0, 0]
    p = remote([(10**9, 10**9), (1, 1)], 10**11)
    huge = dict(budget=10**18, capacity=[10**18] * 3, staff=[])
    x = dict(score=0, rows=[], strategy="high", status="FEASIBLE",
             proof=huge, ceiling=(10**11 + 2) * 10**12)
    assert checked(p, x)["summary"]["upper"] == 10**9 + 1


def test_worker_only_change_and_action_counts():
    p = phone()
    p.update(staff=p["staff"] * 2, prior=[[0, 0]], penalties=[5, 2, 11])
    r = checked(p, [[0, 1], [1, 0]])
    assert r["summary"]["upper"] == 80
    assert r["summary"]["gain"] == 11
    assert r["summary"]["breakdown"]["moved"] == 2
    assert r["summary"]["row_edits"] == 4


def test_open_when_limits_are_reached():
    p = phone()
    for limits in (Limits(seconds=0), Limits(actions=0), Limits(nodes=0, dp_states=0, mip_nodes=0),
                   Limits(operations=0, nodes=0, mip_nodes=0)):
        stats = {}
        r = checked(p, [], limits=limits, stats=stats)
        assert stats["open"] and stats["events"]
        assert r["summary"]["original_status"] == "open"
        assert r["summary"]["best_score"] <= 40 <= r["summary"]["upper"]
    for limits in (Limits(nodes=True), Limits(operations=-1), Limits(nodes=128), None):
        with pytest.raises(ValueError):
            solver.prove(p, [], limits=limits)


def test_large_exchange_and_shared_resources():
    p = cases.switch()
    r = checked(p, [[0, None], [601, 0]])
    assert r["summary"]["upper"] == 10_075_000
    assert r["summary"]["affected"] == 3
    assert r["summary"]["gain"] == 4_874_999
    p = cases.linked("all")
    r = checked(p, [])
    assert r["summary"]["upper"] == cases.linked_value(p)
    assert r["proof"]["method"] == "tree"


def test_half_join_and_limit():
    p, optimum = cases.ragged(7401, 16)
    r = checked(p, [])
    assert r["proof"]["method"] == "halves"
    assert r["summary"]["upper"] == optimum
    stats = {}
    r = checked(p, [], stats=stats, limits=Limits(half_states=8, nodes=0, mip_nodes=0))
    assert "half_states" in stats["events"] and r["summary"]["open_gap"] > 0


def test_bad_input_fails_closed():
    p = phone()
    for bad in (None, {}, [1], [[0, None]], [[0, 0], [1, 0]], [[False, 0]], [[0, 0.0]]):
        with pytest.raises(ValueError):
            solver.prove(p, bad)
    p["unknown"] = "outcome"
    with pytest.raises(ValueError):
        solver.prove(p, [])


def test_report_integrity():
    p = phone()
    r = checked(p, [])
    for path, key, v in [
        (["summary"], "upper", 41), (["summary"], "affected", True),
        (["summary", "after"], "reserve", False), (["proposal", "rows", 0], 1, False),
        (["proposal"], "score", 41), (["proof"], "floor", 80),
        ([], "proposal", None), ([], "actions", []), ([], "original", [[0, 0]]),
        ([], "version", "changed"), (["proof"], "method", "forced"),
        (["proof", "prices"], "budget", -1),
    ]:
        bad = deepcopy(r)
        data = bad
        for k in path:
            data = data[k]
        data[key] = v
        with pytest.raises(ValueError):
            verify(p, [], bad)
    with pytest.raises(ValueError):
        verify(dict(p, budget=1), [], r)
    with pytest.raises(ValueError):
        verify(p, [[0, 0]], r)


def test_untrusted_numeric_failure(monkeypatch):
    def fail(*_):
        raise RuntimeError("Unavailable")

    monkeypatch.setattr(solver.Suggestions, "lp", fail)
    monkeypatch.setattr(solver.Suggestions, "mip", fail)
    stats = {}
    p = phone()
    r = checked(p, [], stats=stats, limits=Limits(dp_states=0, nodes=1))
    assert "lp_error" in stats["events"] and "mip_error" in stats["events"]
    assert r["summary"]["upper"] >= 40
    assert r["summary"]["open_gap"] > 0


def test_cli_round_trip_and_bad_files(monkeypatch):
    import io

    folder = Path(__file__).parent / "example"
    out = folder / "in_memory.json"
    data = []
    real_open = Path.open

    class Sink(io.BytesIO):
        def close(self):
            if not self.closed:
                data.append(self.getvalue())
            super().close()

    def fake_open(path, mode="r", *args, **kw):
        if path != out:
            return real_open(path, mode, *args, **kw)
        if mode == "xb":
            if data:
                raise FileExistsError
            return Sink()
        return io.BytesIO(data[-1])

    monkeypatch.setattr(Path, "open", fake_open)
    params = ["--problem", str(folder / "problem.json"), "--schedule", str(folder / "schedule.json")]

    assert main(["prove", *params, "--out", str(out)]) == 0
    assert main(["verify", *params, "--certificate", str(out)]) == 0
    assert json.loads(out.read_bytes()) == json.loads((folder / "certificate.json").read_bytes())
    assert main(["prove", *params, "--out", str(out)]) == 2
    for text in ('{"k": 1, "k": 2}', '{"a": 1.0}', "NaN", "[false]"):
        data.append(text.encode())
        assert main(["verify", *params, "--certificate", str(out)]) == 2
