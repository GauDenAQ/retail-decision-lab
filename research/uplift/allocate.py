"""Multiple-choice knapsack, one unit = 4 thousand VND, monetary scores in VND."""

import numpy as np

from . import FEES
from .schema import Eligible, choices, probabilities, real_matrix, vector


def gains(x: Eligible, probs: np.ndarray) -> np.ndarray:
    probs = probabilities(probs, x.count)
    return x.margin[:, None] * (probs[:, 1:] - probs[:, :1]) - FEES[1:]


def feasible(actions, count, budget):
    actions = choices(actions, count)
    spent = int(np.take(FEES, actions).sum())
    if type(budget) is not int or not 0 <= spent <= budget:
        raise ValueError("Invalid or exceeded budget")
    return spent


def _limit(n, budget):
    if type(budget) is not int or budget < 0:
        raise ValueError("Expected nonnegative integer budget")
    return min(3 * n, budget // FEES[1])


def _identities(uid, n):
    vector(uid, n, "iu", 0, np.iinfo(np.int64).max)
    if len(np.unique(uid)) != n:
        raise ValueError("Duplicate identity")


def to_vnd(scores, n):
    """Only convert kVND matrices in the possible P10 range, with a margin for tests."""
    wide = real_matrix(scores, n, 2, -300, 300)
    return np.rint(1000 * wide).astype(np.int64)


def optimize(uid, scores, budget):
    """Exact for per-person net gains rounded to nearest VND (ties to even)."""
    if type(uid) is not np.ndarray or uid.ndim != 1:
        raise ValueError("Expected client IDs")
    n = len(uid)
    _identities(uid, n)
    limit = _limit(n, budget)
    if n * (1 + limit) > 64_000_000:
        raise ValueError("Outside the P10 pilot range")
    order = np.argsort(uid)
    values = to_vnd(scores, n)[order]
    path = np.zeros((n, limit + 1), dtype=np.uint8)
    dp = np.zeros(limit + 1, dtype=np.int64)
    for i, row in enumerate(values):
        # Previous layer must remain unchanged throughout both choices.
        best = dp.copy()
        for a, cost in ((1, 1), (2, 3)):
            if row[a - 1] <= 0 or cost > limit:
                continue
            proposal = dp[:-cost] + row[a - 1]
            better = proposal > best[cost:]
            path[i, cost:][better] = a
            np.maximum(best[cost:], proposal, out=best[cost:])
        dp = best
    actions = np.zeros(n, dtype=np.int64)
    left = limit
    for i in range(n - 1, -1, -1):
        a = int(path[i, left])
        actions[order[i]] = a
        left -= FEES[a] // FEES[1]
    feasible(actions, n, budget)
    return actions, int(dp[limit])


def best_value(scores, budget):
    """Independent recursion at exact spending in kVND or VND, no integer rounding."""
    if type(scores) is not np.ndarray or scores.ndim != 2:
        raise ValueError("Expected a score matrix")
    limit = _limit(len(scores), budget)
    scores = real_matrix(scores, len(scores), 2, -300_000, 300_000)
    previous = np.full(limit + 1, -np.inf)
    previous[0] = 0.0
    for first, second in scores:
        result = previous.copy()
        np.maximum(result[1:], previous[:-1] + first, out=result[1:])
        np.maximum(result[3:], previous[:-3] + second, out=result[3:])
        previous = result
    return float(previous.max())


def risk(x, probs):
    """Highest predicted non-retention first, single cheapest contact type."""
    _identities(x.uid, x.count)
    _limit(x.count, x.budget)
    probs = probabilities(probs, x.count)
    rank = np.lexsort((x.uid, probs[:, 0]))
    actions = np.zeros(x.count, dtype=np.int64)
    actions[rank[: x.budget // FEES[1]]] = 1
    return actions


def ratio(x, scores):
    """Greedy estimated value per cost, skip unaffordable/nonpositive actions."""
    _identities(x.uid, x.count)
    _limit(x.count, x.budget)
    value = to_vnd(scores, x.count).ravel()
    arms = np.tile([1, 2], x.count)
    order = np.lexsort((arms, x.uid.repeat(2), -value / np.take(FEES, arms)))
    actions = np.zeros(x.count, dtype=np.int64)
    left = x.budget
    for index in order:
        if value[index] <= 0 or left < FEES[1]:
            break
        i, a = index // 2, arms[index]
        if actions[i] == 0 and FEES[a] <= left:
            actions[i] = a
            left -= FEES[a]
    return actions
