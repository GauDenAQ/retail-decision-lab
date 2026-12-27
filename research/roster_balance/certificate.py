"""Independent finite-grid verifier. No policy functions, solver, jobs or samples."""
from __future__ import annotations

import itertools
import json
from math import prod

import numpy as np


def insist(ok, message):
    if not ok:
        raise ValueError(message)


def same(actual, expected, path):
    """Strict JSON comparison, including booleans vs integers."""
    insist(json.dumps(actual, allow_nan=False, sort_keys=True)
           == json.dumps(expected, allow_nan=False, sort_keys=True), path)


def cuts(sizes, history):
    """Different enumeration order. The worst subset shortage equals unserved load."""
    insist(len(sizes) == 4 and all(type(x) is int and 0 <= x <= 17 for x in sizes), "size")
    insist(len(history) == 3 and all(len(row) == 10 and all(
        type(x) is int and 0 <= x <= 100_000_000 for x in row) for row in history), "units")
    dimensions = tuple(n + 1 for n in sizes)
    grid = np.indices(dimensions, dtype=np.int64).reshape(4, -1)[:, ::-1]
    # Every subset of skills can draw on its specialists and all flexible capacity.
    masks = [s for m in (1, 2, 3) for s in itertools.combinations(range(3), m)]
    sets = [list(s) + [3] for s in masks]
    total = sum(map(sum, history))
    avail = []
    for s in sets:
        early = grid[s].sum(axis=0) * 6000
        both = sum(sizes[k] for k in s) * 6000
        avail.append((early, both, both - early))
    all_scores = []
    for delta in range(-2, 3):
        served = np.full(prod(dimensions), total, dtype=np.int64)
        for hour in range(10):
            # Pull source cells into the destination, including both clipped tails.
            sources = [h for h in range(10) if h + delta == hour or
                       (hour == 0 and h + delta < 0) or (hour == 9 and h + delta > 9)]
            segment = int(hour >= 4) + int(hour >= 6)
            short = np.zeros(len(served), dtype=np.int64)
            for k, s in enumerate(masks):
                load = sum(history[i][h] for h in sources for i in s)
                np.maximum(short, load - avail[k][segment], out=short)
            served -= short
        all_scores.append(served)
    return grid.T, np.array(all_scores).T


def verify(plans, history, staff):
    """Check the supplied plan without re-running the proposed optimizer or HiGHS."""
    same(plans["staff"], staff, "staff")
    same(plans["scale"], 100, "scale")
    same(plans["deltas"], list(range(-2, 3)), "shifts")
    units = [[round(x * 100) for x in row] for row in history]
    same(plans["history_units"], units, "history")
    sizes = [staff.count(i) for i in range(4)]
    insist(sizes == [17] * 4, "standard staff")
    grid, scores = cuts(sizes, units)
    same(plans["vectors"], len(grid), "grid")
    maxima = np.max(scores, axis=0)
    same(plans["oracle_units"], maxima.tolist(), "maxima")
    same(plans["oracle_multiplicity"], np.count_nonzero(scores == maxima, axis=0).tolist(),
         "number of maxima")
    old = [9, 8, 9, 8]
    losses = maxima - scores
    worst = losses.max(axis=1)
    total = losses.sum(axis=1)
    moves = abs(grid - old).sum(axis=1)
    ranking = np.lexsort((*grid.T[::-1], moves, total, worst))
    best = int(ranking[0])
    live = np.ones(len(grid), dtype=bool)
    counts = []
    for metric in (worst, total, moves):
        live = live & (metric == metric[best])
        counts.append(int(live.sum()))
    same(plans["survivors"], counts, "ties")
    same(sorted(plans["policies"]), ["balanced", "fixed", "roster"], "policies")
    fixed = [(k + staff[:i].count(k)) % 2 for i, k in enumerate(staff)]
    for label, row in plans["policies"].items():
        shifts = row["shifts"]
        insist(type(shifts) is list and len(shifts) == 68 and all(
            type(x) is int and x in (0, 1) for x in shifts), "assignments")
        early = [sum(t == 0 and k == skill for k, t in zip(staff, shifts)) for skill in range(4)]
        idx, = np.flatnonzero(np.all(grid == early, axis=1))
        changed = sum(x != y for x, y in zip(shifts, fixed))
        if label == "fixed":
            same(shifts, fixed, "fixed assignment")
        elif label == "roster":
            insist(losses[idx, 2] == 0, "history optimum")
            same(shifts, [int(staff[:i].count(k) >= early[k]) for i, k in enumerate(staff)],
                 "old assignment")
        else:
            insist(idx == best and changed == moves[idx], "minimax assignment")
            # The smallest shift array takes earlier IDs in each tied stratum.
            for skill in range(4):
                for duty in (0, 1):
                    seq = [s for k, f, s in zip(staff, fixed, shifts) if k == skill and f == duty]
                    insist(seq == sorted(seq), "noncanonical staff order")
        same(row, dict(early_counts=early, shifts=shifts, changed_staff=changed,
                       coverage_units=scores[idx].tolist(), regret_units=losses[idx].tolist(),
                       max_regret_units=int(worst[idx]), sum_regret_units=int(total[idx])), label)
    return True
