"""Small exact allocations, full-day reconciliation and adversarial replay tests."""
from __future__ import annotations

import csv
import inspect
import json
import re
import subprocess
import sys
import zipfile
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from hashlib import sha256
from itertools import product
from statistics import mean, stdev

import numpy as np
import pytest

from . import archive, certificate, experiment, policy, report

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def saved(name):
    return json.loads((archive.OUT / name).read_bytes())


@lru_cache(None)
def allocate(workers, jobs):
    """Try every use (including idle) of each twenty-minute piece of each worker."""
    states = {(0, 0, 0)}
    for worker in workers:
        for _ in range(3):
            updated = states.copy()
            for done in states:
                for skill in range(3):
                    if worker in (skill, 3) and done[skill] < jobs[skill]:
                        nxt = list(done)
                        nxt[skill] += 1
                        updated.add(tuple(nxt))
            states = updated
    return 2000 * max(map(sum, states))


def tiny_exhaustive(history, staff):
    """No grid reduction, specialized-first rule or canonical staff tie assumed."""
    tables = {}
    for delta in range(-2, 3):
        table = [[0, 0, 0] for _ in range(10)]
        for skill, row in enumerate(history):
            for hour, value in enumerate(row):
                assert value % 20 == 0
                table[sorted((0, hour + delta, 9))[1]][skill] += value // 20
        tables[delta] = table
    outcomes = []
    by_count = {}
    for roster in product((0, 1), repeat=len(staff)):
        counts = tuple(sum(1 for s, a in zip(staff, roster) if s == k and a == 0)
                       for k in range(4))
        active = [tuple(sorted(s for s, a in zip(staff, roster) if 4*a <= h < 4*a + 6))
                  for h in range(10)]
        score = tuple(sum(allocate(w, tuple(j)) for w, j in zip(active, demand))
                      for demand in tables.values())
        assert by_count.setdefault(counts, score) == score
        outcomes.append((roster, counts, score))
    oracle = [max(v) for v in zip(*by_count.values())]
    original = experiment.model.fixed_shifts(staff)
    options = []
    for roster, counts, score in outcomes:
        regret = [v - x for v, x in zip(oracle, score)]
        changes = sum(a != b for a, b in zip(original, roster))
        options.append((max(regret), sum(regret), changes, counts, roster))
    winner = min(options)
    survivors = [len({o[3] for o in options if o[:n] == winner[:n]}) for n in (1, 2, 3)]
    return by_count, oracle, winner, survivors


@pytest.mark.parametrize("staff", [[], [3], [0, 1], [3, 0, 0, 2], [1, 0, 1, 3, 2, 3]])
def test_roster_tiny_exhaustive(staff):
    for history in (
        [[0]*10 for _ in range(3)],
        [[0]*5 + [20] + [0]*4 for _ in range(3)],
        [[20*((h*h + k*h + 3*k + 2) % 6) for h in range(10)] for k in range(3)],
    ):
        by_count, oracle, winner, survivors = tiny_exhaustive(history, staff)
        grid, table = policy.grid_scores(history, staff)
        assert {tuple(x): tuple(y) for x, y in zip(grid, table)} == by_count
        result = policy.optimize(history, staff)
        assert result["vectors"] == len(by_count)
        assert result["oracle_units"] == oracle
        assert result["early_counts"] == list(winner[3])
        assert result["shifts"] == list(winner[4])
        assert result["survivors"] == survivors


def test_roster_hand_example_and_precision():
    history = [[0]*5 + [20] + [0]*4 for _ in range(3)]
    grid, table = policy.grid_scores(history, [3])
    assert grid.tolist() == [[0, 0, 0, 0], [0, 0, 0, 1]]
    assert table.tolist() == [[0, 6000, 6000, 6000, 6000], [6000, 6000, 6000, 0, 0]]
    assert policy.optimize(history, [3])["shifts"] == [1]
    history[0][0], history[0][1], history[0][2] = .01, .29, .70
    history[0][7:] = [1.25, 2.01, .03]
    units = policy.integer_history(history)
    assert policy.shift(units, -2)[0][0] == 100
    assert policy.shift(units, 2)[0][9] == 329
    assert policy.grid_scores([[1_000_000]*10 for _ in range(3)], [0, 1, 2, 3])[1].max() == 144000


@pytest.mark.parametrize("value", [False, "0", None, -1, .011, 1_000_001, float("inf"), float("nan")])
def test_roster_bad_history(value):
    history, staff = experiment.public_inputs()
    history[1][2] = value
    with pytest.raises(ValueError):
        policy.optimize(history, staff)


def test_roster_bad_shapes_and_staff():
    history, _ = experiment.public_inputs()
    for table, staff in (([], []), ([[]]*3, []), (history, [True]), (history, [4]),
                         (history, [-1]), (history, [1]*18), (history, None)):
        with pytest.raises(ValueError):
            policy.optimize(table, staff)
    for d in (-3, 3, 1., True):
        with pytest.raises(ValueError):
            policy.shift(policy.integer_history(history), d)


def test_roster_policy_is_blind_and_reproducible(monkeypatch):
    assert tuple(inspect.signature(policy.optimize).parameters) == ("history", "staff")
    monkeypatch.setattr(experiment, "make_world", lambda *_: pytest.fail("day opened before plan"))
    monkeypatch.setattr(experiment.model, "generate", lambda *_: pytest.fail("saw cases"))
    assert experiment.plan() == saved("plans.json")


def test_roster_full_grid_and_pooled_lower_bound():
    history, staff = experiment.public_inputs()
    p = saved("plans.json")
    grid, scores = policy.grid_scores(history, staff)
    other, verified = certificate.cuts([17]*4, p["history_units"])
    assert scores.shape == (104976, 5)
    assert np.array_equal(grid, other[::-1])
    assert np.array_equal(scores, verified[::-1])
    # Forget skills. Even these 69 looser staffing envelopes cannot improve the minimax loss.
    bounds = []
    examples = [(5, 9, 10, 17), (0, 4, 9, 17), (0, 0, 2, 15), (0, 0, 0, 6), (0, 0, 0, 6)]
    for j, d in enumerate(range(-2, 3)):
        loads = [0]*10
        for h, column in enumerate(zip(*p["history_units"])):
            loads[min(9, max(0, h+d))] += sum(column)
        def pooled(n):
            workers = [n]*4 + [68]*2 + [68-n]*4
            return sum(min(w*6000, load) for w, load in zip(workers, loads))
        upper = list(map(pooled, range(69)))
        row, = np.flatnonzero((grid == examples[j]).all(axis=1))
        assert max(upper) == p["oracle_units"][j] == scores[row, j]
        assert upper[27] == p["policies"]["balanced"]["coverage_units"][j]
        bounds.append([max(upper)-u for u in upper])
    losses = list(map(max, zip(*bounds)))
    assert min(losses) == 155520 and losses.count(155520) == 1 and losses[27] == 155520
    assert min(bounds[0][:27]) == 170928 and min(bounds[3][27:]) == 155520
    assert p["survivors"] == [656, 600, 84]


def test_roster_tie_and_certificate_corruption():
    history, staff = experiment.public_inputs()
    p = saved("plans.json")
    assert certificate.verify(p, history, staff)
    for key, bad in [("scale", True), ("oracle_units", [0]*5), ("survivors", [656, 600, 85])]:
        with pytest.raises(ValueError):
            certificate.verify({**p, key: bad}, history, staff)
    # Swap two specialists of the same type and the same initial shift. No KPI or move count changes.
    q = deepcopy(p)
    s = q["policies"]["balanced"]["shifts"]
    assert s[1] == 0 and s[25] == 1
    s[1], s[25] = s[25], s[1]
    with pytest.raises(ValueError, match="noncanonical"):
        certificate.verify(q, history, staff)
    # A feasible schedule can be reported with all its own correct numbers and still fail minimax.
    with pytest.raises(ValueError, match="minimax"):
        q["policies"]["balanced"] = q["policies"]["fixed"]
        certificate.verify(q, history, staff)


def test_roster_minutes_do_not_rank_deadlines():
    history = [[0]*10 for _ in range(3)]
    history[0][3], history[0][6] = 60, 30
    _, scores = policy.grid_scores(history, [0])
    assert scores[:, 2].tolist() == [3000, 6000]  # late, then early
    jobs = [dict(id=i, skill=0, minutes=m, release=t, due=t+60)
            for i, (m, t) in enumerate([(60, 180), (15, 360), (15, 360)])]
    data = dict(staff=[0], jobs=jobs, rework_delay=12)
    assert [experiment.queueing.simulate(data, [a], "edf")["on_time"] for a in (1, 0)] == [2, 1]


def test_roster_delayed_repeat_and_censored_wait():
    jobs = [dict(id=i, skill=0, minutes=10, release=t, due=600)
            for i, t in enumerate((590, 599))]
    data = dict(staff=[3], jobs=jobs, rework_delay=12, long_wait=120)
    revealed = []
    def reveal(i):
        revealed.append(i)
        return True
    result = experiment.queueing.simulate(data, [1], "edf", reveal)
    assert revealed == [0] and result["queue"] == [0, 1] and result["rework"] == [0]
    assert result == experiment.minute_replay(data, [1], "edf", lambda _: True)
    metrics = experiment.ledger(data, result)
    assert metrics["on_time"] == metrics["repeat_done"] == 0
    assert metrics["repeat_required"] == 1 and metrics["backlog"] == 2
    assert metrics["p50_wait_min"] == .5 and metrics["p95_wait_min"] == .95


def test_roster_unauthorized_future_does_not_change_prefix():
    # Alter only jobs released strictly after t or repeats first discovered after t.
    data, draws = experiment.day(2201, 0)
    changed = deepcopy(data)
    for j in changed["jobs"]:
        if j["release"] > 125:
            j["due"] = j["release"] + 1
            j["minutes"] = 10
    for policy_data in saved("plans.json")["policies"].values():
        shifts = policy_data["shifts"]
        before = experiment.queueing.simulate(data, shifts, "edf", lambda i: draws[i] < .16)
        known = {r["id"] for r in before["rows"] if r["attempt"] == 0 and r["end"] <= 125}
        after = experiment.queueing.simulate(changed, shifts, "edf",
                    lambda i: (draws[i] < .16) if i in known else (draws[i] >= .16))
        assert [r for r in before["rows"] if r["start"] <= 125] == [
            r for r in after["rows"] if r["start"] <= 125]
        assert before["rows"] != after["rows"]


def test_roster_minute_replay_catches_agreeing_bad_heap(monkeypatch):
    data, draws = experiment.day(2201, -2)
    shifts = saved("plans.json")["policies"]["balanced"]["shifts"]
    with zipfile.ZipFile(archive.OUT / "traces.zip") as z:
        altered = json.loads(z.read("-2/2201/balanced.json"))
    altered["trace"]["rows"].reverse()
    monkeypatch.setattr(experiment.queueing, "simulate", lambda *args: altered["trace"])
    with pytest.raises(ValueError, match="wrong EDF order"):
        experiment.evaluate(data, draws, shifts, 2201, -2, "balanced", altered)


def test_roster_posthoc_examples_from_readme():
    observed = {k: archive.one(2209, -2, k) for k in experiment.LABELS}
    assert [r["on_time"] for r in observed.values()] == [718, 331, 618]
    assert observed["fixed"]["service_min"] == observed["roster"]["service_min"] == 22683
    data, _ = experiment.day(2211, 2)
    row = archive.one(2211, 2, "balanced", full=True)
    assert (row["on_time"], row["late_completed"], row["backlog"], row["p95_wait_min"],
            row["long_wait_count"]) == (450, 2, 298, 50., 0)
    trace = row["trace"]
    last = {j["id"] for j in data["jobs"] if j["release"] >= 540}
    impossible = {j["id"] for j in data["jobs"] if j["release"] + j["minutes"] > 600}
    backlog = set(trace["queue"])
    untouched = set(range(750)) - {r["id"] for r in trace["rows"]}
    assert impossible <= untouched <= backlog
    assert (len(impossible), len(last), len(last & backlog), len(untouched)) == (132, 317, 292, 280)
    assert row["repeat_required"] - row["repeat_done"] == len(backlog - untouched) == 18


def test_roster_rejects_altered_traces_and_labels():
    data, draws = experiment.day(2201, -2)
    shifts = saved("plans.json")["policies"]["balanced"]["shifts"]
    args = data, draws, shifts, 2201, -2, "balanced"
    with zipfile.ZipFile(archive.OUT / "traces.zip") as z:
        raw = z.read("-2/2201/balanced.json")
    entry = archive.strict_envelope(raw)
    with pytest.raises(ValueError):
        archive.strict_envelope(raw + b" ")
    row, _ = experiment.evaluate(*args, entry)
    assert row["on_time"] == 681 and row["trace_sha256"] == experiment.digest(experiment.dump(entry["trace"]))
    for path, new in [
        (("seed",), 2202), (("delta",), 0), (("policy",), "fixed"), (("shifts", 0), True),
        (("trace", "rows", 0, "start"), 599), (("trace", "rows", 0, "attempt"), False),
        (("trace", "queue"), [1]), (("trace", "rework"), []), (("trace", "on_time"), 682),
        (("trace", "rows"), entry["trace"]["rows"][::-1]),
    ]:
        invalid = deepcopy(entry)
        obj = invalid
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = new
        with pytest.raises(ValueError):
            experiment.evaluate(*args, invalid)


def test_roster_all_rows_and_pairing():
    summary = saved("summary.json")
    plans = saved("plans.json")
    manifest = saved("manifest.json")
    assert summary["legacy"] == {"compared": 80, "identical": 80, "differences": []}
    with (archive.OUT / "days.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    lookup = {(int(r["delta"]), int(r["seed"]), r["policy"]): r for r in rows}
    assert len(rows) == len(lookup) == 300
    content = sha256()
    with zipfile.ZipFile(archive.OUT / "traces.zip") as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 300
        for name in z.namelist():
            raw = z.read(name)
            packet = json.loads(raw)
            content.update(name.encode("ascii") + b"\0" + sha256(raw).digest())
            d, seed, label = packet["delta"], packet["seed"], packet["policy"]
            r = lookup[d, seed, label]
            assert r["notice"] == packet["notice"] == NOTICE
            assert packet["shifts"] == plans["policies"][label]["shifts"]
            assert sum(int(r[k]) for k in ("on_time", "backlog", "late_completed")) == 750
            assert int(r["service_min"]) <= 360*68
            assert int(r["repeat_done"]) <= int(r["repeat_required"])
            assert len(packet["trace"]["queue"]) == int(r["backlog"])
            assert packet["trace"]["on_time"] == int(r["on_time"])
    assert content.hexdigest() == manifest["members_sha256"]
    for delta in range(-2, 3):
        result = summary["scenarios"][str(delta)]
        for seed in range(2201, 2221):
            assert len({lookup[delta, seed, s]["input_sha256"] for s in experiment.LABELS}) == 1
        for left, right in report.PAIRS:
            pair = result["contrasts"][left + "_minus_" + right]
            diff = [int(lookup[delta, i, left]["on_time"]) - int(lookup[delta, i, right]["on_time"])
                    for i in range(2201, 2221)]
            half = 2.093024054408263 * stdev(diff) / (20**.5)
            assert pair["mean"]["on_time"] == mean(diff)
            assert pair["descriptive_t95"] == [round(mean(diff)+s*half, 6) for s in (-1, 1)]
            assert (pair["wins"], pair["ties"], pair["losses"]) == (
                sum(d > 0 for d in diff), diff.count(0), sum(d < 0 for d in diff))
            assert (pair["min"], pair["max"]) == (min(diff), max(diff))
    assert summary["sensitivity"]["balanced"]["worst_mean"] == 468.6


def test_roster_reporting_flags_changes():
    with (archive.OUT / "days.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        r["delta"], r["seed"] = int(r["delta"]), int(r["seed"])
    rows[0]["trace_sha256"] = "0"*64
    delta = report.compare_old(rows)
    assert delta["identical"] == 79
    assert list(delta["differences"][0]["fields"]) == ["trace_sha256"]
    with pytest.raises(ValueError, match="incomplete"):
        report.summarize([rows[1], *rows[1:]])
    rows[0]["input_sha256"] = "0"*64
    with pytest.raises(ValueError, match="unpaired"):
        report.summarize(rows)


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "research.roster_balance", *args],
                          cwd=experiment.ROOT, text=True, encoding="utf-8", capture_output=True)


def test_roster_cli_case():
    result = cli("--case", "2201", "-2", "balanced", "--full")
    out = json.loads(result.stdout)
    assert result.returncode == 0 and out["ok"] and out["notice"] == NOTICE
    assert out["trace"]["on_time"] == out["on_time"] == 681
    assert out["shifts"] == saved("plans.json")["policies"]["balanced"]["shifts"]


def test_roster_cli_rejects_invalid_and_overwrite():
    from .__main__ import run
    for args in (["--case", "0", "0", "fixed"], ["--case", "2201", "3", "balanced"],
                 ["--case", "2201", "0", "unknown"], ["--record"]):
        with pytest.raises(ValueError):
            run(args)
    for args in (["--plan", "--full"], ["--plan", "--plan"], ["--check", "--record"]):
        with pytest.raises(SystemExit) as exitcode:
            run(args)
        assert exitcode.value.code == 2


def test_roster_cli_replay_all():
    result = cli("--check")
    assert result.returncode == 0, (result.stdout, result.stderr)
    out = json.loads(result.stdout)
    assert out["ok"] and out["verified_traces"] == 300 and out["legacy_matches"] == 80
    assert out["mean_by_delta"]["-2"] == {"balanced": 686.15, "fixed": 734.10, "roster": 454.15}


def test_roster_published_numbers():
    """Read the five Vietnamese tables and compare them with the checked evidence."""
    text = (archive.HERE / "README.md").read_text(encoding="utf-8")
    assert NOTICE in text
    for link in re.findall(r"\]\(([^)]+?)\)", text):
        assert (archive.HERE / link).is_file()
    tables = [[list(map(str.strip, line.strip("|").split("|")))
               for line in section.splitlines()[2:]]
              for section in text.split("\n\n") if section.startswith("|")]
    assert list(map(len, tables)) == [3, 15, 5, 3, 7]
    labels = ("fixed", "roster", "balanced")
    plans = saved("plans.json")
    summary = saved("summary.json")

    def number(s):
        return Decimal(s.strip("*").replace(".", "").replace(",", ".").replace("−", "-"))

    def rounded(x):
        return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    for row, key in zip(tables[0], labels):
        a = plans["policies"][key]
        assert list(map(int, row[1].split(","))) == a["early_counts"]
        assert list(map(int, row[2].split("+"))) == [a["shifts"].count(i) for i in (0, 1)]
        assert int(row[3]) == a["changed_staff"]
    for idx, row in enumerate(tables[1]):
        key = labels[idx % 3]
        delta = str(int(number(row[0])))
        metrics = summary["scenarios"][delta]["policies"][key]["mean"]
        assert list(map(number, row[2:])) == [rounded(metrics[m]) for m in experiment.METRICS[:6]]
    for row in tables[2]:
        d = str(int(number(row[0])))
        comparisons = summary["scenarios"][d]["contrasts"]
        for j, (left, right) in enumerate(report.PAIRS):
            a = comparisons[left + "_minus_" + right]
            score, triple = row[j+1].split(" · ")
            assert rounded(a["mean"]["on_time"]) == number(score)
            assert list(map(int, triple.split("/"))) == [a[k] for k in ("wins", "ties", "losses")]
            if j == 0:
                assert list(map(number, row[4][1:-1].split()[::2])) == list(map(rounded, a["descriptive_t95"]))
                assert int(number(row[5].split()[0])) == a["min"]
                assert str(a["worst_seeds"][0]) in row[5]
    for k, row in zip(labels, tables[3]):
        sensitivity = summary["sensitivity"][k]
        assert number(row[1].split()[0]) == rounded(sensitivity["worst_mean"])
        assert number(row[3]) == rounded(sensitivity["equal_weight_mean"])
        low, d, seeds = min((v["policies"][k]["min_on_time"], int(d), v["policies"][k]["worst_seeds"])
                            for d, v in summary["scenarios"].items())
        assert int(row[2].split()[0]) == low and str(seeds[0]) in row[2]
        assert number(row[2].split()[-1][:-1]) == d
    for idx, row in enumerate(tables[4]):
        for j, k in enumerate(labels):
            a = plans["policies"][k]
            if idx < 5:
                assert number(row[1])*100 == plans["oracle_units"][idx]
                assert number(row[3+j])*100 == a["regret_units"][idx]
            else:
                assert number(row[3+j])*100 == a[("max", "sum")[idx-5] + "_regret_units"]
