"""Experiments in price-guided scheduling. The production dispatch path stays frozen."""


def solve(problem):
    """Keep verification independent from numerical packages until solving."""
    from .solver import solve as optimize

    return optimize(problem)
