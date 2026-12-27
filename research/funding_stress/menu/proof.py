"""Integer search and verification, independent of the LP engine."""
import numpy as np

from ..dates import require

EPS = 1e-5
MAX_WORK = 60_000_000


def envelope(m, certificate):
    """Any finite nonnegative supported prices work, including suboptimal LP duals."""
    def vector(key, size, upper):
        raw = certificate[key]
        require(type(raw) is list and all(type(v) in (int,float) for v in raw), "Price type")
        x = np.asarray(raw, float)
        require(x.shape == (size,) and np.isfinite(x).all()
                and np.all((0 <= x) & (x <= upper)), "Invalid price")
        return x

    mix = vector("mix", len(m.W), 1.)
    require(abs(mix.sum()-1) < 1e-10, "Invalid mixture")
    lam = vector("charges", 4, 1e7)
    c = (mix/mix.sum()) @ m.W
    theta = vector("fraction", len(c), 1.) * c
    mark = theta @ m.X - m.price - lam @ (m.use / m.caps[:, None])
    groups = {}
    for j, row in enumerate(m.labels):
        groups.setdefault(row[0], []).append(j)
    top = float(lam.sum()+(c-theta).sum())
    baskets = []
    for js in groups.values():
        best = max(0., float(mark[js].max()))
        top += best
        choices = [(best, -1)] + [(best-mark[j], j) for j in js]
        baskets.append(sorted(choices))
    return top, baskets, lam/m.caps


def examine(m, certificate, incumbent, *, budget=MAX_WORK, threshold=None):
    """Find the best covered leaf by exact resource tests and conservative pricing cuts."""
    lower = m.score(incumbent)
    top, baskets, unit = envelope(m, certificate)
    require(np.isfinite(top) and lower <= top + EPS, "Bound below feasible objective")
    threshold = lower if threshold is None else max(lower, threshold)
    room = top - threshold + EPS
    groups = sorted(([pair for pair in basket if pair[0] <= room] for basket in baskets), key=len)
    require(all(1 <= len(g) <= 10 for g in groups), "Invalid group size")
    n = len(groups)
    slots = np.full((n, 10), -1, dtype=np.int64)
    loss, load = [], []
    unavoidable = np.zeros((n+1, 4), dtype=np.int64)
    for i in reversed(range(n)):
        loss.insert(0, np.asarray([v for v, _ in groups[i]]))
        charges = np.zeros((len(groups[i]), 4), np.int64)
        for k, (_, j) in enumerate(groups[i]):
            slots[i, k] = j
            if j >= 0:
                charges[k] = m.use[:, j]
        load.insert(0, charges)
        unavoidable[i] = unavoidable[i+1] + charges.max(axis=0)
    best, choice = lower, incumbent
    reached = False
    work = survivors = 0

    def score(codes):
        nonlocal best, choice, survivors, reached
        survivors += len(codes)
        x = np.zeros((len(codes), len(m.labels)+1))
        for t in reversed(range(n)):
            codes, k = np.divmod(codes, 10)
            x[np.arange(len(codes)), slots[t, k]] = 1
        x = x[:, :-1]
        covered = np.minimum(1., x @ m.X.T)
        values = (covered @ m.W.T).min(axis=1) - x @ m.price
        require(np.isfinite(values).all(), "Nonfinite leaf")
        reached |= bool(np.any(np.abs(values-lower) < EPS))
        winner = int(values.argmax())
        if values[winner] > best + 1e-8:
            choice = tuple(np.flatnonzero(x[winner]).tolist())
            best = m.score(choice)
            require(abs(best-values[winner]) <= EPS, "Leaf disagreement")

    def visit(i, codes, left, funds):
        nonlocal work
        work += len(codes) * len(groups[i])
        require(work <= budget, "Uncertified, branch budget exhausted")
        a, b = np.nonzero(left[:, None] >= loss[i])
        credit = left[a] - loss[i][b]
        cash = funds[a] - load[i][b]
        # Overestimating future consumption only makes the price cut more conservative.
        slack = np.maximum(0, cash-unavoidable[i+1]) @ unit
        ok = (cash >= 0).all(axis=1) & (slack <= credit)
        if not np.any(ok):
            return
        codes = codes[a[ok]]*10+b[ok]
        credit, cash = credit[ok], cash[ok]
        width = 4096 if i < n-1 else 256
        for first in range(0, len(codes), width):
            s = slice(first, first+width)
            if i == n-1:
                score(codes[s])
            else:
                visit(i+1, codes[s], credit[s], cash[s])

    visit(0, np.zeros(1, np.int64), np.array([room]), m.caps[None, :])
    certified = best+1e-8 >= threshold
    require(not certified or reached or best > lower, "No incumbent reached")
    return dict(columns=choice, objective=best, upper=top, prefixes=work,
                leaves=survivors, closed=certified)


def solve(m, cert, incumbent):
    """Try increasingly long prefixes of the reduced-cost window to find a good incumbent."""
    bound = envelope(m, cert)[0]
    budget = MAX_WORK
    for width in (100, 300, 1000, 3000, 10000, float("inf")):
        result = examine(m, cert, incumbent, budget=budget, threshold=bound-width)
        incumbent = result["columns"]
        budget -= result["prefixes"]
        if result["closed"]:
            result["prefixes"] = MAX_WORK-budget
            return result
    raise ValueError("No closed enumeration")


def verify(m, rows, forecast, cert):
    """Check a submitted value using arbitrary price witnesses. Never call the LP."""
    js = m.columns(rows)
    require(type(forecast) in (float,int) and abs(m.score(js)-forecast)<1e-6, "Wrong forecast")
    evidence = examine(m, cert, js)
    require(evidence["closed"] and evidence["objective"] <= forecast+EPS,
            "A better feasible choice exists")
    return evidence

