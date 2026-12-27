"""Tiny exhaustive checks, tamper tests, cutoff and repeatability regressions."""

from copy import deepcopy
from itertools import product
import gzip
import json
from pathlib import Path
import sys

import lab
import pytest

from retail_lab.integrated import check
from studies.coordination.audit import fingerprint

from . import api, solver, study
from .oracle import prove

HERE = Path(__file__).resolve().parent


def toy(budget, minutes, nstaff):
    staff = [dict(minutes=minutes, skills=[0, 1, 2], region=0) for _ in range(nstaff)]
    offers = []
    for i, k, c, v, expense in (
        (0, 0, 0, 11., 0.), (0, 1, 1, 55., 49.), (0, 1, 2, 65., 65.),
        (1, 1, 0, 14., 0.), (1, 1, 2, 5., .9), (2, 2, 0, 16., 3.),
        (3, 0, 1, 18., 9.), (3, 0, 0, 19., 12.),
    ):
        fee = (3., .7, .18)[c]
        offers.append(dict(id=i, product=k, source=f"P0{k+2}", label="rà soát",
                           value=v, raw_net=v+fee, cost=expense+fee, fee=fee,
                           expected=expense if k == 2 else expense*.6,
                           channel=c, allowed=[c], reason=None, region=0, day=0,
                           expires=5, minutes=12 + 4*k if c == 0 else 0))
    return dict(n=4, offers=offers, consent=[True]*4, recent=[0]*4, staff=staff,
                budget=budget, capacities=[3, 1, 1])


def brute(d):
    # Explicit individual assignments with no pattern variables or optimizer.
    menus = [[None] for _ in range(d["n"])]
    for row in d["offers"]:
        i = row["id"]
        if not d["consent"][i] or d["recent"][i] >= 2:
            continue
        if row["channel"]:
            menus[i].append((row, None))
        else:
            for j, worker in enumerate(d["staff"]):
                if row["product"] in worker["skills"] and row["region"] == worker["region"]:
                    menus[i].append((row, j))
    best = 0
    for plan in product(*menus):
        cash, val = 0., 0.
        caps = d["capacities"].copy()
        minutes = [w["minutes"] for w in d["staff"]]
        for action in plan:
            if action is not None:
                row, agent = action
                cash += row["cost"]
                val += row["value"]
                caps[row["channel"]] -= 1
                if agent is not None:
                    minutes[agent] -= row["minutes"]
        if cash <= d["budget"] + 1e-8 and min(caps+minutes) >= 0:
            best = max(val, best)
    return best


@pytest.mark.parametrize("budget", [0., 5., 20., 44., 62., 83., 96.])
@pytest.mark.parametrize("minutes,workers", [(0, 0), (16, 1), (20, 2), (60, 2)])
def test_tiny_exact(budget, minutes, workers):
    d = toy(budget, minutes, workers)
    if workers > 1:
        d["staff"][1]["skills"] = [0, 1]
    plan, proof = solver.solve(d)
    assert not check(d, plan)
    assert proof["reason"] == "solved"
    assert plan["net"] == pytest.approx(brute(d), abs=1e-7)
    assert proof["upper"] + 1e-7 >= plan["net"]


def test_invalid_and_permissions():
    d = toy(44., 20, 2)
    d["consent"][0] = False
    d["recent"][1] = 2
    d["staff"][0]["region"] = 1
    plan, _ = solver.solve(d)
    assert plan["net"] == pytest.approx(brute(d))
    with pytest.raises(ValueError):
        solver.solve(d, seconds=-1)
    with pytest.raises(ValueError):
        solver.solve(d, caps=(0, 1))
    with pytest.raises(ValueError):
        solver.solve(d, {"rows": [{"offer": 100000}]})
    with pytest.raises(ValueError):
        api.run(True, "base")
    with pytest.raises(ValueError):
        api.run(3701, "other")
    d["offers"] = []
    assert solver.solve(d)[1]["reason"] == "empty"


def test_wall_stop_returns_original_backup(monkeypatch):
    d = toy(44., 20, 2)
    backup, _ = solver.solve(d)
    def no_lp(*args, **kwargs):
        pytest.fail("LP called after deadline")
    monkeypatch.setattr(solver, "linprog", no_lp)
    plan, proof = solver.solve(d, backup, seconds=0.)
    assert plan == backup and proof["reason"] == "safety_stop"


@pytest.fixture(scope="module")
def evidence():
    return json.loads(gzip.decompress((HERE / "development/exception.json.gz").read_bytes()))


def test_replay_does_not_optimize(evidence, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("optimization during replay")
    for module, fields in [(api, ("solve", "old_solve", "coordinate", "build", "run")),
                           (solver, ("solve", "_relax", "milp", "_integer", "branch_upper"))]:
        for field in fields:
            monkeypatch.setattr(module, field, forbidden)
    assert not api.audit(evidence, expected_input=study.saved_limit()["input_hash"])
    assert api.audit(evidence, expected_input="wrong")
    assert api.audit({**evidence, "extra": 1}) and api.audit({}) and api.audit(None)


def test_exact_exception(evidence):
    cert = prove(evidence)
    assert cert["value"] == pytest.approx(evidence["methods"]["candidate"]["forecast"], abs=1e-8)
    assert cert["visited"] > 0 and cert["budget_channel_feasible"] > 0
    with pytest.raises(RuntimeError):
        prove(evidence, max_points=1)


@pytest.mark.parametrize("what", [
    "price", "negative", "missing", "duplicate", "upper", "forecast", "score",
    "staff", "client", "reference", "fake_status", "bound", "extra", "label",
])
def test_tampering(evidence, what):
    r = deepcopy(evidence)
    tree = r["proofs"]["candidate"]
    if what == "price":
        tree["branches"][0]["price"]["prices"][0] += .2
    elif what == "negative":
        tree["root"]["prices"][0] = -.1
    elif what == "missing":
        tree["branches"].pop()
    elif what == "duplicate":
        tree["split"].append(tree["split"][0])
    elif what == "upper":
        tree["upper"] += .1
    elif what in ("forecast", "score"):
        r["methods"]["candidate"][what] += 1.
    elif what in ("staff", "client"):
        rows = r["decisions"]["candidate"]
        if what == "staff":
            next(a for a in rows if a[1] is not None)[1] = None
        else:
            rows.append(rows[0])
        r["decision_hashes"]["candidate"] = fingerprint([r["input_hash"], "candidate", rows])
    elif what == "reference":
        del r["methods"]["reference"]
    elif what == "fake_status":
        tree["reason"] = "node_limit"
    elif what == "bound":
        r["methods"]["original"]["ceiling"] -= .01
    elif what == "extra":
        tree["branches"][0]["bogus"] = 0
    elif what == "label":
        for k in ("methods", "proofs", "decision_hashes", "decisions"):
            r[k]["original"], r[k]["candidate"] = r[k]["candidate"], r[k]["original"]
    assert api.audit(r)


def test_order_and_repeat(monkeypatch):
    stages = []
    def watch(func, label):
        def wrapper(*a, **kw):
            stages.append(label)
            return func(*a, **kw)
        return wrapper
    for name in ("solve", "old_solve", "make_world"):
        monkeypatch.setattr(api, name, watch(getattr(api, name), name))
    first = api.run(3701, "base")
    second, _ = api.compare(3701, "base", reverse=True)
    assert stages == ["old_solve", "solve", "make_world", "solve", "old_solve", "make_world"]
    assert first["input_hash"] == second["input_hash"]
    assert first["decisions"]["candidate"] == second["decisions"]["candidate"]
    assert not api.audit(json.loads(json.dumps(first, allow_nan=False)))


def test_cli_exit_codes(monkeypatch, capsys, evidence):
    monkeypatch.setattr(sys, "argv", ["study", "compare", "--folder", "development"])
    assert study.main() == 1  # never overwrite saved evidence
    monkeypatch.setattr(sys, "argv", ["study", "run", "--seed", "313893907", "--scenario", "base"])
    r = deepcopy(evidence)
    monkeypatch.setattr(study, "compare", lambda *a: (r, {}))
    assert study.main() == 0
    assert json.loads(capsys.readouterr().out) == r
    monkeypatch.setattr(study, "audit", lambda rec: [])
    r["proofs"]["candidate"]["reason"] = "safety_stop"
    assert study.main() == 2


def test_saved_outputs_and_small_grid():
    from .verify import verify
    report = verify()
    assert report["stable"] and report["primary"] == 123 and report["sensitivity"] == 56


def test_forced_negative_residual():
    # With a required option priced above its reward, clamping it to zero is incorrect.
    from .audit import _branch
    d = toy(96., 60, 2)
    snapshot = api.snapshot(d)
    proof = dict(prices=[3., 0., 0., 0.], slots=[])
    forced = 2
    raw = snapshot["offers"][forced]
    rest = dict(snapshot, offers=[o for o in snapshot["offers"] if o[0] != raw[0]])
    from studies.coordination.audit import _prices
    actual = _branch(snapshot, proof, [1,2], forced)
    expected = _prices(rest, proof) + d["offers"][2]["value"] - 3*d["offers"][2]["cost"]
    assert actual == pytest.approx(expected)
    assert actual < _prices(rest, proof)


def test_dominated_solved_even_after_rehash(evidence):
    r = deepcopy(evidence)
    card = r["methods"]
    ceiling = card["candidate"]["ceiling"]
    card["candidate"] = dict(card["reference"], ceiling=ceiling,
                             absolute_gap=ceiling-card["reference"]["forecast"])
    r["decisions"]["candidate"] = r["decisions"]["reference"]
    r["decision_hashes"]["candidate"] = fingerprint(
        [r["input_hash"], "candidate", r["decisions"]["candidate"]])
    for leaf in r["proofs"]["candidate"]["branches"]:
        leaf.update(status="infeasible_lp", passes=[])
    assert "solved below feasible" in api.audit(r)[0]


@pytest.mark.parametrize("index", range(4))
def test_impossible_lp_infeasibility(evidence, index):
    r = deepcopy(evidence)
    leaf = r["proofs"]["candidate"]["branches"][index]
    leaf.update(status="infeasible_lp", passes=[])
    assert "infeasible LP" in api.audit(r)[0]


def test_winner_survives_screening(evidence):
    r = deepcopy(evidence)
    r["proofs"]["candidate"]["branches"][0]["passes"][0]["status"] = "infeasible"
    assert "infeasible reduced" in api.audit(r)[0]


def test_fingerprint_sensitivity_before_statistics(monkeypatch):
    from . import verify
    path = HERE / "sensitivity.json"
    old = Path.read_bytes
    raw = old(path)
    assert verify.digest(raw) == verify.digest(raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    changed = json.loads(raw)
    changed["rows"][0]["score"] = 1e8
    monkeypatch.setattr(Path, "read_bytes", lambda p: json.dumps(changed).encode() if p == path else old(p))
    with pytest.raises(ValueError, match="sensitivity.json digest"):
        verify.verify()
    assert verify.main() == 1


@pytest.mark.parametrize("index,key,value", [
    (0,"score",1e8), (0,"method","candidate"), (0,"reason","node_limit"),
    (0,"forecast",100), (0,"reason","solved"), (0,"seconds",float("nan")),
    (0,"cutoff_s",1), (0,"rep",False), (0,"violations",False), (0,"caps",[]),
    (0,"input_hash","a"*64), (0,"extra",0), (4,"caps",[True,1]),
    (4,"method","original"), (4,"reason","limit"), (4,"reason","safety_stop"),
    (6,"score",1234), (6,"upper",0), (6,"offers_hash","a"*64),
])
def test_semantics_independent_of_digest(index,key,value):
    from .verify import check_sensitivity
    data = json.loads((HERE/"sensitivity.json").read_bytes())
    primary = [json.loads(s) for s in (HERE/"development/pairs.jsonl").read_bytes().splitlines()]
    data["rows"][index][key] = value
    with pytest.raises(ValueError):
        check_sensitivity(data, primary)

