"""Synthetic micro-cases, independent enumeration, counterexamples, audit and frozen comparisons."""
from copy import deepcopy
import inspect
from itertools import combinations, product
import json
from math import isfinite

import lab  # noqa: F401
import numpy as np
import pytest
from . import api, verify
from .contract import CASES, N, NOTICE, stamp
from .robust import Robust


def item(i, k, v, r=0, name="low", u=.5):
    return dict(id=i, region=r, action=name, u=u, q=.5, capital=k, loss=k/10, net=v)


def tiny(offers, cap=10., region=7., loss=1., reviews=1):
    return dict(offers=offers, capital_cap=cap, region_cap=region, loss_cap=loss, reviews=reviews)


def brute(data, shock, budget):
    """Enumerate every subset under every set of up to budget elevated regions."""
    offers = data["offers"]
    outcomes = {}
    for bits in product((0, 1), repeat=len(offers)):
        js = tuple(i for i, bit in enumerate(bits) if bit)
        chosen = [offers[i] for i in js]
        if (len(set(x["id"] for x in chosen)) < len(js)
                or sum(x["action"] == "review" for x in chosen) > data["reviews"]
                or sum(x["loss"] for x in chosen) > data["loss_cap"]+1e-10):
            continue
        allowed = True
        for size in range(budget+1):
            for elevated in combinations(range(4), size):
                regional = [0.]*4
                for o in chosen:
                    if o["action"] == "review":
                        continue
                    k, q, u, area = (o[f] for f in ("capital", "q", "u", "region"))
                    increment = k / .12 / (u*q + .31*(1-u*q))
                    draw = increment * q * min(1., u*(1 + shock*(1 + (area in elevated))))
                    regional[area] += .12 * (draw + .31*(increment-draw))
                if sum(regional) > data["capital_cap"]+1e-9 or max(regional) > data["region_cap"]+1e-9:
                    allowed = False
        if allowed:
            held = data["capital_cap"]-sum(o["capital"] for o in chosen)
            outcomes[js] = sum(o["net"] for o in chosen) - held/50
    return outcomes


@pytest.mark.parametrize("shock", [0., .08, .16, .24])
def test_oracle_all_integer_budgets_and_saturation(shock):
    d = tiny([item(0, 3., 5.), item(0, 5., 7., name="high", u=.87), item(1, 2., 4.),
              item(2, 4., 6., 1), item(3, 3., 4., 2), item(4, 0., 2., 1, "review"),
              item(5, 0., 1., 2, "review"), item(6, 1., -2., 3)])
    last = float("inf")
    for budget in range(5):
        expected = brute(d, shock, budget)
        p = Robust(d, shock, budget)
        for bits in product((0, 1), repeat=8):
            js = tuple(i for i, b in enumerate(bits) if b)
            if js in expected:
                assert p.value(js) == pytest.approx(expected[js])
            else:
                assert not isfinite(p.value(js))
        result = p.solve()
        exact = max(expected.values())
        assert result.value == pytest.approx(exact)
        assert result.value == pytest.approx(expected[tuple(result.picks)])
        assert result.upper + 1e-7 >= exact
        assert exact <= last+1e-8
        last = exact


def test_cost_of_protection_and_partial_budget():
    d = tiny([item(0, 100., 20., name="high"), item(0, 89., 18.5)], 100., 100., 10.)
    assert Robust(d, shock=0.).solve().picks == [0]
    sol = Robust(d).solve()
    assert sol.picks == [1]
    assert sol.value == pytest.approx(18.28)
    assert Robust(d, shock=0.).value([0]) == pytest.approx(20.)
    two = tiny([item(1, 4.6, 1.), item(2, 4.6, 1., r=1)], 10., 6.)
    # One regional shock can use less capital than two simultaneous peaks.
    half = Robust(two, budget=1)
    assert half.solve().picks == [0, 1]
    assert not isfinite(Robust(two, budget=2).value([0, 1]))
    assert (half.common + .5*half.extra).sum() <= 10.


def test_distance_primal_dual_and_shortfall_bound():
    def lack(y):
        return max(sum(y)-100, sum(max(0., k-31) for k in y))
    for low, delta in (([20, 24, 25, 24], [6, 4, 2, 0]), ([33, 20, 20, 20], [1, 10, 0, 4])):
        base = np.array(low, dtype=float)
        width = np.array(delta, dtype=float)
        upper = base+width
        worst = max(lack(v) for v in base + np.diag(width))
        for y in product((18., 26., 31., 36.), repeat=4):
            primal = api.distance(np.array(y), base, width)
            dual = verify.replay_distance(y, base, upper)
            assert primal == pytest.approx(dual)
            assert lack(y) <= worst + primal + 1e-8
    # Equal total budget split between two regions and a zero-width region.
    assert verify.replay_distance([3, 5, 9, 0], [0, 0, 0, 0], [4, 8, 0, 0]) == pytest.approx(10.5)


def test_empty_zero_limits_timeout_and_bad_data():
    assert Robust(tiny([])).solve().picks == []
    offers = [item(0, 4., 6.), item(1, 0., 1., name="review")]
    for d in (tiny(offers, cap=0.), tiny(offers, loss=0.), tiny(offers, region=0.)):
        assert Robust(d).solve().picks == [1]
    assert Robust(tiny(offers, reviews=0)).solve().picks == [0]
    timeout = Robust(tiny(offers)).solve(0)
    assert timeout.status == "TIME_LIMIT_FEASIBLE" and timeout.upper is None
    assert tuple(timeout.picks) in brute(tiny(offers), .16, 1)
    with pytest.raises(KeyError):
        Robust({})
    for bad in (tiny(offers + offers), tiny([dict(offers[0], u=float("nan"))]),
                tiny([dict(offers[0], region=4)]), tiny(offers, cap=-1.), tiny(offers, reviews=1.1)):
        with pytest.raises(ValueError):
            Robust(bad)
    for level in (-1, True, 1.5, 5):
        with pytest.raises(ValueError):
            Robust(tiny(offers), budget=level)


@pytest.fixture(scope="module")
def trio():
    return {sc: json.loads(json.dumps(api.run(4201, sc), allow_nan=False)) for sc in CASES}


def test_world_identity_information_boundary_and_legacy(trio):
    assert tuple(inspect.signature(api.plan).parameters) == ("data",)
    base = trio["base"]
    assert api.run(4201, "base") == base
    assert all(not api.audit(r) and r["disclaimer"] == NOTICE for r in trio.values())
    for sc in CASES:
        assert trio[sc]["decisions"] == base["decisions"]
        assert trio[sc]["input_hash"] == base["input_hash"]
        assert trio[sc]["certificate"] == base["certificate"]
    for name in base["methods"]:
        lo, mid, hi = [trio[k]["methods"][name] for k in ("reversal", "base", "shift")]
        assert lo["capital_k"] <= mid["capital_k"] <= hi["capital_k"]
        assert lo["plan_value_k"] == mid["plan_value_k"] == hi["plan_value_k"]
    historic = api.old.run(4201, "base")
    assert historic["input_hash"] == base["input_hash"]
    for here, before in (("baseline", "baseline"), ("reference", "reference"),
                         ("scenario_v2", "candidate")):
        assert historic["decisions"][before] == base["decisions"][here]
        assert historic["methods"][before]["score"] == base["methods"][here]["score"]
    w, truth = api.old.make_world(N, 4201)
    truth["demand"][:] = 0.
    truth["u"][:] = 0.
    reverse = {k: x[::-1] if isinstance(x, np.ndarray) else x for k, x in w.items()}
    assert api.plan(api.old.model.generate(reverse, {}))[2] == base["decisions"]


def test_replay_without_policy_or_grader(trio, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("replay read the optimizer or main scorer")
    for obj, names in ((api, ("run", "plan", "score", "stressed", "distance")),
                       (api.old, ("plan", "evaluate", "make_world")),
                       (api.old.model, ("solve", "generate", "evaluate")), (Robust, ("solve",))):
        for name in names:
            monkeypatch.setattr(obj, name, fail)
    for r in trio.values():
        assert api.audit(r) == []


def restamp(record):
    record["checksum"] = stamp({k: v for k, v in record.items() if k != "checksum"})
    return record


def test_reject_changed_json_even_rehashed(trio):
    original = trio["shift"]
    for bad in [None, {}, [], dict(original, n=True), dict(original, methods={}),
                dict(original, input_hash="0"*64), dict(original, scenario="base")]:
        assert api.audit(bad)
    for k in ("score", "el_k", "violations", "region_peak_k", "distance_k", "worst_shortfall_k",
              "fee_k", "penalty_k", "robust_total_k", "plan_value_k"):
        r = deepcopy(original)
        r["methods"]["candidate"][k] += 1
        assert k in api.audit(restamp(r))[0]
    for v in (True, -1, 10**8, original["decisions"]["candidate"][1]):
        r = deepcopy(original)
        r["decisions"]["candidate"][0] = v
        assert api.audit(restamp(r))
    r = deepcopy(original)
    r["decisions"]["candidate"] = r["decisions"]["baseline"]
    assert "robust capital" in api.audit(restamp(r))[0]
    r = deepcopy(original)
    r["certificate"]["upper_k"] += .05
    assert "dual" in api.audit(restamp(r))[0]
    r = deepcopy(original)
    r["certificate"]["prices"][0] = -.01
    assert "dual" in api.audit(restamp(r))[0]
    for seed, sc in ((-1, "base"), (True, "base"), (4201., "shift"), (4201, "other")):
        with pytest.raises(ValueError):
            api.run(seed, sc)


def test_dual_gap_is_not_integer_loss():
    # At most one offer fits. The continuous relaxation takes 5/3 offers.
    d = tiny([item(0, 6., 5.), item(1, 6., 5., r=1)], loss=2.)
    sol = Robust(d, shock=0.).solve()
    assert sol.value == pytest.approx(max(brute(d, 0., 1).values()))
    assert sol.upper == pytest.approx(5/3*(5+.02*6)-.2)
    assert sol.upper > sol.value


def test_shortfall_can_be_local_only():
    low = [32., 12., 12., 12.]
    y = [32., 11., 10., 11.]
    assert sum(y) < 100.
    assert sum(max(0., a-31.) for a in y) == 1.
    assert verify.replay_distance(y, low, low) == 0.
    # Uniform headroom also need not protect a concentrated book.
    d = tiny([item(0, 27.9, 6., u=.65)], 100., 31., 10.)
    assert d["offers"][0]["capital"] <= .9 * 31.
    assert not isfinite(Robust(d).value([0]))


def test_strict_ledger_shape_and_timestamp_free_replay(trio):
    original = trio["base"]
    for k, v in (("violations", False), ("net_k", True), ("reviews_count", 60.0),
                 ("status", "OPTIMAL")):
        record = deepcopy(original)
        record["methods"]["candidate"][k] = v
        assert api.audit(restamp(record))
    for key in original:
        assert api.audit({k: v for k, v in original.items() if k != key})
    record = deepcopy(original)
    record["methods"]["reference"]["score"] = float("inf")
    assert api.audit(record)
    record = deepcopy(original)
    record["decisions"]["reference"] = record["decisions"]["baseline"]
    assert "limit" in api.audit(restamp(record))[0]
    record = deepcopy(original)
    del record["decisions"]["baseline"][0]
    assert api.audit(restamp(record))


def test_development_traces_reconcile_independently():
    from math import fsum, sqrt
    from pathlib import Path

    d = json.loads(Path(__file__).with_name("development.json").read_text(encoding="utf-8"))
    traces = d["traces"]
    assert d["disclaimer"] == NOTICE and d["records_audited"] == 90
    assert [x["seed"] for x in traces] == list(range(4201, 4231))
    assert len({x["input_hash"] for x in traces}) == 30
    names = {"candidate", "baseline", "reference", "scenario_v2", "fixed_10",
             "s16_g0", "s16_g4", "s08_g1", "s24_g1"}

    def near(a, b):
        assert a == pytest.approx(b, abs=5e-8, rel=0)

    def scores(t, name, sc):
        if sc in t["rows"]:
            return t["rows"][sc][name][0]
        x = [t["rows"][k][name][0] for k in CASES]
        return min(x) if sc == "worst_of_three" else sum(x)/3

    for t in traces:
        assert set(t["rows"]) == set(CASES) | {"uniform10"}
        assert t["gap_k"] >= -1e-7 and t["repair_k"] >= -1e-7
        near(t["upper_k"]-t["gap_k"], t["rows"]["base"]["candidate"][9])
        for by_method in t["rows"].values():
            assert set(by_method) == names
            for name, row in by_method.items():
                score, net, fee, total, area, lack, _, _, reserve, _, dist, worst, *_ = row
                near(lack, max(total, area))
                near(score, net-fee-lack)
                assert lack <= dist+worst+1e-7
                assert reserve == pytest.approx(fee/33, abs=1e-8)
                if name == "candidate":
                    near(worst, 0)
    for sc in (*CASES, "uniform10"):
        for name in names:
            stats = d["summaries"][sc][name]
            rows = [t["rows"][sc][name] for t in traces]
            for k, series in zip(d["fields"], zip(*rows)):
                near(fsum(series)/30, stats["means"][k])
            near(sum(sorted(row[5] for row in rows)[-3:])/3, stats["tail3_k"])
            assert stats["region_hits"] == sum(row[7] > 0 for row in rows)
            assert stats["total_hits"] == sum(row[12] for row in rows)
    for sc in (*CASES, "uniform10", "worst_of_three", "mean_three"):
        for name in names - {"candidate"}:
            diffs = sorted(scores(t, "candidate", sc)-scores(t, name, sc) for t in traces)
            m = fsum(diffs)/30
            sd = sqrt(fsum((x-m)**2 for x in diffs)/29)
            stats = d["candidate_minus"][sc][name]
            near(m, stats["mean"])
            near(sd, stats["sd"])
            near((diffs[14]+diffs[15])/2, stats["median"])
            near(.1*diffs[2]+.9*diffs[3], stats["p10"])
            near(m-2.045229642132703*sd/sqrt(30), stats["ci95"][0])
            near(m+2.045229642132703*sd/sqrt(30), stats["ci95"][1])
            assert stats["wins"] == sum(v > 1e-8 for v in diffs)
            assert stats["losses"] == sum(v < -1e-8 for v in diffs)


def replace_method(record, name, picks):
    """Rebuild even the nominal and realized fields so a mislabeled pack looks consistent."""
    _, rows, stress = verify.ledger(record["seed"], record["scenario"])
    changed = deepcopy(record)
    changed["decisions"][name] = picks
    changed["methods"][name] = dict(verify.compute(name, picks, rows, stress), status="FEASIBLE")
    return restamp(changed)


def test_rdl46_swapped_baseline_and_scenario_even_after_restamp(trio):
    for original in trio.values():
        record = deepcopy(original)
        for k in ("methods", "decisions"):
            d = record[k]
            d["baseline"], d["scenario_v2"] = d["scenario_v2"], d["baseline"]
        assert "baseline fallback floor" in api.audit(restamp(record))[0]
        # A copy instead of a swap must fail separately on the other policy's floor.
        weak = replace_method(original, "scenario_v2", original["decisions"]["baseline"])
        assert "scenario_v2 fallback floor" in api.audit(weak)[0]


def test_rdl46_original_baseline_and_buffer_pack_rules(trio):
    record = trio["base"]
    keys = []
    _, rows, _ = verify.ledger(4201, "base", keys)
    indices = range(len(rows))
    density = sorted(indices, key=lambda j: -rows[j].gain/max(rows[j].capital, 50.))
    order = sorted(indices, key=keys.__getitem__)
    w, _ = api.old.make_world(N, 4201)
    data = api.old.model.generate(w, {})
    for name, share in (("baseline", 1.), ("reference", .95), ("fixed_10", .90)):
        limits = dict(data, capital_cap=165000*share, region_cap=51150*share)
        for seq, original in ((density, api.old.model.density), (order, api.old.model.baseline)):
            expected = [x["offer"] for x in original(limits, {})["rows"]]
            assert verify.pack(rows, seq, share) == expected
        assert name + " fallback floor" in api.audit(replace_method(record, name, []))[0]
        # Dropping just one review preserves feasibility and retains a high net gain.
        picks = record["decisions"][name].copy()
        picks.remove(next(j for j in picks if rows[j].review))
        assert name + " incomplete pack" in api.audit(replace_method(record, name, picks))[0]


def test_rdl46_reject_false_timeout_and_missing_certificates(trio):
    base = trio["base"]
    for name in base["methods"]:
        record = deepcopy(base)
        record["methods"][name]["status"] = "TIME_LIMIT_FEASIBLE"
        assert name + " status" in api.audit(restamp(record))[0]
        record["certificate"] = {"prices": None, "upper_k": None}
        assert name + " status" in api.audit(restamp(record))[0]
    for key in ("upper_k", "prices"):
        record = deepcopy(base)
        record["certificate"][key] = None
        assert api.audit(restamp(record))
    for key in ("upper_k", "prices"):
        record = deepcopy(base)
        del record["certificate"][key]
        assert "certificate fields" in api.audit(restamp(record))[0]


def test_rdl46_timeout_stops_before_scoring(monkeypatch):
    world, truth = api.old.make_world(N, 4201)
    data = api.old.model.generate(world, {})
    packed = api.plan(data)
    def fail(*args, **kwargs):
        raise AssertionError("should not score an uncertified run")
    monkeypatch.setattr(api, "stressed", fail)
    for name in packed[3]:
        changed = (*packed[:3], {**packed[3], name: "TIME_LIMIT_FEASIBLE"}, packed[4])
        with pytest.raises(TimeoutError, match=name):
            api.assemble(4201, "base", world, truth, data, changed)
    packed[4].upper = None
    with pytest.raises(ValueError, match="certificate"):
        api.assemble(4201, "base", world, truth, data, packed)


def test_rdl46_audit_does_not_call_original_fallbacks(trio, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("must check formulas independently")
    for fn in ("_pack", "density", "baseline", "solve"):
        monkeypatch.setattr(api.old.model, fn, fail)
    for fn in ("solve", "_lp", "_repair", "score"):
        monkeypatch.setattr(api.old.Portfolio, fn, fail)
    monkeypatch.setattr(Robust, "solve", fail)
    assert api.audit(trio["base"]) == []



@pytest.mark.parametrize("scene", CASES)
def test_rdl46_candidate_greedy_floor_with_consistent_cash(trio, scene):
    original = trio[scene]
    _, rows, stress = verify.ledger(4201, scene)
    picks = original["decisions"]["candidate"]
    one_increase = next(j for j in picks if not rows[j].review)
    greedy = verify.candidate_pack(rows, stress)
    floor = verify.compute("candidate", greedy, rows, stress)["plan_value_k"]
    assert original["methods"]["candidate"]["plan_value_k"] >= floor
    for js in ([], [one_increase], picks[:1]):
        changed = replace_method(original, "candidate", js)
        assert changed["certificate"] == original["certificate"]
        assert changed["methods"]["candidate"]["plan_value_k"] < floor - 30000
        assert "candidate greedy floor" in api.audit(changed)[0]
    # A smaller change can beat the floor but still lose an admissible positive review.
    reduced = picks.copy()
    reduced.remove(next(j for j in reduced if rows[j].review))
    changed = replace_method(original, "candidate", reduced)
    assert changed["methods"]["candidate"]["plan_value_k"] > floor
    assert "candidate incomplete pack" in api.audit(changed)[0]


def test_rdl46_candidate_floor_is_conditional_and_respects_caps():
    from studies.capital.verify import Row

    def row(i, r, k, loss, gain, review=False):
        return Row(i, r, review, k, loss, gain, (), 0., 0., 0.)

    # No feasible positive offer. An empty decision is legitimate.
    inactive = [row(0, 0, 0., 0., -2., True), row(1, 1, 50000., 1., 2.),
                row(2, 1, 100., 15001., 1.)]
    stress = [(0., 0.), (51000., 52000.), (101., 102.)]
    assert verify.candidate_pack(inactive, stress) == []
    verify.candidate_checks(inactive, stress, [], -verify.C/50)
    verify.candidate_checks([], [], [], -verify.C/50)
    # Four small regions are individually safe. The fourth would violate the
    # one-peak aggregate cap, yet nominal capital alone would allow it.
    rows = [row(i, i, 39000., 1., 100.) for i in range(4)]
    assert verify.candidate_pack(rows, [(41000., 43000.)]*4) == [0, 1, 2]
    assert verify.candidate_pack(rows, [(41000., 42000.)]*4) == [0, 1, 2, 3]
    # The gain includes the saved holding fee and excludes duplicates.
    same = [row(0, 0, 100., 1., -1.), row(0, 0, 100., 1., -1.5)]
    assert verify.candidate_pack(same, [(101., 102.)]*2) == [0]
    reviews = [row(i, i % 4, 0., 0., 1., True) for i in range(61)]
    assert verify.candidate_pack(reviews, [(0., 0.)]*61) == list(range(60))


def test_rdl46_candidate_greedy_matches_policy_and_audit_is_independent(trio, monkeypatch):
    world, _ = api.old.make_world(N, 4201)
    data = api.old.model.generate(world, {})
    policy_greedy = Robust(data).solve(0.).picks
    _, rows, stress = verify.ledger(4201, "base")
    assert verify.candidate_pack(rows, stress) == policy_greedy

    def fail(*args, **kwargs):
        raise AssertionError("independent check must not construct the policy")
    monkeypatch.setattr(Robust, "__init__", fail)
    monkeypatch.setattr(Robust, "_complete", fail)
    assert api.audit(trio["base"]) == []
    assert "candidate greedy floor" in api.audit(replace_method(trio["base"], "candidate", []))[0]

