"""Two synthetic accounts per owner. Amounts in integer dong, time in days."""
from dataclasses import dataclass
from typing import NamedTuple
import numpy as np

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
N = 250
COST = np.array([0, 10000, 50000])
MODES = ("sustain", "expire", "reverse")


class Observed(NamedTuple):
    eligible: np.ndarray
    region: np.ndarray
    digital: np.ndarray
    sales: np.ndarray
    internal: np.ndarray
    active: np.ndarray
    balance: np.ndarray
    orders: np.ndarray
    returning: np.ndarray


@dataclass(frozen=True)
class Book:
    day: np.ndarray
    seen: np.ndarray
    orders: np.ndarray
    deposits: np.ndarray
    returns: np.ndarray
    supplier: np.ndarray
    other: np.ndarray
    internal: np.ndarray
    postings: np.ndarray
    current: np.ndarray
    term: np.ndarray

    @property
    def total(self):
        return self.current+self.term


class Totals(NamedTuple):
    balances: np.ndarray
    margins: np.ndarray
    post_balance: np.ndarray
    demand_balance: np.ndarray
    active: np.ndarray

    def value(self, rate):
        return self.balances*(rate/365)+self.margins-COST


def flows(net, cycle, phase, first, reserve):
    # One supplier sweep per cycle. At settlement the owner retains a fixed
    # float and uses all other funds for supplier payments and external draws.
    dates = np.arange(first, first+net.shape[1])[None, :]
    clears = ((dates-phase[:, None]) % cycle[:, None]) == 0
    cumulative = net.cumsum(axis=1)
    booked = np.maximum.accumulate(np.where(clears, cumulative, 0), axis=1)
    swept = np.diff(booked, axis=1, prepend=0)
    total = reserve[:, None]+cumulative-booked
    supplier = swept*7//10
    return total, supplier, swept-supplier


def ledger(day, seen, orders, deposits, refunds, cycle, phase, reserve, ticket, reset=None, copies=1):
    net = deposits-refunds
    args = (cycle, phase)
    first = int(day[0])
    total, supplier, other = flows(net, *args, first, reserve)
    if reset is not None:
        # At expiry an external settlement offsets any balance difference
        # remaining from day 30, not an internal transfer between accounts.
        neutral = reset.total[:, 30:]
        supplier[:, 30:] = reset.supplier[:, 30:]
        other[:, 30] = reset.other[:, 30]+total[:, 29]-reset.total[:, 29]
        other[:, 31:] = reset.other[:, 31:]
        total[:, 30:] = neutral
    # A signed sweep into the term account is a debit in the current account.
    term = np.cumsum(ticket, axis=1)+reserve[:, None]//3
    current = total-term
    if np.any(current < 0) or np.any(term < 0):
        raise ValueError("negative position")
    return Book(day, seen, orders, deposits, refunds, supplier, other, ticket, (ticket != 0)*copies, current, term)


def audit(book, reserve):
    """Check account balances against signed postings. Never value gross sweeps."""
    opening = np.broadcast_to(reserve[:, None], (N, 1))
    current_delta = np.diff(book.current, axis=1, prepend=opening-opening//3)
    term_delta = np.diff(book.term, axis=1, prepend=opening//3)
    if not (np.array_equal(term_delta, book.internal) and
            np.array_equal(current_delta+term_delta, book.deposits-book.returns-book.supplier-book.other)
            and np.all(book.seen >= book.day) and np.all(book.returns <= book.deposits)):
        raise ValueError("posting discrepancy")


def features(book, eligible, region, digital):
    known = (book.day <= 0) & (book.seen <= 0)
    if known.sum(axis=1).min() < 21:
        raise ValueError("insufficient history")
    def avg(v):
        return (known*v).sum(axis=1)/known.sum(axis=1)
    return Observed(eligible, region, digital, avg(book.deposits-book.returns),
                    avg(np.abs(book.internal)), avg(book.deposits > 0),
                    avg(book.total), avg(book.orders), avg(book.returns))


def market(seed, mode="sustain", *, null=False, keep=False):
    if mode not in MODES:
        raise ValueError(mode)
    g = np.random.default_rng(seed)
    days = np.arange(-27, 91)
    region = g.integers(4, size=N)
    digital = g.random(N)
    eligible = (g.random(N) < .87) & (g.poisson(.39, N) < 2)
    cycle = g.choice([7, 10, 14], N)
    phase = g.integers(0, 7, N)
    reserve = g.integers(2000000, 30000001, N)
    potential = np.exp(g.normal(3.45, .64, N)).clip(4, 170)
    channel = .12+.65*digital+.08*g.random(N)
    weekdays = np.array([.8, .9, 1., .95, 1., 1.28, 1.14])[days % 7]
    season = 1+.11*np.sin((days+g.uniform(0, 30))*2*np.pi/30)
    shared = np.exp(g.normal(0, .055, len(days)))
    # All actions share sales, refunds, channel interruptions and payment shocks.
    count = g.poisson(potential[:, None]*(weekdays*season*shared))
    gross = count*g.integers(60000, 180001, count.shape)
    online = g.random(count.shape) < (.55+.42*digital[:, None])
    refund = (g.random(count.shape) < .11)*g.random(count.shape)*.22
    seen = days + (g.random(count.shape) < .12)*g.integers(1, 4, count.shape)
    def transfers(n):
        moves = g.integers(0, 3, (N, n))
        money = moves*reserve[:, None]//20
        return np.diff(money, axis=1, prepend=0)
    pre, post = slice(0, 28), slice(28, None)
    money = np.rint(gross*online*channel[:, None]).astype(np.int64)
    returned = np.rint(money*refund).astype(np.int64)
    transfer = transfers(28)
    past = ledger(days[pre], seen[:, pre], count[:, pre], money[:, pre],
                  returned[:, pre], cycle, phase, reserve, transfer)
    audit(past, reserve)
    x = features(past, eligible, region, digital)
    post_transfer = transfers(90)
    # Explicit bridge in boundary() below resets both ledgers overnight.
    drift = g.normal(0, .022, N)
    help_needed = 4*digital*(1-digital)
    fatigue = .19*(digital > .78)
    uplift = [.13*help_needed - fatigue + drift,
              .30*help_needed + .19*(digital < .3) - 1.4*fatigue + drift]
    internal_only = g.random(N) < .09
    base = channel[:, None]
    payment_days = days[post]
    observations = []
    books = []
    for a in range(3):
        delta = np.zeros((N, 90))
        if a and not null:
            profile = np.where(payment_days <= 30, 1., .66 if mode != "expire" else 0.)
            delta = uplift[a-1][:, None]*profile*(-1 if mode == "reverse" else 1)
            delta[internal_only] = 0
            bound = np.minimum(base-.01, .98-base)
            delta = np.clip(delta, -bound, bound)
        deposit = np.rint(gross[:, post]*online[:, post]*np.clip(base+delta, .01, .98)).astype(np.int64)
        refunds = np.rint(deposit*refund[:, post]).astype(np.int64)
        move = post_transfer.copy()
        if a and not null:
            # Internal migration alters CASA but not owner wealth. The signed
            # transfer is undone on day 31 if the programme expires.
            offset = internal_only*(reserve//25)*a
            move[:, 0] -= offset
            if mode == "expire":
                move[:, 30] += offset
        if mode == "reverse":
            # Two equal same-owner sweeps on each posting day. Their sum
            # appears on each side of the owner ledger once, with opposite signs.
            move *= 2
        b = ledger(payment_days, seen[:, post], count[:, post], deposit, refunds,
                   cycle, phase, reserve, move,
                   copies=2 if mode == 'reverse' else 1, reset=books[0] if a and mode == "expire" else None)
        audit(b, reserve)
        books.append(b)
        receipts = (b.deposits-b.returns)
        observations.append((b.total.sum(axis=1), .0015*receipts.sum(axis=1),
                             b.total[:, 30:].mean(axis=1), b.current.sum(axis=1),
                             (receipts[:, -30:] > 0).sum(axis=1) >= 23))
    # Label belongs only to the evaluation layer, never to the allocation routine.
    totals = Totals(*(np.column_stack(t) for t in zip(*observations)))
    return (x, totals, past, books, reserve) if keep else (x, totals)


def boundary(past, reserve):
    """Day 1 opening postings after the day-zero observation cut."""
    withdraw = past.total[:, -1]-reserve
    release = past.term[:, -1]-reserve//3
    if not np.array_equal(past.current[:, -1]+release-withdraw, reserve-reserve//3):
        raise ValueError("opening discrepancy")
    return withdraw, release
