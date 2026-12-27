"""Development-only tests. No trial inputs, schedules or live lock are opened."""
import gzip
from copy import deepcopy
from itertools import combinations
import json
from math import comb, fsum
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from . import ARMS, AUX, CAL, C, EL, EPS, FAMILIES, N, R, SIZE
from . import batch, calibration, evaluate, generator, record, seal, solver, statistics as stats
from .__main__ import main
from .provenance import __main__ as provenance
from studies.capital import api as old
from research.reserve_design import design
from quality.reserve_portability import compare as development

DRY = seal.HERE/"dry"


@pytest.fixture()
def tmp():
    with TemporaryDirectory(dir=seal.HERE) as path:
        yield Path(path)


def sample(i=1):
    return seal.parse(gzip.decompress(batch.path_for(DRY, i).read_bytes()))


@pytest.fixture(scope="module")
def native():
    # Check every decision against the archive and retain all native floats
    # for exact order, provenance and re-computation checks on this runtime.
    return development.run(4201)[0]


def test_public_generation_and_scoring_match_p04_without_cross_stream_access():
    for seed in (4201, 4205, 4210):
        world, truth = old.make_world(N, seed)
        data, tag = generator.prepare(seed)
        development.check_inputs(seed, tag, sample(seed-4200)["body"]["input_hash"])
        assert data == old.model.generate(world, {})
        hot, current, wide = generator.economic(seed)
        assert hot == int(truth["u"][0]*4)
        for field in current:
            np.testing.assert_allclose(current[field], truth[field], atol=1e-14, rtol=0)
        assert not np.array_equal(current["demand"], wide["demand"])


def test_independent_design_ladder_and_decision(monkeypatch, native):
    b = native["body"]
    data, _ = generator.prepare(4201)
    safe, paths = design.solve_grid(data)
    legacy = [safe, *paths["scalar"], *paths["conditional"]]
    for plan, proposal in zip(legacy, b["plans"], strict=True):
        assert plan.key == proposal["key"] and list(plan.picks) == proposal["picks"]
        assert abs(plan.value-proposal["plan_value_k"]) <= EPS
    draws = generator.draws(4201, "calibration").demand
    chosen, trace = design.choose(data, safe, paths, draws)
    for key in FAMILIES:
        assert b["selected"][key] == list(chosen[key])
        assert trace[key]["counts"] == b["calibration"]["05"][key]["counts"]
    monkeypatch.setattr(solver, "solve", lambda *_: pytest.fail("audit solved a policy"))
    assert not record.audit(native)


def test_temporal_order(monkeypatch, native):
    b = native["body"]
    events = []
    def track(module, name, label):
        original = getattr(module, name)
        def call(*args, **kwargs):
            events.append(label if name != "draws" else args[1])
            return original(*args, **kwargs)
        monkeypatch.setattr(module, name, call)
    def archived(data):
        events.append("solve")
        assert set(data) == {"profiles","offers","capital_cap","loss_cap","region_cap","reviews"}
        return b["plans"], {k: b["selected"][k] for k in record.HISTORY}
    monkeypatch.setattr(solver, "solve", archived)
    track(generator, "draws", None)
    track(generator, "economic", "economic")
    track(calibration, "calibrate", "choose")
    track(evaluate, "score", "score")
    body = record.create(4201, 1, b["previous"])
    assert body == b
    assert events == ["solve","calibration","choose","event","diagnostic","economic","score"]


def test_exact_binomial_thresholds_and_stopping():
    for level, c in zip(("02","03","04","05"), (11,19,28,37)):
        p = int(level)
        assert calibration.cutoff(level) == c
        weight = lambda j: comb(CAL,j)*p**j*(100-p)**(CAL-j)
        mass = sum(weight(i) for i in range(c+1))
        assert 40*mass <= 100**CAL < 40*(mass+weight(c+1))
    plans = [dict(key=k, picks=[i], plan_value_k=0.) for i,k in enumerate(solver.KEYS)]
    counts = dict(scalar=[37,38],conditional=[38])
    traces, selected = calibration.decide(plans, counts)
    assert selected["scalar"] == [1] and selected["conditional"] == [0]
    assert selected["scalar_04"] == [0]
    assert traces["05"]["scalar"]["passed"] == 1
    for bad in ([37], [38,0], [True,38], [1025], [-1]):
        with pytest.raises(ValueError):
            calibration.decide(plans, dict(counts, scalar=bad))


def test_gates_with_hand_constructed_events_only():
    samples = lambda k: [1]*k+[0]*(SIZE-k)
    positive = [.1, .2]*(SIZE//2)
    both = {k: samples(38) for k in FAMILIES}
    assert stats.gates(both, positive, "trial")["passed"]
    blocked = stats.gates(dict(both, conditional=samples(39)), positive, "trial")
    assert blocked["economic"]["status"] == "NOT_OPENED" and not blocked["passed"]
    assert stats.gates(both, [1.]*SIZE, "trial")["economic"]["status"] == "ZERO_VARIANCE"
    assert not stats.gates(both, [-x for x in positive], "trial")["passed"]
    assert stats.gates(both, positive, "dry")["risk"]["status"] == "DISABLED"
    assert stats.describe([8.,-8.]*5 + [1.]*(SIZE-10))["trimmed_mean"] == 1.
    with pytest.raises(ValueError):
        stats.gates({k: [0] for k in FAMILIES}, [1.], "trial")
    with pytest.raises(ValueError):
        stats.gates(dict(both, scalar=[False]*SIZE), positive, "trial")


def test_single_draw_against_scalar_all_hot_oracle():
    for i in range(1, 11):
        b = sample(i)["body"]
        data, _ = generator.prepare(b["seed"])
        rng = np.random.default_rng([b["seed"], 106, 2])
        z = rng.standard_normal()
        noise = rng.standard_normal(N)
        w = np.exp(max(.095*z,.15*z) + .27*noise - .27**2/2).clip(.3, 2)
        for key in ARMS:
            deficits = []
            for h in range(4):
                y = [0.]*4
                for j in b["selected"][key]:
                    o = data["offers"][j]
                    if o["action"] == "review":
                        continue
                    r, idx = o["region"], o["id"]
                    size = o["limit"]-data["profiles"][idx]["old"]
                    drawn = size*o["q"]*min(1., o["u"]*w[idx]*(1.45 if r == h else 1.20))
                    y[r] += .12*(drawn + .31*(size-drawn))
                deficits.append(max(fsum(y)-C, sum(max(0., k-R) for k in y)))
            assert int(max(deficits) > EPS) == b["methods"][key]["event"]


def test_auxiliary_ledger_by_enumerating_hot_sets():
    rows = [dict(id=r, region=r, action="low", u=.45+.06*r, q=.62, limit=amount,
                 pd=.02+.003*r, lgd=.52)
            for r, amount in enumerate((550000.,620000.,480000.,515000.))]
    data = dict(offers=rows, profiles=[dict(old=0.) for _ in rows])
    demand = np.array([[.3,.3,.3,.3], [1., .8, .85, .9], [1.4,.9,1.6,1.2], [2.,2.,2.,2.]])
    defaults = np.array([[.4]*4,[1.]*4,[1.8]*4,[1.2]*4])
    regional = np.full_like(demand, .3)
    draws = generator.Draws(*(np.tile(a, (AUX//4, 1)) for a in (demand,defaults,regional)))
    observed = evaluate.Exposure(data, [0,1,2,3]).diagnostic(draws)
    def raw(w, pd, n_hot=1, cap_factor=1., use=1.):
        candidates = []
        for hot in combinations(range(4), n_hot):
            y, el = [], 0.
            for r, o in enumerate(rows):
                amount = o["limit"]
                draw = amount*o["q"]*min(1., w[r]*use*o["u"]*(1.45 if r in hot else 1.20))
                ead = draw+.31*(amount-draw)
                el += min(o["pd"]*pd[r],1.)*o["lgd"]*ead
                y.append(.12*ead)
            candidates.append([max(sum(y)-C*cap_factor, sum(max(0., v-R*cap_factor) for v in y)),
                               sum(y), el, *y])
        return np.max(candidates, axis=0)
    matrix = np.array([raw(w,pd) for w,pd in zip(demand,defaults)])
    for pos, key, bound in [(0,"union",0.),(1,"total",C),(2,"el_over",EL)]:
        assert observed[key] == (AUX//4)*sum(matrix[:,pos]-bound > EPS)
    assert observed["regions"] == ((matrix[:,3:]-R > EPS).sum(axis=0)*(AUX//4)).tolist()
    assert observed["shortfall_k"] == pytest.approx(matrix[:,0].mean(), abs=EPS)
    assert observed["slack_k"] == pytest.approx(np.maximum(0., C-matrix[:,1]).mean(), abs=EPS)
    assert observed["es95_k"] == pytest.approx(max(matrix[:,0]), abs=EPS)
    for key, kwargs in [("double_hot",dict(n_hot=2)), ("correlated",{}),
                        ("lower_caps",dict(cap_factor=.95)), ("more_use",dict(use=1.1))]:
        d = regional if key == "correlated" else demand
        assert observed[key] == (AUX//4)*sum(raw(w,p,**kwargs)[0] > EPS for w,p in zip(d,defaults))


@pytest.mark.parametrize("field", [
    "lower_value","empty","price","upper","status","schedule","count","event","fee","el","diagnostic"])
def test_tamper_after_rehash(field):
    env = sample()
    b = env["body"]
    plan = b["plans"][3]
    if field == "lower_value":
        plan["plan_value_k"] -= .01
    elif field == "empty":
        plan["picks"] = []
    elif field == "price":
        plan["prices"][2] = -1.
    elif field == "upper":
        plan["upper_k"] += 1
    elif field == "status":
        plan["status"] = "TIME_LIMIT_FEASIBLE"
    elif field == "schedule":
        b["calibration"]["05"]["conditional"]["passed"] = 0
    elif field == "count":
        for level in b["calibration"].values():
            level["scalar"]["counts"][0] += 1
    elif field == "event":
        b["methods"]["conditional"]["event"] ^= 1
    elif field == "fee":
        b["methods"]["conditional"]["worlds"]["base"]["fee_k"] += 1.
    elif field == "el":
        b["methods"]["scalar"]["wide"]["reversal"]["el_k"] = 0.
    elif field == "diagnostic":
        b["methods"]["conditional"]["diagnostic"]["regions"][0] += 1
    b["plans_hash"] = seal.stamp(b["plans"])
    env["sha256"] = seal.stamp(b)
    assert record.audit(env)


def test_lock_bytes_and_duplicate_cli_options(tmp, capsys):
    # Exercise freeze with the public development commitment only, outside the live lock path.
    commitment = seal.digest(seal.line(list(range(4201,4211))))
    path = tmp/"dry_mock.json"
    a = seal.freeze(commitment, path)
    assert a == seal.verify_freeze(a["lock_sha256"], path)
    with pytest.raises(FileExistsError):
        seal.freeze(commitment, path)
    with pytest.raises(ValueError):
        seal.verify_freeze("c"*64, path)
    with pytest.raises(ValueError):
        seal.open_plan(path, commitment)
    for raw in (b"[4201]", b"[4201]\r\n", b"[true, 1]\n", b'{"x":1,"x":2}\n'):
        with pytest.raises(ValueError):
            seal.parse(raw)
    assert main(["dry-run","--out",str(tmp/"a"),"--out="+str(tmp/"b")]) == 1
    assert "error" in json.loads(capsys.readouterr().out)
    assert not (tmp/"a").exists() and not (tmp/"b").exists()


def test_atomic_resume_and_corruption(tmp, monkeypatch):
    seeds, manifest = batch.dry_manifest(10)
    def feed(seed, index, previous):
        # Bind synthetic fixture records to this interpreter's dry-run manifest.
        # The actual chain from the archived environment is checked separately below.
        return dict(sample(index)["body"], previous=previous)
    monkeypatch.setattr(record, "create", feed)
    first = batch.run(tmp, seeds, manifest, 2)
    assert first["committed"] == 2 and not (tmp/"summary.json").exists()
    with pytest.raises(ValueError):
        batch.run(tmp, seeds, manifest, 1, "d"*64)
    orphan = tmp/"records"/".rdl106-crash.part"
    orphan.write_bytes(b"incomplete")
    last = batch.run(tmp, seeds, manifest, 8, first["tail_sha256"])
    assert last["complete"]
    direct = [stats.reduce_body(sample(i)["body"]) for i in range(1, 11)]
    expected, _ = stats.outputs(direct, manifest, last["tail_sha256"])
    assert (tmp/"summary.json").read_bytes() == seal.line(expected)
    assert (tmp/"scores.csv").read_bytes() == (DRY/"scores.csv").read_bytes()
    with pytest.raises(FileExistsError):
        batch.write_checkpoint(tmp, sample()["body"])
    path = batch.path_for(tmp, 2)
    path.write_bytes(batch.path_for(tmp, 3).read_bytes())
    with pytest.raises(ValueError):
        batch.run(tmp, seeds, manifest, 1)


def test_archived_chain_has_its_original_manifest():
    archive = seal.parse((DRY/"manifest.json").read_bytes())
    tail = seal.stamp(archive)
    assert archive["mode"] == "dry" and archive["n"] == 10
    assert archive["plan_sha256"] == seal.digest(seal.line(list(range(4201,4211))))
    lock = seal.lock_record(archive["plan_sha256"])
    lock["runtime"] = archive["runtime"]
    assert archive["lock_sha256"] == seal.digest(seal.line(lock))
    for index, seed in enumerate(range(4201, 4211), 1):
        env = sample(index)
        assert env["body"]["index"] == index and env["body"]["seed"] == seed
        assert env["body"]["previous"] == tail and env["sha256"] == seal.stamp(env["body"])
        tail = env["sha256"]
    report = seal.parse((DRY/"summary.json").read_bytes())
    assert report["manifest"] == archive and report["tail_sha256"] == tail
    assert all(g["status"] == "DISABLED" for g in report["gates"].values())
    direct = [stats.reduce_body(sample(i)["body"]) for i in range(1, 11)]
    observed, _ = stats.outputs(direct, archive, tail)
    if archive["runtime"] == seal.runtime():
        assert observed == report
    else:
        # CPython versions can differ by one final rounding step in statistics.stdev.
        for field, pair in observed["paired"].items():
            assert abs(pair["se"] - report["paired"][field]["se"]) < 1e-12
            pair["se"] = report["paired"][field]["se"]
        for field in ("sd", "se"):
            assert abs(observed["primary"][field] - report["primary"][field]) < 1e-12
            observed["primary"][field] = report["primary"][field]
        assert observed == report


def test_halt_is_sticky_and_interruption_is_resumable(tmp, monkeypatch):
    seeds, manifest = batch.dry_manifest(10)
    def interrupted(*args):
        raise KeyboardInterrupt()
    def halted(*args):
        raise ArithmeticError("bad certificate")
    monkeypatch.setattr(record, "create", interrupted)
    with pytest.raises(KeyboardInterrupt):
        batch.run(tmp, seeds, manifest, 1)
    assert not (tmp/"HALT.json").exists()
    monkeypatch.setattr(record, "create", halted)
    with pytest.raises(ArithmeticError):
        batch.run(tmp, seeds, manifest, 1)
    assert (tmp/"HALT.json").is_file()
    with pytest.raises(ValueError, match="halted"):
        batch.run(tmp, seeds, manifest, 1)


def test_all_origins_including_unexamined_plans_and_historical_names(monkeypatch, native):
    provenance.verify_review()
    monkeypatch.setattr(solver, "solve", lambda *_: pytest.fail("reused RDL-106 planner"))
    monkeypatch.setattr(solver.history, "plan", lambda *_: pytest.fail("reused history wrapper"))
    original = provenance.reconstruct(4201)
    assert seal.valid_hash(provenance.compare(native["body"], original))
    for idx in (21, 42):
        env = deepcopy(native)
        b = env["body"]
        family = "scalar" if idx == 21 else "conditional"
        assert len(b["calibration"]["05"][family]["counts"]) < 21
        # Feasible but unselected list after the first failure, consistent value and new hashes.
        b["plans"][idx].update(picks=[], plan_value_k=-.02*C)
        b["plans_hash"] = seal.stamp(b["plans"])
        env["sha256"] = seal.stamp(b)
        # This checks the exact boundary of the no-solve reviewer.
        assert record.audit(env) == []
        with pytest.raises(ValueError, match="origin mismatch grid"):
            provenance.compare(b, original)
    env = deepcopy(native)
    b = env["body"]
    assert b["selected"]["baseline"] != b["selected"]["scenario_v2"]
    for field in ("methods", "selected"):
        b[field]["baseline"] = b[field]["scenario_v2"]
    b["selected_hash"] = seal.stamp(b["selected"])
    env["sha256"] = seal.stamp(b)
    assert record.audit(env) == []
    with pytest.raises(ValueError, match="origin mismatch baseline"):
        provenance.compare(b, original)
    for label in ARMS[:5]:
        b = sample()["body"]
        b["selected"][label] = []
        with pytest.raises(ValueError, match="origin mismatch " + label):
            provenance.compare(b, original)
