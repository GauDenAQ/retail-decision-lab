"""Independent backward count checks and verified small-panel enumeration."""
from fractions import Fraction
from functools import lru_cache

from quality.shift_review import require
from quality.shift_review.ledger import Shift
from quality.shift_review.oracle import Oracle, piece

from . import DELAYS, LAWS, ORDER


def brute(problem, lines, common):
    """Explicit Cartesian product over pending times and compatible active completions."""
    oracle = Oracle(problem)
    slots = {}
    for line in problem["prior"]:
        elapsed = 0
        for i in line:
            if i in oracle.pending:
                slots[i] = elapsed
            elapsed += problem["jobs"][i]["minutes"]
    score = total = cancellations = 0
    accrued = [0 for _ in DELAYS]
    for starts, noise, wt in oracle.endpoints(lines, common):
        total += wt
        score += wt * oracle.suffix(lines, starts, noise)
        for i, j, _, finish in problem["locked"]:
            when = starts[j] if finish is None else finish
            score += wt * piece(problem, i, j, when)
        waiting = set(slots)
        for j, line in enumerate(lines):
            now = starts[j]
            for i in line:
                if now + oracle.center[i] + 5 <= problem["horizon"]:
                    if i in slots:
                        waiting.remove(i)
                        for k, cutoff in enumerate(DELAYS):
                            if now - slots[i] > cutoff:
                                accrued[k] += wt
                    now += oracle.center[i] + noise[i]
        cancellations += wt * len(waiting)
    return (Fraction(score, total), Fraction(cancellations, total),
            tuple(Fraction(x, total) for x in accrued))


def count(board, j, line, common):
    """Expected cancellations and late starts from a time, no forward probability tables."""
    @lru_cache(None)
    def visit(at, free, epsilon):
        if at == len(line):
            return (0,) * (1 + len(DELAYS))
        i = line[at]
        booked = i in board.original
        center = free + board.minutes[i]
        if center > board.p["horizon"] - 5:
            rest = visit(at + 1, free, epsilon)
            return (rest[0] + int(booked), *rest[1:])
        if epsilon is not None:
            future = visit(at + 1, center + epsilon, epsilon)
        else:
            l = visit(at + 1, center - 5, None)
            m = visit(at + 1, center, None)
            h = visit(at + 1, center + 5, None)
            future = tuple(Fraction(x + 3 * y + z, 5) for x, y, z in zip(l, m, h))
        if not booked:
            return future
        gap = free - board.original[i][1]
        return (future[0], *(future[k + 1] + int(gap > d) for k, d in enumerate(DELAYS)))

    shocks = [(-5, 1), (0, 3), (5, 1)] if common else [(None, 1)]
    totals = [Fraction()] * (1 + len(DELAYS))
    mass = 0
    for t, a in board.distribution[j]:
        for shock, b in shocks:
            mass += a * b
            delta = visit(0, t, shock)
            for k, v in enumerate(delta):
                totals[k] += a * b * v
    visit.cache_clear()
    return tuple(x / mass for x in totals)


def validate(problem, routes, cohort, prefix, predictions):
    """Rerun after all choices are frozen. Verify every policy, threshold and model."""
    b = Shift(problem)
    slots = set(b.original) - set(b.frozen)
    require(cohort == len(slots), "appointment cohort")
    frozen = Fraction()
    for i, j, a, end in problem["locked"]:
        if end is not None:
            frozen += piece(problem, i, j, end)
        else:
            possible = [a + b.jobs[i]["minutes"] + offset for offset in [-5, 0, 0, 0, 5]]
            kept = [t for t in possible if t > problem["cut"]]
            frozen += Fraction(sum(piece(problem, i, j, t) for t in kept), len(kept))
    require(prefix == frozen, "posterior locked value")
    memo = {}
    for key in ORDER:
        queue = b.valid(routes[key])
        for model in LAWS:
            values = predictions[key][model]
            require(frozen + b.expected(routes[key], model == "C") == values.score,
                    "incorrect conditional whole-shift score")
            expected = [len(slots.intersection(queue))] + [0] * len(DELAYS)
            for j, line in enumerate(routes[key]):
                if not line:
                    continue
                address = (j, tuple(line), model)
                if address not in memo:
                    memo[address] = count(b, j, line, model == "C")
                for k, x in enumerate(memo[address]):
                    expected[k] += x
            require(expected == [values.cancelled, *values.delayed], "bad appointment count")

