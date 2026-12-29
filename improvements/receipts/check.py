from itertools import combinations, permutations
from random import Random
import pytest
from .stream import Event, Batch, generate, batches, MODES
from .decision import forced, economical, objective, propose, METHODS
from .audit import ledger, schedule, audit_clock, evaluate
from .study import parameters, run_week, keys


def event(i, t, kind="order", ref=0):
    return Event(i, kind, 0, "VND", 80000, t, t, "pos", ref)


def test_intersection_brute_force():
    r = Random(49397)
    for n in range(1, 7):
        for _ in range(100):
            a = sorted(r.randrange(30) for _ in range(n))
            b = sorted(x+r.randrange(16) for x in a)
            os = [event(i, x) for i, x in enumerate(a)]
            ps = [event(i+n, x, "pay") for i, x in enumerate(b)]
            possible = [{(i, j) for i, j in enumerate(perm)}
                        for perm in permutations(range(n))
                        if all(a[i] <= b[j] <= a[i]+15 for i, j in enumerate(perm))]
            assert set.intersection(*possible) == forced(os, ps)


def test_partial_match_oracle():
    r = Random(909)
    for n in range(1, 7):
        for m in range(1, 7):
            risk = {(i, j): r.choice((0, 1000, 20000, 87500, 400000))
                    for i in range(n) for j in range(m) if r.random() < .85}
            feasible = []
            for size in range(min(n, m)+1):
                for rows in combinations(range(n), size):
                    for cols in permutations(range(m), size):
                        pairs = set(zip(rows, cols))
                        if pairs <= risk.keys():
                            t = (n-size)*2000000+sum(250000+20*risk[p] for p in pairs)
                            feasible.append((t, pairs))
            best = min(v for v, _ in feasible)
            actual, assignment = objective(n, m, risk)
            assert best == actual and (actual, assignment) in feasible
            for margin in (0, 250000, 1000000):
                assert economical(n, m, risk, margin) == set.intersection(
                    *(p for v, p in feasible if v <= best+margin))


def test_ties_missing_and_shift():
    os = [event(1, 0), event(2, 0)]
    ps = [event(3, 3, "pay")]
    for decisions in propose(Batch(60, os, ps), {}, 0, complete=True).values():
        assert not any(p.pay for p in decisions)
    # Two indistinguishable worlds include a stray payment. Without a closed
    # cohort assertion neither a match nor charging the customer is justified.
    assert not propose(Batch(60, os[:1], ps), {}, 0)["forced"][0].pay
    assert propose(Batch(60, os[:1], ps), {}, 0, complete=True)["forced"][0].pay == 3
    with pytest.raises(ValueError, match="future"):
        propose(Batch(0, os, ps), {}, 0)
    assert not forced(os, ps)
    assert not forced(os[:1], [ps[0]._replace(currency="USD")])
    conflict = [event(3, 4, "pay", 1), event(4, 5, "pay", 1)]
    for picks in propose(Batch(60, os, conflict), {}, 0, complete=True).values():
        assert all(not x.pay for x in picks)


def test_duplicate_and_prefix():
    a, b = event(1, 0), event(2, 10, "pay")
    assert len(list(batches([a, b, b._replace(seen=44)]))) == 1
    with pytest.raises(ValueError):
        list(batches([a, b, b._replace(amount=3)]))
    with pytest.raises(ValueError):
        list(batches([a, b._replace(seen=56)]))
    later = event(3, 9)._replace(seen=54)
    part = event(4, 11, "pay")._replace(seen=56)
    only, = batches([a, b, later, part])
    assert only.at == 75 and not forced(only.orders, only.credits)
    for mode in MODES:
        events, _ = generate(mode, 5801)
        for t in [540, 630, 810, 900, 2205]:
            def earlier(stream, until=None):
                return sorted((x.at, [o.id for o in x.orders], [p.id for p in x.credits])
                              for x in batches(stream, until) if x.at <= t)
            assert earlier(events) == earlier([e for e in events if e.seen <= t], t)


def test_unbalanced_day_actual_review_time():
    rows = [(495, 480, k, 8, False) for k in range(100)]
    clock = schedule(rows, 20)
    assert clock[89][2] == 675*4 and clock[90][1] == (1440+480)*4
    assert audit_clock(rows, 20, clock)["late"] == 10
    with pytest.raises(ValueError):
        audit_clock(rows, 20, clock[:-1])
    with pytest.raises(ValueError):
        audit_clock(rows, 20, clock[:-1]+[(99, 0, 8)])


def test_trace_integrity():
    o, p = event(1, 0), event(2, 4, "pay")
    book = ledger([o, p], {2: 1})
    row = (1, 2, "forced", -1, 60, 0)
    evaluate(book, {2: 1}, [row])
    with pytest.raises(ValueError):
        evaluate(book, {2: 1}, [row, row])
    with pytest.raises(ValueError):
        evaluate(book, {2: 1}, [(*row[:4], 15, 0)])
    with pytest.raises(ValueError):
        ledger([o, p._replace(amount=33)], {2: 1})


def test_whole_weeks():
    assert len({s for phase in ("train", "calibrate", "test") for _, s in keys(phase)}) == 1920
    for mode in MODES:
        out = run_week(mode, 5901, *parameters())
        assert tuple(out) == METHODS
        for m in ("ref", "forced", "single"):
            assert not out[m]["errors"]
            assert out[m]["groups"]["all"][0] == 1400
        assert out["forced"]["groups"]["all"][1] >= out["single"]["groups"]["all"][1]


def test_open_batch_oracle_and_counterexample():
    from .unpaid import core, oracle, peel
    r = Random(991)
    for n in range(1, 7):
        for _ in range(450):
            a = sorted(r.randrange(50) for _ in range(n))
            b = sorted(t+r.randrange(16) for t in a if r.random() < .77)
            assert core(a, b, verified_scope=True) == oracle(a, b)
    assert core([0], [8]) == {}
    assert core([0], [16], verified_scope=True) == {}
    assert core([9, 11, 14], [12, 12, 22], verified_scope=True) == {2: 2}
    assert not peel([9, 11, 14], [12, 12, 22], True)
    assert not core([1, 3], [5, 9], verified_scope=True)


def test_replay_and_tamper():
    from .replay import replay, verify
    from .study import ROOT
    import gzip
    import json
    base = ROOT / "evidence"
    verify(base/"samples", base/"weeks.csv", full=False)
    data = json.loads(gzip.decompress((base/"samples"/"peak-31000.json.gz").read_bytes()))
    x = data["decisions"]["forced"][0]
    x[4] = 0
    with pytest.raises(ValueError, match="decision time"):
        replay(data)


def test_no_idle_even_with_legitimate_duration():
    from .replay import timeline
    with pytest.raises(ValueError, match="voluntary idle"):
        timeline({1: event(1, 480)}, {1: (540, True, False)}, 20, [(1, 2161, 2162)])


def test_reproducible_samples():
    """Use decompressed JSON objects, independent of platform gzip headers."""
    from .study import ROOT
    from .replay import replay
    import gzip
    import json
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as tmp:
        for mode, seed in zip(MODES, (30000, 31000, 32000)):
            run_week(mode, seed, *parameters(), save=tmp)
            p = Path(tmp)/f"{mode}-{seed}.json.gz"
            log = json.loads(gzip.decompress(p.read_bytes()))
            assert replay(log) == 1400
            original = ROOT/"evidence"/"samples"/p.name
            assert log == json.loads(gzip.decompress(original.read_bytes()))


def test_published_totals():
    import csv
    import json
    import math
    import numpy as np
    from .study import ROOT
    base = ROOT/"evidence"
    with (base/"weeks.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    published = json.loads((base/"summary.json").read_bytes())["results"]
    for index, mode in enumerate(MODES):
        weeks = [r for r in rows if r["mode"] == mode]
        base_rows = [r for r in weeks if r["method"] == "ref"]
        def arr(records, field):
            return np.array([int(x[field]) for x in records], dtype=np.int64)
        # Regenerate the preregistered index draws in bounded-memory chunks.
        rng = np.random.default_rng(17170+index)
        control = arr(base_rows, "ticks_20")
        chosen = arr([r for r in weeks if r["method"] == "forced"], "ticks_20")
        draws = []
        for _ in range(100):
            at = rng.integers(600, size=(200, 600), dtype=np.int32)
            draws.extend(1-chosen[at].sum(axis=1)/control[at].sum(axis=1))
        low = sorted(draws)[99]*.005+sorted(draws)[100]*.995
        assert math.isclose(low, published[mode]["forced"]["rates"]["20"]["lower"])
        for m in METHODS:
            entries = [r for r in weeks if r["method"] == m]
            stats = published[mode][m]
            assert stats["orders"] == arr(entries, "orders").sum() == 840000
            assert stats["wrong"] == arr(entries, "wrong").sum()
            assert stats["unsafe"] == (arr(entries, "wrong") > 0).sum()
            assert stats["suggested"] == arr(entries, "sent").sum()
            for fee in ("5", "20", "60"):
                ticks = arr(entries, "ticks_"+fee)
                costs = stats["rates"][fee]
                assert math.isclose(costs["minutes"], ticks.sum()/4/840)
                assert not arr(entries, "late_"+fee).sum()
                assert costs["late"] == 0
                assert costs["worst"] == arr(entries, "max_wait_"+fee).max()/4
                assert math.isclose(costs["backlog"], arr(entries, "backlog_"+fee).sum()/2400)
