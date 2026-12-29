"""Clairvoyant ceiling. Do not import in a policy or choose a threshold from this result."""

from itertools import product

import numpy as np


def profiles(cap, initial, served, total, requests):
    # Maximize quantity served for each number of visits. With a fixed calendar
    # and no holding or trip penalty, a full top-up dominates every partial one.
    n, days = requests.shape
    amounts = np.zeros((n, days+1), dtype=np.int64)
    for dates in product((False, True), repeat=days):
        opening = initial
        completed = served
        for day, visit in enumerate(dates):
            supply = cap if visit else opening
            paid = np.minimum(supply, requests[:, day])
            completed = completed + paid
            opening = supply - paid
        k = sum(dates)
        amounts[:, k] = np.maximum(amounts[:, k], completed)
    included = total > 0
    return np.maximum.accumulate(amounts[included], axis=1) / total[included, None]


def best_tail(service, quota, count):
    """Highest mean of the lowest count fractions within the visit quota."""
    n, choices = service.shape
    if (not 1 <= count <= n or quota < 0 or np.any(np.diff(service, axis=1) < 0)
            or np.any(service < 0) or np.any(service > 1) or not np.isfinite(service).all()):
        raise ValueError("Invalid service profile")
    # A(x) = sum of the k smallest values = max_z k*z - sum_i (z-x_i)+.
    # Choose z among the k-th order statistics attainable at any assignment.
    floor = np.partition(service[:, 0], count-1)[count-1]
    ceiling = np.partition(service[:, -1], count-1)[count-1]
    levels = np.unique(service[(service >= floor) & (service <= ceiling)])
    limit = min(quota, n*(choices-1))
    frontier = np.zeros((len(levels), limit+1))
    for values in service:
        deficit = np.maximum(0, levels[:, None]-values)
        updated = frontier + deficit[:, :1]
        for cost in range(1, min(choices, limit+1)):
            if values[cost] > values[cost-1]:
                np.minimum(updated[:, cost:], frontier[:, :-cost] + deficit[:, cost:cost+1],
                           out=updated[:, cost:])
        frontier = updated
    return float(np.max(levels - frontier[:, -1] / count))


def evaluate(data, targets, demand, quota):
    current = np.asarray(data["initial"])
    cap = np.asarray(data["capacities"])
    served = np.zeros_like(current)
    for day, target in enumerate(targets.T):
        stock = np.maximum(current, target)
        paid = np.minimum(stock, demand[:, day])
        served += paid
        current = stock - paid
    service = profiles(cap, current, served, demand.sum(axis=1), demand[:, targets.shape[1]:])
    return best_tail(service, quota, (len(service)+9)//10)
