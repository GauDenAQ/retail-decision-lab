"""Generate real run files in a private temporary tree. Never edit a saved run."""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager, redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

from . import review
from .diagnose import diagnose
from .inputs import DISCLAIMER, ROOT, Invalid, decode
from .ledger import cash, compare, initial
from .review import verify_public, verify_run
from retail_lab import engine, integrated

HERE = Path(__file__).resolve().parent
SNAPSHOT = json.loads((HERE / "evidence.json").read_bytes())
FILES = ("run_manifest", "input", "decisions", "validator", "metrics")


@contextmanager
def campaign(seed=42, params=None, profile="smoke"):
    # Only the destination changes. Use the core's native file formats and run ID.
    with TemporaryDirectory(dir=HERE) as tmp:
        out = Path(tmp)
        with patch.object(engine, "RUNS", out), patch.object(integrated, "ROOT", out), \
                redirect_stdout(io.StringIO()):
            assert integrated.run(profile, seed, {} if params is None else params) == 0
        (folder,) = out.iterdir()
        yield folder / "integrated"


@pytest.fixture(scope="module")
def original():
    with campaign() as folder:
        yield folder


@pytest.fixture
def copy_run(original):
    with TemporaryDirectory(dir=HERE) as tmp:
        yield shutil.copytree(original, Path(tmp) / original.parent.name / "integrated")


def cli(*args, exit_code=0):
    process = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "-m", "quality.settlement_review", *map(str, args)],
        cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True,
        timeout=45)
    assert process.returncode == exit_code, (process.stdout, process.stderr)
    out = json.loads(process.stdout.decode("utf-8"))
    assert out["disclaimer"] == DISCLAIMER
    assert out["ok"] is (exit_code == 0)
    return out


def get(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def put(folder, name, data):
    (folder / (name + ".json")).write_bytes(engine.dump(data))


def check_public_fixture(*, command=False):
    """Do not allow a foreign hash in --public. Only an independently proved fixture may differ."""
    proof = cli("--diagnose") if command else diagnose()
    assert proof["ok"] is True
    assert proof["archive_figures"] == SNAPSHOT["public"]["figures"]
    if proof["classification"] == "exact":
        assert proof["public_match"] and proof["public_error"] is None
        assert (cli("--public") if command else verify_public()) == SNAPSHOT["public"]
    else:
        assert proof["classification"] == "known_numeric_variant"
        assert not proof["public_match"] and proof["public_error"] == "P03.input_sha256"
        if command:
            assert cli("--public", exit_code=1)["error"] == proof["public_error"]
        else:
            with pytest.raises(Invalid, match="^P03[.]input_sha256$"):
                verify_public()


def test_run_cli_and_public_backtest(original):
    out = cli(original.parent, "--expect-seed", 42)
    assert out == verify_run(original)
    assert out["saved_settlement_checked"] and out["independent_checked"]
    assert out["saved_preferred_checked"]
    assert cli(original, "--expect-seed", 43, exit_code=1)["error"] == "manifest.seed"
    check_public_fixture(command=True)
    assert SNAPSHOT["public"]["saved_settlement_checked"] is False
    assert SNAPSHOT["public"]["saved_preferred_checked"] is False
    assert SNAPSHOT["public"]["independent_checked"] is False


def test_review_uses_no_solver_campaign_or_candidate_adapter(original, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("review imported an optimizer or reused campaign logic")

    for fn in ("build", "check", "coordinate", "_summary", "settle", "run"):
        monkeypatch.setattr(integrated, fn, forbidden)
    for pid in ("P01", "P02", "P03", "P04", "P07"):
        model, _ = engine.load(pid)
        monkeypatch.setattr(model, "solve", forbidden)
        monkeypatch.setattr(model, "candidates", forbidden, raising=False)
    assert verify_run(original)["ok"]
    check_public_fixture()


@pytest.mark.parametrize("name,field", [(p, k) for p in ("joint", "repaired")
                                        for k in ("simulated_spend", "simulated_net",
                                                  "remaining_conflicts")])
def test_regression_two_ledgers_match_each_other_but_both_wrong(copy_run, name, field):
    data, dec, metrics = (get(copy_run, f) for f in ("input", "decisions", "metrics"))
    row = dec[name]
    replacement = dict(simulated_spend=row["reserve"] + 1, simulated_net=-1000000.0,
                       remaining_conflicts=1)[field]
    row[field] = metrics[name][field] = replacement
    put(copy_run, "decisions", dec)
    put(copy_run, "metrics", metrics)
    assert integrated.check(data, row) == []  # Pinned legacy feasibility check only.
    out = cli(copy_run, exit_code=1)
    assert out["error"] == SNAPSHOT["rejected"][f"{name}.{field}"]


def test_preferred_uses_forecast_even_when_settlement_reverses_order():
    witness = SNAPSHOT["public"]
    with campaign(witness["seed"], witness["params"]) as folder:
        figures = verify_run(folder)["figures"]
        assert figures["joint"]["net"] > figures["repaired"]["net"]
        assert figures["joint"]["simulated_net"] < figures["repaired"]["simulated_net"]
        assert figures["preferred"] == "joint"
        dec, metrics = get(folder, "decisions"), get(folder, "metrics")
        metrics["preferred"] = dec["preferred"] = "repaired"
        metrics["preferred_net"] = dec["repaired"]["net"]
        put(folder, "decisions", dec)
        put(folder, "metrics", metrics)
        assert cli(folder, exit_code=1)["error"] == "decisions.preferred"


def test_hand_cash_boundary_and_expectation():
    # fee 3, net before fee 7, reward expectation 6. Gross before demand = 13.
    o = dict(source="P02", fee=3., raw_net=7., expected=6.)
    for pid in ("P02", "P03"):
        o["source"] = pid
        assert cash(o, 2., .59999) == (26., 13.)
        assert cash(o, 2., .6) == (26., 3.)
        paid = sum(cash(o, 1., k / 10)[1] for k in range(10)) / 10
        assert paid == 9. and 13. - paid == 4.
    o["source"] = "P04"
    assert cash(o, 1., 0.) == cash(o, 1., 1.) == (13., 9.)


def test_conflicts_count_clients_not_extra_contacts():
    offers = [dict(id=7, channel=0, source=pid, value=3., cost=1.)
              for pid in ("P02", "P03", "P04")]
    d = dict(n=8, offers=offers, budget=1., capacities=[1, 0, 0])
    raw = dict(proposals=3, distinct=1, duplicates=1, conflict_rate=1., indices=[0, 1, 2],
               status={o["source"]: "OPTIMAL" for o in offers}, wall_s=.1,
               feasible_comparator=False)
    assert initial(d, raw)[1] == [0]
    raw["duplicates"] = 2
    with pytest.raises(Invalid, match="duplicates"):
        initial(d, raw)


def test_repaired_can_win_without_credit_for_a_pending_call():
    # Simultaneous demand in two regions. Only the first region is staffed.
    offers = [
        dict(id=i, product=0, source="P02", region=i, channel=0, minutes=12,
             value=v, raw_net=v + 3., expected=0., fee=3., cost=3.)
        for i, v in enumerate((11., 12.))
    ]
    d = dict(n=2, offers=offers, capacities=[2, 0, 0], rounds=1, budget=6.,
             staff=[dict(region=0, skills=[0], minutes=60)])
    truth = dict(demand=[1., 1.], u=[.7, .7])
    raw = dict(indices=[0, 1], proposals=2, distinct=2, duplicates=0, conflict_rate=0.,
               wall_s=.1, status={p: "FEASIBLE" for p in ("P02", "P03", "P04")},
               feasible_comparator=False)
    repair = dict(rows=[dict(id=0, offer=0, staff=0, value=11., fee=3.)], contacts=1,
                  net=11., reserve=3., expected_cost=3., minutes=[12], peak_load=.2,
                  channel_load=[1, 0, 0], remaining_conflicts=0, violations=0, wall_s=.2,
                  simulated_spend=3., simulated_net=11., unscheduled=[1])
    attempt = dict(iteration=1, status="FEASIBLE", selected=1, unassigned=[1], net=0.,
                   reason="staff capacity or skill")
    joint = dict(repair, rows=[], contacts=0, net=0., reserve=0., expected_cost=0., minutes=[0],
                 channel_load=[0, 0, 0], peak_load=0., simulated_spend=0., simulated_net=0.,
                 iteration=1, attempts=[attempt])
    dec = dict(independent=raw, joint=joint, repaired=repair, preferred="repaired")
    assert compare(d, truth, dec)["delta"] == -11.
    d["staff"][0]["region"] = 1
    with pytest.raises(Invalid, match="assignment"):
        compare(d, truth, dec)


def test_consistent_change_below_reserve_still_rejected(copy_run):
    # Preserve the reported gross and the reserve inequalities on both copies.
    for file in ("decisions", "metrics"):
        doc = get(copy_run, file)
        plan = doc["joint"]
        plan["simulated_spend"] += .001
        plan["simulated_net"] -= .001
        assert plan["simulated_spend"] < plan["reserve"]
        put(copy_run, file, doc)
    with pytest.raises(Invalid, match="joint.simulated_spend"):
        verify_run(copy_run)


def test_conflicting_public_and_run_modes_never_fall_back(original):
    assert "RUN" in cli("--public", original, exit_code=1)["error"]
    assert "RUN" in cli(original, "--expect-seed", 42, "--expect-seed", 42, exit_code=1)["error"]


@pytest.mark.parametrize("file", FILES)
def test_missing_file_no_fallback(copy_run, file):
    p = copy_run / (file + ".json")
    p.rename(p.with_suffix(".bak"))
    with pytest.raises(Invalid, match=file):
        verify_run(copy_run)


@pytest.mark.parametrize("field,value", [
    ("seed", 43), ("seed", True), ("profile", "stress"), ("profile", "tiny"),
    ("params", None), ("params", {"budget_each": 1}), ("params", {"rounds": True}),
    ("params", {"rounds": 7}), ("params", {"app_pct": 101}), ("params", {"extra": 1}),
    ("code_hash", {}), ("data_hash", "x"), ("state", "RUNNING"), ("exit_code", False),
    ("run_id", "copy"), ("wall_s", -1.0),
])
def test_manifest(copy_run, field, value):
    meta = get(copy_run, "run_manifest")
    meta[field] = value
    put(copy_run, "run_manifest", meta)
    with pytest.raises(Invalid):
        verify_run(copy_run)


def test_missing_params_never_means_defaults(copy_run):
    meta = get(copy_run, "run_manifest")
    del meta["params"]
    put(copy_run, "run_manifest", meta)
    assert cli(copy_run, exit_code=1)["error"] == "manifest.params: missing"


@pytest.mark.parametrize("path", [
    ("budget",), ("consent", 0), ("recent", 0), ("capacities", 1), ("staff", 0, "minutes"),
    ("excluded", 0, "reason"), ("offers", 0, "cost"), ("offers", -1, "raw_net"),
    ("offers", 0, "fee"), ("offers", 0, "day"), ("offers", 0, "allowed"),
    ("upstream", "P02", "config", "n"), ("upstream", "P03", "input_sha256"),
    ("upstream", "P03", "policy", "objective"), ("upstream", "P04", "proposed"),
])
def test_rehashed_input_tampering(copy_run, path):
    data = get(copy_run, "input")
    node = data
    for key in path[:-1]:
        node = node[key]
    old = node[path[-1]]
    node[path[-1]] = (not old if isinstance(old, bool) else
                      old + 1 if type(old) in (int, float) else "changed")
    put(copy_run, "input", data)
    meta = get(copy_run, "run_manifest")
    meta["data_hash"] = sha256((copy_run / "input.json").read_bytes()).hexdigest()
    put(copy_run, "run_manifest", meta)
    with pytest.raises(Invalid) as exc:
        verify_run(copy_run)
    assert "data_hash" not in str(exc.value)


@pytest.mark.parametrize("file,path,value", [
    ("validator", ("joint",), ["failure"]),
    ("metrics", ("preferred_net",), 0.), ("metrics", ("delta",), -1.),
    ("metrics", ("joint", "simulated_net"), -1.),
    ("decisions", ("joint", "rows", 0, "offer"), -1),
    ("decisions", ("joint", "rows", 0, "id"), True),
    ("decisions", ("joint", "rows", 0, "staff"), False),
    ("decisions", ("joint", "rows", 0, "fee"), 0.),
    ("decisions", ("joint", "attempts", 0, "net"), 1.),
    ("decisions", ("joint", "attempts", 0, "selected"), 0),
    ("decisions", ("joint", "iteration"), True),
    ("decisions", ("joint", "remaining_conflicts"), False),
    ("decisions", ("joint", "unscheduled"), [-1]),
    ("decisions", ("joint", "violations"), False),
    ("decisions", ("repaired", "minutes", 0), 100),
    ("decisions", ("repaired", "peak_load"), 2.),
    ("decisions", ("repaired", "expected_cost"), 0.),
    ("decisions", ("independent", "indices", 0), False),
    ("decisions", ("independent", "duplicates"), 100),
    ("decisions", ("independent", "conflict_rate"), -1.),
    ("decisions", ("independent", "feasible_comparator"), True),
])
def test_ledger_tampering(copy_run, file, path, value):
    doc = get(copy_run, file)
    node = doc
    for field in path[:-1]:
        node = node[field]
    node[path[-1]] = value
    put(copy_run, file, doc)
    with pytest.raises(Invalid):
        verify_run(copy_run)


def test_missing_actual_never_means_zero_and_duplicate_row(copy_run):
    dec = get(copy_run, "decisions")
    del dec["joint"]["simulated_net"]
    put(copy_run, "decisions", dec)
    with pytest.raises(Invalid, match="simulated_net"):
        verify_run(copy_run)
    dec["joint"]["simulated_net"] = 0.
    rows = dec["joint"]["rows"]
    rows[1] = rows[0]
    put(copy_run, "decisions", dec)
    with pytest.raises(Invalid, match="duplicate_client"):
        verify_run(copy_run)


@pytest.mark.parametrize("blob", [b'{"a":1,"a":1}', b'{"a":NaN}', b'[1e400]', b'\xff', b'{'])
def test_strict_json(blob):
    with pytest.raises(Invalid):
        decode(blob, "test")


def test_public_evidence_must_match_pins(monkeypatch):
    with TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        for name in ("review", "linked_input", "linked_joint", "linked_repaired"):
            shutil.copyfile(review.PUBLIC / (name + ".json"), folder / (name + ".json"))
        monkeypatch.setattr(review, "PUBLIC", folder)
        check_public_fixture()
        plan = get(folder, "linked_joint")
        plan["net"] += 1
        put(folder, "linked_joint", plan)
        with pytest.raises(Invalid, match="sha256_lf"):
            diagnose()
        with pytest.raises(Invalid, match="sha256_lf|P03[.]input_sha256"):
            verify_public()


def test_empty_staff_pending_is_not_a_contact():
    with campaign(params=dict(staff_pct=0, app_pct=0, sms_pct=0, rounds=3.)) as folder:
        details = verify_run(folder)["figures"]
        assert details["preferred"] == "joint"
        assert details["joint"]["simulated_net"] == details["repaired"]["simulated_spend"] == 0.
        dec = get(folder, "decisions")
        attempts = dec["joint"]["attempts"]
        assert dec["joint"]["unscheduled"] and len(attempts) >= 2
        attempts[1]["unassigned"] = attempts[0]["unassigned"]
        put(folder, "decisions", dec)
        with pytest.raises(Invalid, match="blocked"):
            verify_run(folder)


@pytest.mark.parametrize("profile,seed,params", [
    ("tiny", 42, {}), ("smoke", 42, dict(budget_each=0)),
    ("small", 43, dict(budget_each=.95)), ("small", 42, dict(staff_pct=0)),
    ("smoke", 42, dict(staff_pct=40, budget_each=100, call_pct=100, sms_pct=100, app_pct=100)),
])
def test_fresh_real_cases(profile, seed, params):
    with campaign(seed, params, profile) as folder:
        figures = verify_run(folder)["figures"]
        if params.get("budget_each") in (0, 100):
            assert figures["delta"] == 0. and figures["preferred"] == "joint"
        if params.get("staff_pct") == 0:
            assert figures["joint"]["channel_load"][0] == 0
        assert figures["preferred_net"] == max(figures[k]["net"] for k in ("joint", "repaired"))
