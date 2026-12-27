"""Small exact checks on quantities, fixed schedules and the discrete allocation."""

from itertools import product

import numpy as np
import pytest

from . import kernel


def test_count_distribution_retains_the_unbounded_tail():
    # Geometric demand, P(X=k)=1/2^(k+1). E[(X-s)+] = 2^(-s).
    law = kernel.transitions([1., 0.], 7, shape=1)
    index = np.arange(7)
    assert np.array_equal(law.lost[0], 2.**(-index))
    assert np.array_equal(law.held[0], index - 1 + 2.**(-index))
    assert np.array_equal(law.mass[0, :, 0], 2.**(-index))
    assert np.array_equal(law.mass[1], np.eye(7))
    assert np.all(law.mass.sum(axis=2) == 1)


def test_distribution_high_rates_do_not_disappear_at_capacity():
    law = kernel.transitions([.1, .4, 1.6, 20., 155.], 40)
    assert np.all(law.mass >= 0)
    assert np.allclose(law.mass.sum(axis=2), 1., atol=1e-13)
    assert np.allclose(law.held-law.lost, np.arange(40)-np.array([.1, .4, 1.6, 20., 155.])[:, None])
    assert law.lost[-1, -1] >= 116


def binary_law(pair):
    mass = np.zeros((2, 5, 5))
    lost = np.zeros((2, 5))
    for d in pair:
        for i in range(5):
            mass[:, i, max(0, i-d)] += .5
            lost[:, i] += .5*max(0, d-i)
    return kernel.Transition(mass, lost, mass @ np.arange(5))


def fixture():
    raw = [((0, 1), (1, 2), (0, 1)), ((2, 4), (0, 3), (1, 5))]
    parts = []
    for paths, price, weight, fine in zip(raw, (25, 39), (.375, .625), (12, 72)):
        # Artificial future options: expensive at zero stock and sharply nonconvex.
        continuation = kernel.Tail(np.array([[85., 80., 23., 15., 19.], [60., 11., 18., 2., 6.]]),
                                    np.array([[2., 1., 1., 0., 0.], [1., .5, 0., 0., 0.]]))
        parts.append(kernel.State(weight, fine, price, tuple(binary_law(x) for x in paths), continuation))
    return raw, parts


def enumerate_fixed(i, stock, actions, paths, scenario):
    values = []
    counts = []
    for requests in product(*paths):
        start = stock
        cost = 0
        count = 0
        for target, request in zip(actions, requests):
            if target:
                start = max(start, int(target))
                cost += scenario.price
                count += 1
            cost += max(request-start, 0)*scenario.shortage
            start = max(0, start-request)
            cost += start
        values.append(cost+scenario.tail.value[i,start])
        counts.append(count+scenario.tail.count[i,start])
    return sum(values)/len(values), sum(counts)/len(counts)


@pytest.mark.parametrize("rounds", (0,1,2))
def test_each_target_is_committed_before_withdrawal(rounds):
    raw, parts = fixture()
    initial = np.array([2,1])
    cap = np.array([4,3])
    menu = kernel.menus(cap, parts)
    for _ in range(rounds):
        prior = menu
        menu = kernel.sweep(cap, parts, prior, initial)
        assert np.array_equal(menu.calendars > 0, prior.calendars > 0)
        assert np.all(menu.expected[[0,1], initial] <= prior.expected[[0,1], initial])
    for i in range(2):
        assert len(set(tuple(x > 0) for x in menu.calendars[i])) == 8
        for j, candidate in enumerate(menu.calendars[i]):
            assert max(candidate) <= cap[i]
            for s in range(cap[i]+1):
                price = 0.
                for path, scenario, result in zip(raw, parts, menu.outcomes):
                    fee, count = enumerate_fixed(i, s, candidate, path, scenario)
                    assert fee == result.value[i, s, j]
                    assert count == result.count[i, s, j]
                    price += scenario.mass*fee
                assert price == menu.expected[i,s,j]


def test_transition_to_future_value_is_conditional_on_observable_stock():
    _, parts = fixture()
    menu = kernel.menus([4, 3], parts)
    tail = menu.continuation()
    for i, s in product(range(2), range(4)):
        selected = sum(p.mass*a.value[i,s] for p,a in zip(parts, tail))
        assert selected == min(menu.expected[i,s])
        # Given stock s, every scenario must pick the same calendar.
        assert any(all(a.value[i,s] == b.value[i,s,k] and a.count[i,s] == b.count[i,s,k]
                       for a,b in zip(tail, menu.outcomes)) for k in range(8))


@pytest.mark.parametrize("budget", range(7))
def test_network_optimum_over_proposed_dates_and_targets(budget):
    raw, parts = fixture()
    cap = [4,3]
    initial = [1,3]
    menu = kernel.menus(cap, parts)
    result, price, _ = kernel.commit(menu, initial, budget)
    values = []
    for i in (0,1):
        costs = []
        for plan in menu.calendars[i]:
            total = sum(part.mass*enumerate_fixed(i, initial[i], plan, path, part)[0]
                        for part,path in zip(parts,raw))
            costs.append(round(10**6*total))
        values.append(costs)
    assert np.count_nonzero(result) <= budget
    assert price == min(values[0][i]+values[1][j] for i,j in product(range(8), repeat=2)
                        if np.count_nonzero(menu.calendars[0, i])+np.count_nonzero(menu.calendars[1, j]) <= budget)


def test_expected_incoming_stock_before_appointments():
    raw, parts = fixture()
    calendars = np.array([[[1,4,0]], [[2,0,1]]])
    arrivals = kernel.arrivals(calendars, [3,2], parts[0].laws)
    # Machine 0 carries three bundles, its target of one must not reduce them.
    assert arrivals[1][0,:,0].tolist() == [0., 0., .5, .5, 0.]
    assert arrivals[2][0,:,0].tolist() == [0., 0., .5, .5, 0.]
    assert len(raw) == 2


def test_when_high_leftovers_hide_the_cost_of_a_shared_target():
    # One machine, 39 bundles. The quiet direction draws zero on both days.
    # The high direction draws the whole capacity twice. Use a small high weight.
    grid = np.arange(40)
    quiet = kernel.Transition(np.eye(40)[None,:,:], np.zeros((1,40)), grid[None,:])
    surge = kernel.Transition(np.eye(40)[np.zeros(40,dtype=int)][None,:,:],
                              (39-grid)[None,:], np.zeros((1,40)))
    zero = kernel.blank([39])
    states = (kernel.State(.945,12,25,(quiet,quiet),zero), kernel.State(.055,12,25,(surge,surge),zero))
    menu = kernel.menus([39], states)
    revised = kernel.sweep([39], states, menu, [39])
    before, first, _ = kernel.commit(menu,[39],1)
    after, second, _ = kernel.commit(revised,[39],1)
    assert before.tolist() == [[0,0]] and after.tolist() == [[0,39]]
    assert (first,second) == (99_450_000,98_710_000)
