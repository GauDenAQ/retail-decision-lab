"""Exact minimax regret over a small grid of shift counts. No day, RNG or job input."""
from __future__ import annotations

from collections import Counter
from itertools import product
from math import isfinite

import numpy as np

SCALE = 100
DELTAS = (-2, -1, 0, 1, 2)
LIMIT = 17
MAX_MINUTES = 1_000_000  # numeric contract, far above the 68-person shift budget


def integer_history(history):
    """Convert the supplied table to hundredths, before shifting or summing."""
    if type(history) is not list or len(history) != 3:
        raise ValueError("Expected three historical skill rows")
    result = []
    for row in history:
        if type(row) is not list or len(row) != 10:
            raise ValueError("Expected ten historical hours")
        values = []
        for x in row:
            if type(x) not in (float, int) or not 0 <= x <= MAX_MINUTES or not isfinite(x):
                raise ValueError("Invalid historical minutes")
            units = round(x * SCALE)
            if abs(x - units / SCALE) > 1e-8:
                raise ValueError("Historical minutes not on the 0.01 grid")
            values.append(units)
        result.append(values)
    return result


def totals(staff):
    if type(staff) is not list or any(type(k) is not int or k not in range(4) for k in staff):
        raise ValueError("Invalid staff")
    counts = Counter(staff)
    if any(x > LIMIT for x in counts.values()):
        raise ValueError("This exhaustive grid supports at most 17 employees per group")
    return [counts[k] for k in range(4)]


def fixed(staff):
    counts = [0] * 4
    result = []
    for skill in staff:
        result.append((skill + counts[skill]) % 2)
        counts[skill] += 1
    return result


def realize(staff, early):
    """Keep fixed assignments first. Within each stratum, prefer low IDs for early."""
    sizes = totals(staff)
    if len(early) != 4 or any(type(n) is not int or not 0 <= n <= cap
                              for n, cap in zip(early, sizes)):
        raise ValueError("Invalid early counts")
    original = fixed(staff)
    out = [1] * len(staff)
    for k, count in enumerate(early):
        ids = sorted((i for i, skill in enumerate(staff) if skill == k), key=original.__getitem__)
        for i in ids[:count]:
            out[i] = 0
    return out


def shift(units, delta):
    if type(delta) is not int or delta not in DELTAS:
        raise ValueError("Invalid shift")
    demand = [[0] * 10 for _ in range(3)]
    for k, row in enumerate(units):
        for h, minutes in enumerate(row):
            demand[k][min(9, max(0, h + delta))] += minutes
        if sum(row) != sum(demand[k]):
            raise ArithmeticError("Missing minutes")
    return demand


def coverage(grid, sizes, demand):
    """All four coordinates are integer early counts. Work one hour at a time."""
    cap = np.asarray(sizes, dtype=np.int64) * (60 * SCALE)
    early = grid * (60 * SCALE)
    late = cap - early
    score = np.zeros(len(grid), dtype=np.int64)
    for h, jobs in enumerate(zip(*demand)):
        available = early if h < 4 else cap[None, :] if h < 6 else late
        specific = np.minimum(available[:, :3], jobs).sum(axis=1)
        score += specific + np.minimum(sum(jobs) - specific, available[:, 3])
    return score


def grid_scores(history, staff):
    sizes = totals(staff)
    units = integer_history(history)
    grid = np.array(list(product(*(range(n + 1) for n in sizes))), dtype=np.int64)
    scores = np.column_stack([coverage(grid, sizes, shift(units, d)) for d in DELTAS])
    return grid, scores


def early_counts(staff, plan):
    if type(plan) is not list or len(plan) != len(staff) or any(
            type(s) is not int or s not in (0, 1) for s in plan):
        raise ValueError("Malformed roster")
    return [sum(skill == k and s == 0 for skill, s in zip(staff, plan)) for k in range(4)]


def optimize(history, staff):
    """Return a roster and its finite-grid certificate. Only public inputs enter here."""
    grid, scores = grid_scores(history, staff)
    oracle = scores.max(axis=0)
    losses = oracle - scores
    original = fixed(staff)
    switched = np.abs(grid - early_counts(staff, original)).sum(axis=1)
    # product() lists vectors in lexicographic order. Keep the first surviving index.
    keep = np.ones(len(grid), dtype=bool)
    survivor_counts = []
    for criterion in (losses.max(axis=1), losses.sum(axis=1), switched):
        keep &= criterion == criterion[keep].min()
        survivor_counts.append(int(keep.sum()))
    choice = int(np.flatnonzero(keep)[0])
    counts = grid[choice].tolist()
    return dict(shifts=realize(staff, counts), vectors=len(grid), oracle_units=oracle.tolist(),
                oracle_multiplicity=(scores == oracle).sum(axis=0).tolist(),
                survivors=survivor_counts, early_counts=counts)


def describe(history_units, staff, shifts, oracle):
    sizes = totals(staff)
    counts = early_counts(staff, shifts)
    one = np.array([counts], dtype=np.int64)
    values = [int(coverage(one, sizes, shift(history_units, d))[0]) for d in DELTAS]
    losses = [a - b for a, b in zip(oracle, values)]
    if min(losses) < 0:
        raise ArithmeticError("Invalid coverage reference")
    return dict(early_counts=counts, shifts=shifts, coverage_units=values, regret_units=losses,
                max_regret_units=max(losses), sum_regret_units=sum(losses),
                changed_staff=sum(x != y for x, y in zip(shifts, fixed(staff))))
