"""Restricted date menus and stock-indexed continuation values, no realized path."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from projects.P13 import model

SCALE = 10**6


@dataclass(frozen=True)
class Transition:
    mass: np.ndarray  # P(stock after sales, given opening availability)
    lost: np.ndarray
    held: np.ndarray


def transitions(means, width, *, shape=12.):
    """Negative-binomial moment model. All tail probability hits zero closing stock."""
    mu = np.asarray(means, dtype=float)
    if (mu.ndim != 1 or not len(mu) or not np.isfinite(mu).all() or np.any(mu < 0) or
            width < 2 or not 0 < shape < 10000):
        raise ValueError("Invalid count model")
    # P[D=k]/P[D=k-1] = (shape+k-1)/k * mu/(shape+mu).
    y = np.arange(width)
    prob = mu/(shape+mu)
    table = np.empty((len(mu), width))
    table[:, 0] = (1-prob)**shape
    table[:, 1:] = prob[:, None] * ((shape+y[1:]-1)/y[1:])
    pmf = np.cumprod(table, axis=1)
    index = y[:, None]-y[None, :]
    matrix = np.where(index >= 0, pmf[:, index], 0.)
    matrix[:, :, 0] = np.maximum(0., 1-matrix[:, :, 1:].sum(axis=2))
    matrix = np.ascontiguousarray(matrix)
    held = matrix @ y.astype(float)
    lost = np.maximum(0., mu[:, None]-y+held)
    return Transition(matrix, lost, held)


@dataclass(frozen=True)
class Tail:
    value: np.ndarray  # machine x opening inventory
    count: np.ndarray  # expected future trips per machine


def terminal(capacity, floor):
    levels = np.arange(max(capacity)+1)
    gap = np.maximum(0, np.asarray(floor)[:, None]-levels)
    return Tail(12.*gap, np.zeros_like(gap, dtype=float))


def blank(capacity):
    values = np.zeros((len(capacity), max(capacity)+1))
    return Tail(values, values)


@dataclass(frozen=True)
class State:
    mass: float
    shortage: int
    price: float  # total trip price, including the scarcity multiplier
    laws: tuple[Transition, ...]
    tail: Tail


@dataclass(frozen=True)
class Plans:
    calendars: np.ndarray  # machine x candidate x date
    outcomes: tuple[Tail, ...]  # one per branch, entries machine x stock x candidate
    expected: np.ndarray

    def continuation(self):
        choice = self.expected.argmin(axis=2)[:, :, None]
        def gather(array):
            return np.take_along_axis(array, choice, axis=2)[:, :, 0]
        return tuple(Tail(gather(out.value), gather(out.count)) for out in self.outcomes)

    def quote(self, stock):
        machines = np.arange(len(stock))
        choice = self.expected[machines, stock].argmin(axis=1)
        count = np.count_nonzero(self.calendars[machines, choice])
        projected = tuple(float(x.count[machines, stock, choice].sum()) for x in self.outcomes)
        return int(count), projected


def menus(capacity, states):
    """One fixed calendar per date subset. Never adapt its targets within a block."""
    cap = np.asarray(capacity)
    n, width = len(cap), int(cap.max())+1
    days = len(states[0].laws)
    if (not 1 <= days <= 4 or np.any(cap < 1) or not np.isclose(sum(x.mass for x in states), 1.)
            or not all(s.mass > 0 and len(s.laws) == days for s in states)):
        raise ValueError("Misaligned date block")
    y = np.arange(width)[None, :, None]
    invalid = (y == 0) | (y > cap[:, None, None])
    values = [s.tail.value[:, :, None] for s in states]
    counts = [s.tail.count[:, :, None] for s in states]
    calendars = np.zeros((n, 1, days), dtype=np.int16)
    for t in reversed(range(days)):
        number = calendars.shape[1]
        # First compute a no-appointment value at every possible stock.
        for j, state in enumerate(states):
            law = state.laws[t]
            today = law.held+state.shortage*law.lost
            values[j] = law.mass @ values[j] + today[:, :, None]
            counts[j] = law.mass @ counts[j]
        mixture = sum(s.mass*v for s,v in zip(states, values))
        # At a visit select a common target based on a hypothetical empty machine.
        # The same target will be used for every incoming stock and every branch.
        target = np.where(invalid, np.inf, mixture).argmin(axis=1)
        levels = np.maximum(y, target[:, None, :])
        next_dates = calendars.copy()
        next_dates[:, :, t] = target
        calendars = np.concatenate((calendars, next_dates), axis=1)
        for j, state in enumerate(states):
            fill = np.take_along_axis(values[j], levels, axis=1)
            trips = np.take_along_axis(counts[j], levels, axis=1)
            values[j] = np.concatenate((values[j], fill+state.price), axis=2)
            counts[j] = np.concatenate((counts[j], trips+1), axis=2)
        if calendars.shape[1] != 2*number:
            raise ArithmeticError("Missing schedule")
    exact = sum(s.mass*v for s,v in zip(states, values))
    return Plans(calendars, tuple(Tail(v,k) for v,k in zip(values,counts)), exact)


def commit(plans, stock, limit):
    """Exact integer allocation over candidate schedules after rounding each forecast cost."""
    n, options, days = plans.calendars.shape
    index = np.arange(n)
    scaled = plans.expected[index, stock]*SCALE
    if not np.isfinite(scaled).all() or scaled.min() < 0 or scaled.max()*n >= model.INF:
        raise ArithmeticError("Unexpected cost range")
    matrix = np.rint(scaled).astype(np.int64)
    use = np.count_nonzero(plans.calendars, axis=2)
    fees = np.full((n, days+1), model.INF, dtype=np.int64)
    tags = np.zeros((n, days+1), dtype=int)
    for k in range(options):
        slots = use[:, k]
        take = matrix[:, k] < fees[index, slots]
        ix = index[take]
        fees[ix, slots[take]] = matrix[take, k]
        tags[ix, slots[take]] = k
    total, used = model._allocate(fees, min(n*days, limit))
    chosen = tags[index, used]
    selected = plans.calendars[index, chosen]
    if (total != int(matrix[index, chosen].sum()) or total > int(matrix[:, 0].sum()) or
            np.count_nonzero(selected) > limit):
        raise ArithmeticError("Allocation not feasible or worse than no appointment")
    expected = tuple(float(x.count[index, stock, chosen].sum()) for x in plans.outcomes)
    return selected, int(total), expected


def arrivals(calendars, stock, laws):
    """Distribution of stock before each visit, under fixed preceding actions."""
    n, alternatives, days = calendars.shape
    width = laws[0].mass.shape[1]
    y = np.arange(width)[None, :, None]
    probability = np.broadcast_to((y == np.asarray(stock)[:, None, None]).astype(float),
                                  (n, width, alternatives))
    past = [probability]
    for t in range(days-1):
        target = calendars[:, None, :, t]
        # Move all probability at or below the target to that single level.
        atom = np.take_along_axis(np.cumsum(probability, axis=1), target, axis=1)
        current = np.where(y > target, probability, 0.)
        np.put_along_axis(current, target, atom, axis=1)
        probability = laws[t].mass.transpose(0, 2, 1) @ current
        past.append(probability)
    return past


def sweep(capacity, states, proposed, stock):
    """Improve a fixed set of appointment dates by one backward coordinate descent sweep."""
    calendars = proposed.calendars.copy()
    n, alternatives, days = calendars.shape
    width = states[0].laws[0].mass.shape[1]
    shape = n, width, alternatives
    y = np.arange(width)[None, :, None]
    invalid = (y == 0) | (y > np.asarray(capacity)[:, None, None])
    values = [np.broadcast_to(s.tail.value[:, :, None], shape) for s in states]
    counts = [np.broadcast_to(s.tail.count[:, :, None], shape) for s in states]
    prior = [arrivals(calendars, stock, s.laws) for s in states]
    for t in reversed(range(days)):
        future = np.zeros(shape)
        for j, state in enumerate(states):
            transition = state.laws[t]
            today = transition.held + state.shortage*transition.lost
            values[j] = transition.mass @ values[j] + today[:, :, None]
            counts[j] = transition.mass @ counts[j]
            p = prior[j][t]
            partial = np.cumsum(p*values[j], axis=1)
            # E[f(max(Y,S))] = P(S<=Y) f(Y) + sum_{s>Y} P(S=s) f(s).
            future += state.mass*(p.cumsum(axis=1)*values[j]+partial[:, -1:, :]-partial)
        prior_target = calendars[:, :, t]
        best = np.where(invalid, np.inf, future).argmin(axis=1)
        old = np.take_along_axis(future, prior_target[:, None, :], axis=1)
        optimum = np.take_along_axis(future, best[:, None, :], axis=1)
        improve = (prior_target > 0) & (optimum[:, 0] < old[:, 0]-1e-8)
        calendars[:, :, t] = np.where(improve, best, prior_target)
        booked = calendars[:, None, :, t]
        available = np.maximum(y, booked)
        for j, state in enumerate(states):
            values[j] = np.take_along_axis(values[j], available, axis=1) + (booked > 0)*state.price
            counts[j] = np.take_along_axis(counts[j], available, axis=1) + (booked > 0)
    exact = sum(s.mass*v for s,v in zip(states, values))
    row = np.arange(n)
    if (not np.array_equal(calendars > 0, proposed.calendars > 0) or
            np.any(exact[row, stock] > proposed.expected[row, stock]+1e-7)):
        raise ArithmeticError("The fixed-date improvement increased predicted cost")
    return Plans(calendars, tuple(Tail(v,k) for v,k in zip(values,counts)), exact)
