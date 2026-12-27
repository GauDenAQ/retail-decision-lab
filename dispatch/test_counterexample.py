"""Test a feasible incumbent against a tight, independently supplied proof."""

from .optimizer import solve
from .audit import audit


def tied_problem():
    offers = []
    for i in range(510):
        cost = 99 if i in (480, 481) else 100
        offers.append(
            dict(client=i, product=0, region=0, channel=1, minutes=0, gain=cost, reserve=cost)
        )
    return dict(
        n=510,
        budget=198,
        capacity=[0, 510, 0],
        staff=[dict(region=0, skills=[0], minutes=60)],
        prior=[],
        blocked=[],
        penalties=[600, 200, 50],
        offers=offers,
    )


def test_tied_prices_gap():
    problem = tied_problem()
    got = solve(problem)
    audit(problem, got)
    # The old version can miss both 99 offers. Do not mistake that result for optimality.
    assert got["score"] <= 198 <= got["ceiling"]
    if got["score"] < 198:
        assert got["status"] == "FEASIBLE"
    known = dict(
        rows=[[480, None], [481, None]],
        score=198,
        ceiling=198,
        strategy="two",
        status="BOUND_MET",
        proof=dict(budget=1_000_000, capacity=[0, 0, 0], staff=[0]),
    )
    audit(problem, known)
