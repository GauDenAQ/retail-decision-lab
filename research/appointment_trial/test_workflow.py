"""End-to-end rehearsal limited to the three development labels in registry.DEVELOPMENT."""

from copy import deepcopy
import csv
from io import StringIO
import json
import sqlite3
from zipfile import ZipFile

import pytest

from . import archive, cases, journal, registry, runner, statistics


def rehearsal():
    raw = registry.encode(registry.DEVELOPMENT)
    return registry.Registration(raw, registry.sha(raw), registry.digest(registry.sources()), True)


def forbid(*args, **kw):
    pytest.fail("Unexpected call in this phase")


def quiet(*args):
    pass


def _trial(folder):
    reg = rehearsal()
    code, a = runner.run(reg, folder, plan_only=True, progress=quiet)
    assert code == 3 and a["stage"] == "sealed"
    code, b = runner.run(reg, folder, resume=True, seal=a["seal"], progress=quiet)
    assert code == 0 and b["primary"] is None
    return folder / "trial.zip", reg, a["seal"]


def test_two_phase_observation_barrier_and_resume(tmp_path, monkeypatch):
    reg = rehearsal()
    folder = tmp_path / "partial"
    seen = []
    count = []
    solve, pick = cases.solver.decide, cases.choice.decide

    def guarded(problem):
        assert set(problem) == set("jobs staff prior locked cut horizon absent extra change_fee queue_fee late_pct".split())
        count.append(registry.digest(problem))
        return solve(problem)

    def public(problem, routes, *, delay, fee, rule):
        assert set(routes) == {"candidate", "reference", "baseline", "p07"}
        assert registry.digest(problem) == count[-1]
        seen.append((delay, fee, rule))
        return pick(problem, routes, delay=delay, fee=fee, rule=rule)

    with monkeypatch.context() as m:
        m.setattr(cases.solver, "decide", guarded)
        m.setattr(cases.api, "decide", forbid)
        m.setattr(cases.choice, "decide", public)
        for name in ("score", "assemble", "audit"):
            m.setattr(cases.api, name, forbid)
        m.setattr(statistics.Totals, "finish", forbid)
        status, partial = runner.run(reg, folder, plan_only=True, limit=1)
        assert (status, partial) == (3, {"stage": "planning", "completed": 1})
        assert len(count) == 1
        with pytest.raises(ValueError):
            runner.run(reg, folder, resume=True, seal="0" * 64)
        with pytest.raises(FileExistsError):
            runner.run(reg, folder, plan_only=True)
        status, closed = runner.run(reg, folder, resume=True, plan_only=True)
        assert status == 3 and closed["stage"] == "sealed"
        seal = closed["seal"]
        assert registry.valid_hash(seal)
        assert (status, closed) == runner.run(reg, folder, plan_only=True, resume=True)
        assert len(set(count)) == len(count) == 3
        assert seen == [(30, 14000, "R"), (30, 0, "R"), (60, 14000, "R")] * 3
    assert not (folder / "trial.zip").exists()
    monkeypatch.setattr(cases.api, "decide", forbid)
    monkeypatch.setattr(cases.solver, "decide", forbid)
    monkeypatch.setattr(cases.solver, "milp", forbid)
    monkeypatch.setattr(cases.solver, "linprog", forbid)
    monkeypatch.setattr(cases.choice, "decide", forbid)
    monkeypatch.setattr(cases.choice, "choose", forbid)
    with pytest.raises(ValueError):
        runner.run(reg, folder, resume=True, seal="0" * 64)
    with monkeypatch.context() as m:
        m.setattr(statistics.Totals, "finish", forbid)
        m.setattr(statistics, "observations", forbid)
        code, partial = runner.run(reg, folder, resume=True, seal=seal, limit=1)
        assert code == 3 and partial == {"stage": "grading", "completed": 1}
    with pytest.raises(ValueError):
        runner.run(reg, folder, resume=True, plan_only=True)
    assert not (folder / "trial.zip").exists()
    status, done = runner.run(reg, folder, resume=True, seal=seal)
    assert status == 0 and done["stage"] == "complete" and done["seal"] == seal
    path = folder / "trial.zip"
    fingerprint = registry.sha(path.read_bytes())
    with pytest.raises(ValueError):
        runner.run(reg, folder, resume=True, seal=seal)
    assert registry.sha(path.read_bytes()) == fingerprint
    monkeypatch.setattr(cases.api, "assemble", forbid)
    monkeypatch.setattr(cases.api, "score", forbid)
    with ZipFile(path) as z:
        summary = archive._verify(z, reg, seal)
        assert summary["primary"] is None
        assert summary["count"] == 3
        table = list(csv.DictReader(StringIO(z.read("observations.csv").decode())))
        assert len(table) == 12
        amounts = []
        for row in table:
            w = json.loads(z.read(archive.name(int(row["index"]))))
            r = w["record"]
            # Independent simple cash and cohort arithmetic, no scoring helper.
            values = []
            for k in (row["selected"], "reference"):
                jobs = r["methods"][k]["items"]
                cash = sum(j["gross"] - j["late_fee"] - j["owner_fee"] - j["change_fee"]
                           - j["queue_fee"] for j in jobs)
                bad = sum(j["start"] is None or j["start"] > j["appointment"] + int(row["delay"])
                          for j in jobs if j["booked"] is not None and j["phase"] == "pending")
                values.append(cash - bad * int(row["fee"]))
            assert int(row["d_utility"]) == values[0] - values[1]
            if row["policy"] == "R30":
                amounts.append(values[0] - values[1])
        assert sum(amounts) == summary["policies"]["R30"]["d_utility"]["sum"]
    # A rehearsal cannot be promoted to confirmation through the public verifier.
    with pytest.raises(ValueError):
        archive.inspect_archive(path, (reg.h, reg.c, seal))


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return _trial(tmp_path_factory.mktemp("bundle") / "out")


def test_rehashed_lie_cannot_pass_and_seal_is_external(bundle, tmp_path):
    original, reg, seal = bundle
    with ZipFile(original) as z:
        with pytest.raises(ValueError):
            archive._verify(z, reg, "0" * 64)
        payload = {name: z.read(name) for name in z.namelist()}
    name = archive.name(0)
    w = json.loads(payload[name])
    r = w["record"]
    falsified = deepcopy(w)
    falsified["record"]["methods"]["candidate"]["score"] += 1
    with pytest.raises(ValueError):
        cases.readback(falsified, 0, r["seed"])
    falsified = deepcopy(w)
    falsified["choices"]["R30"]["gain"] = "-123"
    committed = dict(index=w["index"], seed=r["seed"], decisions=r["decisions"], proof=r["proof"],
                     diagnostics=r["diagnostics"], input_hash=r["input_hash"],
                     choices=falsified["choices"], visible_sha256=w["visible_sha256"], solver=w["solver"])
    falsified["commitment"] = registry.digest(committed)
    with pytest.raises(ValueError):
        cases.readback(falsified, 0, r["seed"])
    # Rehash both an altered CSV and its manifest. Verify against the ledgers instead.
    changed = tmp_path / "changed.zip"
    payload["observations.csv"] += b"\n"
    manifest = json.loads(payload["manifest.json"])
    manifest["files"]["observations.csv"] = registry.sha(payload["observations.csv"])
    payload["manifest.json"] = registry.encode(manifest) + b"\n"
    with ZipFile(changed, "x") as z:
        files = {}
        for path, raw in payload.items():
            archive._add(z, files, path, raw)
    with ZipFile(changed) as z:
        with pytest.raises(ValueError, match="observations"):
            archive._verify(z, reg, seal)
    with ZipFile(changed, "a") as z:
        z.writestr("../unexpected", b"unexpected")
    with ZipFile(changed) as z:
        with pytest.raises(ValueError, match="thừa"):
            archive._verify(z, reg, seal)


def test_real_interrupt_no_duplicate_decision(tmp_path, monkeypatch):
    reg = rehearsal()
    folder = tmp_path / "interrupted"
    solve = cases.decision
    calls = []

    def counted(i, seed):
        calls.append((i, seed))
        return solve(i, seed)

    def interrupt(*args):
        raise KeyboardInterrupt()

    monkeypatch.setattr(cases, "decision", counted)
    with pytest.raises(KeyboardInterrupt):
        runner.run(reg, folder, plan_only=True, progress=interrupt)
    assert calls == [(0, registry.DEVELOPMENT[0])]
    assert runner.run(reg, folder, plan_only=True, resume=True)[1]["stage"] == "sealed"
    assert calls == list(enumerate(registry.DEVELOPMENT))


def test_ordinary_failure_is_terminal(tmp_path, monkeypatch):
    def fail(*args, **kw):
        raise RuntimeError("deliberate failure")

    monkeypatch.setattr(cases.solver, "decide", fail)
    folder = tmp_path / "failure"
    reg = rehearsal()
    with pytest.raises(RuntimeError):
        runner.run(reg, folder, plan_only=True)
    monkeypatch.setattr(cases.solver, "decide", forbid)
    with pytest.raises(ValueError, match="điều tra"):
        runner.run(reg, folder, plan_only=True, resume=True)


def test_exclusive_store_and_sequence_integrity(tmp_path):
    folder = tmp_path / "journal"
    with journal.session(folder, False, {}) as store:
        with pytest.raises(OSError):
            with journal.session(folder, True, {}):
                pytest.fail("two local owners")
        store.append(journal.PLAN, 0, {"test": 1})
        with pytest.raises(sqlite3.IntegrityError):
            store.append(journal.PLAN, 0, {"test": 2})
        assert store.load(journal.PLAN, 0) == {"test": 1}
        store.append(journal.PLAN, 2, {})
        with pytest.raises(ValueError):
            store.progress(3)
    with pytest.raises(ValueError):
        with journal.session(folder, True, {"different": 1}):
            pytest.fail("changed environment accepted")

def test_zip_hash_is_distinct_from_decision_seal(bundle, monkeypatch):
    from .__main__ import main
    path, reg, seal = bundle
    z = registry.sha(path.read_bytes())
    assert registry.archive_hash(path) == registry.archive_hash(path, z) == z
    assert len({z, reg.h, reg.c, seal}) == 4
    with pytest.raises(ValueError, match="ZIP"):
        registry.archive_hash(path, seal)
    monkeypatch.setattr(runner, "verify", forbid)
    assert main(["verify", str(path), "--sha256", reg.h, "--code", reg.c,
                 "--seal", seal, "--zip-sha256", seal]) == 1

def test_altered_journal_stops_before_result_reads(tmp_path):
    folder = tmp_path / "broken"
    with journal.session(folder, False, {}) as store:
        store.append(journal.PLAN, 0, {"simulated": True})
        store.append(journal.SEAL, 0, "a" * 64)
        store.append(journal.SCORED, 0, {"unread": True})
        with store.db:
            store.db.execute("UPDATE log SET body=? WHERE stage=?", (b"damaged", journal.SCORED))
    with journal.session(folder, True, {}) as recovered:
        with pytest.raises(ValueError, match="đứt đoạn"):
            recovered.progress(1)


def test_one_thread_source_signature_is_lf_normalized():
    import hashlib
    with registry.one_thread() as env:
        assert env["solver_threads"] == 1 and all(t == 1 for _, t in env["pools"])
    sources = registry.sources()
    assert len(sources) >= 35
    assert "research/appointment_trial/PROTOCOL.md" in sources
    assert "research/shift_assignment/market.py" in sources
    assert "quality/appointment_cost/choice.py" in sources
    for name in sources:
        raw = (registry.BASE / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == sources[name]
