"""Selection is a pure function of public observations and supplied feasible routes."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations

from quality.shift_review import DRAWS, require
from quality.shift_review.ledger import Shift
from research.shift_assignment.validation import validate

from . import DELAYS, LAWS, ORDER, RULES


@dataclass(frozen=True)
class Law:
    """Whole-shift value, pending appointment cancellations and strict delays."""
    score: Fraction
    cancelled: Fraction
    delayed: tuple[Fraction, ...]

    def bad(self, h):
        require(type(h) is int and h in DELAYS, "unsupported start delay")
        return self.cancelled + self.delayed[DELAYS.index(h)]


@dataclass(frozen=True)
class Line:
    """Utility = gross - penalty * cost. Both coefficients can be relative to reference."""
    gross: Fraction
    cost: Fraction

    def at(self, penalty):
        return self.gross - self.cost * penalty

    def relative(self, base):
        return Line(self.gross - base.gross, self.cost - base.cost)


@dataclass(frozen=True)
class Pick:
    selected: str
    tied: tuple[str, ...]
    law: str
    line: Line


def _prefix(board):
    """The active task has a posterior, even though changes cannot affect it."""
    value = Fraction()
    for i, (j, _, finish) in board.frozen.items():
        if finish is None:
            times = board.distribution[j]
            amount = sum(w * board.net(i, j, t) for t, w in times)
            value += Fraction(amount, sum(w for _, w in times))
        else:
            value += board.net(i, j, finish)
    return value


def _line(board, j, items, shared):
    """Factor duration noise by worker only for additive expectations."""
    # Start from a world where all pending jobs are queued. Credit every service.
    starts = board.distribution[j]
    reached = Counter()
    if shared:
        for t, n in starts:
            for x, w in DRAWS:
                reached[t, x] += n * w
    else:
        for t, n in starts:
            reached[t, None] += n
    denominator = sum(reached.values())
    benefit = served = 0
    late = [0 for _ in DELAYS]
    for i in items:
        factor = 1 if shared else 5
        denominator *= factor
        benefit *= factor
        served *= factor
        late = [v * factor for v in late]
        booked = board.original.get(i)
        later = Counter()
        for (time, fixed), n in reached.items():
            estimated = time + board.minutes[i]
            if estimated + 5 > board.p["horizon"]:
                later[time, fixed] += factor * n
                continue
            if booked is not None:
                served += factor * n
                for z, h in enumerate(DELAYS):
                    if time > booked[1] + h:
                        late[z] += factor * n
            for x, weight in (((fixed, 1),) if shared else DRAWS):
                end = estimated + x
                gain = board.net(i, j, end) - board.unscheduled[i]
                benefit += n * weight * gain
                later[end, fixed] += n * weight
        reached = later
        require(sum(reached.values()) == denominator, "probability mass lost")
    return tuple(Fraction(x, denominator) for x in (benefit, served, *late))


def forecast(problem, routes):
    """No seed, scenario code, score, realized duration or run metadata accepted."""
    validate(problem)
    require(type(routes) is dict and set(routes) == set(ORDER), "exactly four route lists")
    board = Shift(problem)
    for lines in routes.values():
        board.valid(lines)
    cohort = len(set(board.original).intersection(board.pending))
    prefix = _prefix(board)
    estimates, cache = {}, {}
    for key in ORDER:
        estimates[key] = {}
        for model in LAWS:
            total = [Fraction(0) for _ in range(len(DELAYS) + 2)]
            for j, line in enumerate(routes[key]):
                if not line:
                    continue
                memo = (j, tuple(line), model)
                if memo not in cache:
                    cache[memo] = _line(board, j, line, model == "C")
                for k, delta in enumerate(cache[memo]):
                    total[k] += delta
            gain, served, *late = total
            require(0 <= served <= cohort and served >= late[0]
                    and late == sorted(late, reverse=True) and late[-1] >= 0, "cohort arithmetic")
            estimates[key][model] = Law(prefix + board.empty + gain, cohort - served, tuple(late))
    return cohort, prefix, estimates


def curves(estimates, delay, rule):
    require(rule in RULES, "selection rule")
    choices = {}
    for name in ORDER:
        if rule in LAWS:
            v = estimates[name][rule]
            choices[name] = ((rule, Line(v.score, v.bad(delay))),)
        else:
            effects = []
            for model in LAWS:
                v, b = estimates[name][model], estimates["reference"][model]
                rel = Line(v.score, v.bad(delay)).relative(Line(b.score, b.bad(delay)))
                effects.append((model, rel))
            choices[name] = tuple(effects)
    return choices


def choose(options, fee):
    """R maximizes the smaller of two gains, always including the zero-gain reference."""
    require(type(fee) in (int, Fraction) and fee >= 0, "exact nonnegative fee required")
    worst = {name: min(options[name], key=lambda entry: entry[1].at(fee)) for name in ORDER}
    best = max(line.at(fee) for model, line in worst.values())
    tied = tuple(name for name in ORDER if worst[name][1].at(fee) == best)
    law, line = worst[tied[0]]
    return Pick(tied[0], tied, law, line)


def envelope(options):
    """Exact finite upper envelope, including point-only winners and worst-law switches."""
    points = {Fraction()}
    pieces = {line for choices in options.values() for model, line in choices}
    for a, b in combinations(pieces, 2):
        if a.cost != b.cost:
            contact = Fraction(a.gross - b.gross, a.cost - b.cost)
            if contact > 0:
                points.add(contact)
    ordered = sorted(points)
    parts = []
    previous = None
    for index, left in enumerate(ordered):
        probe = (left + ordered[index + 1]) / 2 if index + 1 < len(ordered) else left + 1
        point = choose(options, left)
        right = choose(options, probe)
        if point != previous or right != previous:
            parts.append((left, point, right))
        previous = right
    return tuple(parts)


def locate(parts, fee):
    require(type(fee) in (int, Fraction) and fee >= 0, "exact nonnegative fee required")
    for price, point, right in reversed(parts):
        if price == fee:
            return point
        if price < fee:
            return right
    raise ValueError("missing fee zero")


def decide(problem, routes, *, delay=30, fee=14000, rule="R"):
    """Return only the chosen route source and its ties. Input validation precedes selection."""
    _, _, estimates = forecast(problem, routes)
    return choose(curves(estimates, delay, rule), fee)

