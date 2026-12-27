"""Tiny exhaustive checks, data boundaries, negative controls and tampering cases."""

from dataclasses import replace
from itertools import product
from math import comb, fsum

import numpy as np
import pytest
from scipy.stats import binom

from research.menu_option import audit
from research.menu_option.decision import (
    Prior, Rule, SIZES, Terms, best_stage, plan, sample_value,
)
from research.menu_option.evaluate import (
    CONDITIONS, Condition, outcomes, score,
)
from research.menu_option.experiment import compact, protocol_check, sample_summary, seal
from research.menu_option.market import (
    Batch, Known, SEEDS, generate, history_ids, learn, sample_path,
)

TINY = Prior([[0, 10, 7], [0, -6, -4]], [.8, .2], [.5, .5])


def brute(prior, m, flip):
    """Enumerate complete maps before seeing a count or latent state."""
    def value(rule):
        total = 0.
        for weight, p, v in zip(prior.weight, prior.prob, prior.values):
            p = (1-flip)*p + flip*(1-p)
            for k, a in enumerate(rule):
                total += weight * comb(m, k) * p**k * (1-p)**(m-k) * v[a]
        return total
    candidates = product(range(prior.values.shape[1]), repeat=m+1)
    mapping = max(candidates, key=lambda r: round(value(r), 11))
    return mapping, value(mapping)


@pytest.mark.parametrize("m", [0, 1, 2, 3, 4])
@pytest.mark.parametrize("flip", [0, .15, .5])
@pytest.mark.parametrize("prior", [
    TINY, Prior([[0, 2, 1], [0, 1, 3], [0, -8, 2]], [0, .6, 1], [.3, .2, .5])
])
def test_all_possible_count_to_menu_maps(prior, m, flip):
    forecast = sample_value(prior, m, flip)
    actions, value = brute(prior, m, flip)
    assert forecast.rule.actions == actions
    assert forecast.gross == pytest.approx(value, abs=1e-9)


def test_tiny_exercise_cost_delay_and_reversal():
    two = {m: sample_value(TINY, m) for m in (0, 1)}
    assert two[0].gross == pytest.approx(2)
    assert two[1].gross == pytest.approx(3.4)
    assert two[1].rule == Rule(1, (0, 1))
    t = Terms(.4, 0, 0)
    assert two[1].net(t) == pytest.approx(2.71666666666667)
    assert best_stage(two, t) == 1
    assert best_stage(two, replace(t, hold=2)) == 0
    assert best_stage(two, replace(t, hold=3.4*11/12-2)) == 0
    inverted = [
        score(two[1].rule, v, p, t, np.array([.3]))
        for v, p in zip(TINY.values, (.2, .8))
    ]
    assert fsum(x["gross"] for x in inverted) / 2 == pytest.approx(-1.4)
    assert inverted[0]["path"] == -.4  # paid even after cancelling
    assert inverted[1]["path"] == pytest.approx(-5.9)


def test_ignorance_bounds_and_same_probability_has_no_value():
    x = Prior(TINY.values, [.4, .4], TINY.weight)
    for prior, error in ((TINY, .5), (x, 0)):
        policy = plan(prior, [0, 2, 1], Terms(error=error))
        assert policy.rules["option"] == Rule(0, (1,))
        assert policy.full_info == 5
        for m in SIZES:
            b = policy.budget(m)
            assert b["evpi"] == pytest.approx(3)
            assert b["evsi"] == pytest.approx(0, abs=1e-10)


def test_perfect_separation_impossible_counts_tie_break():
    support = Prior([[0, 4, 4], [0, -1, -1]], [1, 0], [.5, .5])
    f = sample_value(support, 3)
    assert f.rule.actions == (0, 0, 0, 1)
    assert f.gross == pytest.approx(2)
    never = plan(Prior([[0, 0, 0]], [.5], [1]), [0, 0, 0], Terms(0, 0, 0, 0))
    assert never.rules["option"] == Rule(0, (0,))
    assert never.rules["nominal"] == Rule(0, (1,))


def test_unsigned_loss_rates_and_hold_fee_not_refunded():
    t = Terms()
    waiting = score(Rule(48, (0,)*49), [0, 20], .2, t, sample_path(4601))
    assert waiting["score"] == pytest.approx(-640)
    assert waiting["loss_open"] == 0
    assert waiting["loss_net"] == pytest.approx(1)
    assert waiting["missed"] == pytest.approx(1)
    assert waiting["gap"] == pytest.approx(660)
    short = score(Rule(16, (1,)*17), [0, -120], .5, t, sample_path(4601))
    assert short["delay"] == pytest.approx(-10)
    assert short["score"] == pytest.approx(-590)
    assert short["loss_open"] == pytest.approx(1)


def test_distribution_recomputed_by_powers():
    for m in SIZES:
        grid = [0., .002, .013, .25, .5, .9, 1.]
        direct = audit.likelihood(m, grid)
        pmf = binom.pmf(np.arange(m + 1)[:, None], m, grid)
        np.testing.assert_allclose(direct, pmf, rtol=0, atol=1e-12)


@pytest.fixture(scope="module")
def fixture():
    batches = tuple(generate(j) for j in (4601, 4602, 4619))
    known = batches[-1].known
    prior = learn(known, batches[:-1])
    return batches, prior, plan(prior, known.nominal.values)


def test_protocol_and_all_fold_boundaries():
    protocol_check()
    assert all(history_ids("split", j) == SEEDS[:18] for j in SEEDS[18:])
    for a in range(0, 30, 6):
        withheld = SEEDS[a:a+6]
        for j in withheld:
            hist = history_ids("oof", j)
            assert len(hist) == 24 and set(hist).isdisjoint(withheld)
    with pytest.raises(ValueError):
        history_ids("split", 4618)


def test_unknown_target_data_cannot_enter(fixture):
    batches, prior, before = fixture
    target = batches[-1]
    fake = tuple(replace(x, paid=1-x.paid, values=-x.values) for x in target.outcomes)
    mutated = replace(target, outcomes=fake[::-1])
    after = learn(mutated.known, batches[:-1])
    np.testing.assert_array_equal(prior.values, after.values)
    np.testing.assert_array_equal(prior.prob, after.prob)
    policy = plan(after, target.known.nominal.values)
    assert policy == before
    assert seal("demo", 4619, mutated.known, batches[:-1], policy) == seal(
        "demo", 4619, target.known, batches[:-1], before)
    with pytest.raises(ValueError):
        learn(target, batches[:-1])
    with pytest.raises(ValueError):
        learn(mutated.known, batches)
    with pytest.raises(ValueError):
        learn(target.known, batches[:1]*2)
    with pytest.raises(ValueError):
        learn(target.known, (Batch(batches[0].known, ()),))
    with pytest.raises(ValueError):
        learn(target.known, ())


def test_generation_and_alternative_book(fixture):
    batches, _, _ = fixture
    seed = 4619
    audit.check_market(seed, batches[-1])
    changed = replace(batches[-1].known.nominal, paid=.9)
    forged = replace(batches[-1], known=Known(batches[-1].known.fingerprint, changed))
    with pytest.raises(ValueError, match="trial share"):
        audit.check_market(seed, forged)
    x = batches[-1].outcomes
    with pytest.raises(ValueError, match="menu mismatch"):
        audit.check_market(seed, replace(batches[-1], outcomes=x[::-1]))


def test_compromised_forecast_and_rare_action_blocked(fixture):
    batches, prior, policy = fixture
    nominal = batches[-1].known.nominal.values
    audit.check_plan(prior, nominal, policy, Terms())
    copied = dict(policy.expected)
    copied[48] += 1
    broken = replace(policy, expected=copied)
    with pytest.raises(ValueError, match="forecast"):
        audit.check_plan(prior, nominal, broken, Terms())
    wrong = dict(policy.rules)
    original = wrong["trial144"].actions
    wrong["trial144"] = Rule(144, (*original[:-1], (original[-1]+1)%len(nominal)))
    with pytest.raises(ValueError, match="action"):
        audit.check_plan(prior, nominal, replace(policy, rules=wrong), Terms())
    with pytest.raises(ValueError, match="EVPI"):
        audit.check_plan(prior, nominal, replace(policy, full_info=0), Terms())


@pytest.mark.parametrize("key", ["score", "gross", "m", "p", "fee", "missed", "menu", "path"])
def test_forged_scores_blocked(fixture, key):
    batches, _, policy = fixture
    case = CONDITIONS["unknown15"]
    states = batches[-1].outcomes
    u = sample_path(4619)
    rows = list(outcomes(policy, states, case, u))
    audit.check_scores(policy, states, case, u, rows)
    rows[3][key] += 1
    with pytest.raises(ValueError):
        audit.check_scores(policy, states, case, u, rows)


def test_swap_stresses_signal_not_cash_flows_or_policy(fixture):
    batches, _, policy = fixture
    path = sample_path(4619)
    direct, swap = [
        list(outcomes(policy, batches[-1].outcomes, CONDITIONS[s], path))
        for s in ("default", "swap")
    ]
    assert direct[:10] == swap[:10]
    assert direct[10]["p"] == swap[20]["p"]
    for a, b in zip(direct, swap):
        if a["method"] in ("none", "nominal", "immediate", "perfect", "blind48"):
            assert a["score"] == pytest.approx(b["score"], abs=1e-6)
        assert a["m"] == b["m"] and a["method"] == b["method"]
    with pytest.raises(ValueError, match="terms"):
        list(outcomes(policy, batches[-1].outcomes, CONDITIONS["known15"], path))


def test_paths_only_change_single_draw(fixture):
    batches, _, policy = fixture
    rows = [list(outcomes(policy, batches[-1].outcomes, CONDITIONS["default"], p))
            for p in (np.zeros(144), np.full(144, .9999))]
    for a, b in zip(*rows):
        assert a["observed"] == a["m"] and b["observed"] == 0
        assert a["score"] == b["score"]
    assert compact([7, 7, -1, 7]) == [[0, 1, 7], [2, 2, -1], [3, 3, 7]]


def test_confidence_intervals_use_seed_level_not_scene_level():
    x = sample_summary([-1, 0, 1], True)
    assert x["n"] == 3 and x["mean"] == 0 and x["sd"] == 1
    assert x["ci95"] == pytest.approx([-2.48413771, 2.48413771])
    assert sample_summary([1, 2, 3], False)["ci95"] is None
    assert sample_summary([1, 1, 1], True)["ci95"] is None


@pytest.mark.parametrize("bad", [
    lambda: Terms(-1), lambda: Terms(unit=float("nan")), lambda: Terms(setup=True),
    lambda: Terms(months=12), lambda: Terms(months=False), lambda: Terms(error=.51),
    lambda: Condition(Terms(), -.02), lambda: Condition(Terms(), float("nan")),
    lambda: generate(False), lambda: generate(4600), lambda: generate(4631),
    lambda: Rule(False, (0,)), lambda: Rule(145, (0,)*146), lambda: Rule(1, (0,)),
    lambda: Rule(1, (True, 0)), lambda: Rule(16, (0,)*17).choose(1.0),
    lambda: Rule(1, (0, 1)).choose(-1), lambda: Rule(1, (0, 1)).choose(2),
    lambda: Rule(1, (0, 1)).validate(2), lambda: Rule(0, (3,)).validate(3),
    lambda: Prior([[1., 1]], [.5], [1]), lambda: Prior([[0., 1]], [.5], [.8]),
    lambda: Prior([[0., 1]], [1.1], [1]), lambda: Prior([[0., np.nan]], [.5], [1]),
    lambda: score(Rule(0, (2,)), [0, 1], .1, Terms(), []),
    lambda: score(Rule(0, (0,)), [0, 1], np.nan, Terms(), []),
    lambda: score(Rule(1, (0, 1)), [0, 1], .1, Terms(), []),
    lambda: score(Rule(1, (0, 1)), [0, 1], .1, Terms(), [1.]),
])
def test_illegal_data_rejected(bad):
    with pytest.raises(ValueError):
        bad()


def test_identical_common_path_and_tampering():
    u = sample_path(4625)
    audit.check_path(4625, u)
    u[-1] = 0.
    with pytest.raises(ValueError, match="stream"):
        audit.check_path(4625, u)


def test_sealed_ticket_never_fetches_target_latents(monkeypatch):
    from research.menu_option import explain, market
    original = market.population
    calls = []

    class Unavailable:
        def __getitem__(self, key):
            raise AssertionError("Target latent read")

    def selective(seed):
        calls.append(seed)
        x, future = original(seed)
        return x, Unavailable() if seed == 4625 else future

    monkeypatch.setattr(market, "population", selective)
    record = explain.explain(4625, 7)
    assert calls == list(range(4601, 4619)) + [4625]
    assert record["k"] == 7 and record["m"] == 144 and record["menu"] == 962
    assert record["net_if_cancel"] == -1120
    assert record["conditional_net"] == pytest.approx(5205.74661459)
    assert record["loss_if_launched"] == pytest.approx(.43821038)
    assert len(record["table_hash"]) == 64


def test_tickets_recover_aggregate_and_no_rounding_to_false_zero(fixture):
    import json
    from research.menu_option.explain import tickets, report
    _, prior, policy = fixture
    rows = json.loads(report(list(tickets(prior, policy))))
    assert len(rows) == policy.rules["option"].m + 1
    assert all(x["probability"] > 0 for x in rows)
    assert fsum(x["probability"] for x in rows) == pytest.approx(1)
    assert all(0 <= x["loss_if_launched"] <= 1 for x in rows)
    assert fsum(x["probability"]*x["conditional_net"] for x in rows) == pytest.approx(
        policy.budget(rows[0]["m"])["net"], abs=1e-6)


def test_group_denominators_zero_burden_when_no_launch(fixture):
    from research.menu_option.explain import exposure
    _, _, policy = fixture
    x = exposure(4619, 0, policy)
    assert x.shape == (4, 2, 3)
    assert (x[0] == 0).all()
    assert (x[:, :, 0, None] >= x[:, :, 1:]).all()
    assert x[1, 0, 0] > 0


def test_small_weight_threshold_not_reoptimizing():
    from research.menu_option.explain import threshold
    d = {s: {"paired": {"option_minus_immediate": {"mean": v}}}
         for s, v in zip(("base", "shift", "reversal"), (-1., 6., -3.))}
    x = threshold(d)
    assert x["shift_break_even"] == .25
    assert x["gain_at_equal"] == pytest.approx(2/3)
    assert x["gain_at_50pct_shift"] == pytest.approx(2)
    assert x["gain_at_10pct_shift"] == pytest.approx(-1.2)
